"""WD tagger. The model is downloaded into models/wd only when a run starts."""

from __future__ import annotations

import gc
import json
import os
import shutil
import zipfile
from collections import defaultdict
from datetime import datetime

import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from modules.classifyTags import categorize_tags_output, generate_tags_json
from modules.download import WD_FILES, ensure_files
from modules.gallery import source_file
from modules.paths import outputs_dir
from modules.runtime import cancelled, create_session, release_cuda_cache

WD_MODELS = [
    ("SmilingWolf/wd-eva02-large-tagger-v3", "EVA02 Large v3"),
    ("SmilingWolf/wd-vit-large-tagger-v3", "ViT Large v3"),
    ("SmilingWolf/wd-swinv2-tagger-v3", "SwinV2 v3"),
    ("SmilingWolf/wd-convnext-tagger-v3", "ConvNeXt v3"),
    ("SmilingWolf/wd-vit-tagger-v3", "ViT v3"),
    ("SmilingWolf/wd-v1-4-moat-tagger-v2", "MoAT v2"),
    ("SmilingWolf/wd-v1-4-swinv2-tagger-v2", "SwinV2 v2"),
    ("SmilingWolf/wd-v1-4-convnext-tagger-v2", "ConvNeXt v2"),
    ("SmilingWolf/wd-v1-4-convnextv2-tagger-v2", "ConvNeXtV2 v2"),
    ("SmilingWolf/wd-v1-4-vit-tagger-v2", "ViT v2"),
    ("deepghs/idolsankaku-eva02-large-tagger-v1", "IdolSankaku EVA02"),
    ("deepghs/idolsankaku-swinv2-tagger-v1", "IdolSankaku SwinV2"),
]
WD_IDS = {repo for repo, _label in WD_MODELS}
DEFAULT_WD = WD_MODELS[0][0]
MAX_EDGE = 4096

_session = None
_repo = None
_names = None
_rating_idx = None
_general_idx = None
_character_idx = None
_target = 448


def catalog():
    from modules.download import model_ready

    return [
        {"id": repo, "label": label, "ready": model_ready("wd", repo, WD_FILES)}
        for repo, label in WD_MODELS
    ]


def _load(repo: str, progress) -> None:
    global _session, _repo, _names, _rating_idx, _general_idx, _character_idx, _target
    if repo == _repo and _session is not None:
        return
    unload()
    files = ensure_files("wd", repo, WD_FILES, progress)
    progress(f"Loading {repo.split('/')[-1]}")
    _session = create_session(files["model.onnx"])
    frame = pd.read_csv(files["selected_tags.csv"])
    missing = {"name", "category"} - set(frame.columns)
    if missing:
        raise ValueError(f"Tag file is missing columns: {', '.join(sorted(missing))}")
    _names = frame["name"].tolist()
    _rating_idx = list(np.where(frame["category"] == 9)[0])
    _general_idx = list(np.where(frame["category"] == 0)[0])
    _character_idx = list(np.where(frame["category"] == 4)[0])
    _target = _input_size(_session)
    _repo = repo


def _input_size(session) -> int:
    try:
        shape = session.get_inputs()[0].shape
        height = shape[1] if len(shape) > 1 else None
        if isinstance(height, (int, np.integer)) and int(height) > 0:
            return int(height)
    except Exception:
        pass
    return 448


def unload() -> None:
    global _session, _repo, _names, _rating_idx, _general_idx, _character_idx, _target
    _session = None
    _repo = None
    _names = None
    _rating_idx = _general_idx = _character_idx = None
    _target = 448
    gc.collect()
    release_cuda_cache()


def _prepare(path: str):
    target = _target or 448
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw).convert("RGBA")
        canvas = Image.new("RGBA", image.size, (255, 255, 255))
        canvas.alpha_composite(image)
        image = canvas.convert("RGB")
        width, height = image.size
        longest = max(width, height)
        if longest > MAX_EDGE:
            scale = MAX_EDGE / float(longest)
            image = image.resize((max(1, int(width * scale)), max(1, int(height * scale))), Image.BICUBIC)
        side = max(image.size)
        padded = Image.new("RGB", (side, side), (255, 255, 255))
        padded.paste(image, ((side - image.size[0]) // 2, (side - image.size[1]) // 2))
        if side != target:
            padded = padded.resize((target, target), Image.BICUBIC)
        array = np.asarray(padded, dtype=np.float32)[:, :, ::-1]
        return np.expand_dims(array, axis=0)


def _predict(array):
    model = _session
    preds = model.run([model.get_outputs()[0].name], {model.get_inputs()[0].name: array})[0]
    return preds[0].astype(float)


def _at(labels, indexes):
    if not labels or not indexes:
        return []
    limit = len(labels)
    return [labels[i] for i in indexes if isinstance(i, (int, np.integer)) and 0 <= int(i) < limit]


def _mcut(probs) -> float:
    probs = np.asarray(probs, dtype=float)
    if probs.size < 2:
        return 1.0
    ordered = probs[probs.argsort()[::-1]]
    gaps = ordered[:-1] - ordered[1:]
    index = int(gaps.argmax())
    if index + 1 >= ordered.size:
        return float(ordered[-1])
    return float((ordered[index] + ordered[index + 1]) / 2)


def _score(labels, indexes, threshold, use_mcut, minimum=None):
    names = _at(labels, indexes)
    if use_mcut and names:
        threshold = _mcut([score for _name, score in names])
        if minimum is not None:
            threshold = max(minimum, threshold)
    return {name: float(score) for name, score in names if score > threshold}


def _unique(items):
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _split_tags(text):
    tags = []
    for tag in str(text or "")[:2000].split(","):
        tag = tag.strip()[:120]
        if tag:
            tags.append(tag)
        if len(tags) >= 40:
            break
    return tags


def _stem(path: str) -> str:
    import re

    stem = os.path.splitext(os.path.basename(path or ""))[0]
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")
    return (stem or "image")[:80]


def _escape(name: str) -> str:
    return name.replace("(", "\\(").replace(")", "\\)").replace("_", " ")


def rate(path: str, repo: str | None = None) -> dict:
    """Run only the rating head for one image, used to backfill old history."""
    repo = repo if repo in WD_IDS else DEFAULT_WD
    _load(repo, lambda message: None)
    try:
        labels = list(zip(_names, _predict(_prepare(path))))
        return {_escape(tag): float(score) for tag, score in _at(labels, _rating_idx)}
    finally:
        unload()


def _write(folder, name, content) -> str:
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    return path


def run(items, settings, progress) -> dict:
    repo = settings.get("model") or DEFAULT_WD
    second = settings.get("model2") or ""
    if repo not in WD_IDS:
        raise ValueError("That WD model is not available.")
    if second in {"", "None", "none", "null", repo}:
        second = ""
    elif second not in WD_IDS:
        second = ""
    general_threshold = _clamp(settings.get("general"), 0.35)
    character_threshold = _clamp(settings.get("character"), 0.85)
    general_mcut = bool(settings.get("general_mcut"))
    character_mcut = bool(settings.get("character_mcut"))
    merge = bool(settings.get("merge"))
    prepend = _split_tags(settings.get("prepend"))
    append = [tag for tag in _split_tags(settings.get("append")) if tag not in prepend]

    folder = outputs_dir() / ("wd-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    folder.mkdir(parents=True, exist_ok=True)
    results = {}
    packaged = []
    warnings = []
    counters = defaultdict(int)
    usable = []
    for item in items:
        path = item.get("path")
        name = _stem(path)
        if not path or not os.path.isfile(path):
            warnings.append(f"{name}: file is missing")
            continue
        counters[name] += 1
        if counters[name] > 1:
            name = f"{name}_{counters[name]:02d}"
        usable.append({**item, "stem": name})
    total = max(1, len(usable))
    scored = []

    try:
        _load(repo, lambda message: progress(message, 0.02))
        for index, item in enumerate(usable):
            if cancelled():
                warnings.append("Stopped.")
                break
            progress(f"Image {index + 1}/{total}", 0.08 + (0.55 if second else 0.8) * index / total)
            try:
                labels = list(zip(_names, _predict(_prepare(item["path"]))))
                general = _score(labels, _general_idx, general_threshold, general_mcut)
                characters = _score(labels, _character_idx, character_threshold, character_mcut, minimum=0.15)
                scored.append({
                    "item": item,
                    "rating": {tag: float(score) for tag, score in _at(labels, _rating_idx)},
                    "characters": characters,
                    "character_list": list(characters.keys()),
                    "general_list": [tag for tag, _score in sorted(general.items(), key=lambda pair: pair[1], reverse=True)],
                })
            except Exception as exc:
                warnings.append(f"{item['stem']}: {exc}")

        if second and scored and not cancelled():
            _load(second, lambda message: progress(message, 0.62))
            for index, record in enumerate(scored):
                if cancelled():
                    warnings.append("Stopped.")
                    break
                progress(f"Second model, image {index + 1}/{len(scored)}", 0.68 + 0.2 * index / max(1, len(scored)))
                try:
                    labels = list(zip(_names, _predict(_prepare(record["item"]["path"]))))
                    general = _score(labels, _general_idx, general_threshold, general_mcut)
                    characters = _score(labels, _character_idx, character_threshold, character_mcut, minimum=0.15)
                    for tag, score in characters.items():
                        record["characters"][tag] = max(float(record["characters"].get(tag, 0.0)), float(score))
                    record["character_list"] = _unique(record["character_list"] + list(characters.keys()))
                    extra = [tag for tag, _score in sorted(general.items(), key=lambda pair: pair[1], reverse=True)]
                    record["general_list"] = _unique(record["general_list"] + extra)
                except Exception as exc:
                    warnings.append(f"{record['item']['stem']} (second model): {exc}")

        for record in scored:
            item = record["item"]
            name = item["stem"]
            characters = record["characters"]
            character_list = list(record["character_list"])
            general_list = list(record["general_list"])
            if not merge:
                character_list = [tag for tag in character_list if tag not in general_list]
            if prepend:
                general_list = [tag for tag in general_list if tag not in prepend]
            if append:
                general_list = [tag for tag in general_list if tag not in append]
            general_list = prepend + general_list + append
            merged = character_list if merge else []
            output = ", ".join(_escape(tag) for tag in _unique(merged + general_list))
            categorized = categorize_tags_output(output, characters).replace("(", "\\(").replace(")", "\\)")
            grouped = generate_tags_json(output, characters)
            listed = "\n ".join(f"{key}: {', '.join(value)}" for key, value in grouped.items())
            character_text = ", ".join(_escape(tag) for tag in characters.keys())
            for filename, content in (
                (f"{name}.txt", output),
                (f"{name}_categorized.txt", categorized),
                (f"{name}_output.txt", f"Output (string): {output}\n\nCategorized Output: {categorized}"),
            ):
                written = _write(folder, filename, content)
                packaged.append((written, filename))
            ext = os.path.splitext(item["path"])[1].lower()
            if ext not in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".avif"}:
                ext = ".png"
            copied = folder / f"{name}{ext}"
            try:
                shutil.copy2(item["path"], copied)
                packaged.append((str(copied), copied.name))
            except OSError:
                pass
            source_path = source_file(folder, name, item.get("source"))
            if source_path:
                packaged.append((source_path, os.path.basename(source_path)))
            detail = {
                "model": repo,
                "character_tags": list(characters.keys()),
                "general_tags": general_list,
                "combined_tags": output,
                "rating": {_escape(key): float(value) for key, value in record["rating"].items()},
                "source": item.get("source") or "",
            }
            detail_path = folder / f"detailed_json-{name}.json"
            detail_path.write_text(json.dumps(detail, indent=2, ensure_ascii=False), encoding="utf-8")
            packaged.append((str(detail_path), detail_path.name))
            results[item.get("id")] = {
                "rating": {_escape(key): float(value) for key, value in record["rating"].items()},
                "fields": [
                    {"id": "character", "label": "Character tags", "value": character_text, "rows": 3},
                    {"id": "output", "label": "Output", "value": output, "rows": 6},
                    {"id": "categorized", "label": "Categorized tags", "value": categorized, "rows": 6},
                    {"id": "list", "label": "Categorized list", "value": listed, "rows": 8},
                ],
                "prompt_source": listed,
                "prompt": "",
            }
    finally:
        unload()

    zip_path = ""
    if packaged:
        zip_path = str(folder / f"MultiTagger-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for source, arcname in packaged:
                archive.write(source, arcname=arcname)
    return {"results": results, "warnings": warnings, "zip": zip_path, "output_dir": str(folder)}


def _clamp(value, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if number < 0 or number > 1:
        return default
    return number

