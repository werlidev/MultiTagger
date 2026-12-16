"""PixAI taggers v0.9 and v1.0. Files land in models/pixai only after START."""

from __future__ import annotations

import gc
import json
import logging
import os
import shutil
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from modules.download import ensure_files, model_ready
from modules.gallery import source_file
from modules.paths import outputs_dir
from modules.runtime import cancelled, create_session, release_cuda_cache

log = logging.getLogger("multitagger.pixai")

V09 = "deepghs/pixai-tagger-v0.9-onnx"
V10 = "nocturna/pixai-tagger-v1.0-onnx"
DEFAULT_PIXAI = V10
MODELS = {
    V10: {
        "label": "PixAI Tagger v1.0",
        "files": ("model.onnx", "config.json"),
        "general": 0.17,
        "character": 0.27,
        "kind": "v10",
    },
    V09: {
        "label": "PixAI Tagger v0.9",
        "files": ("model.onnx", "selected_tags.csv", "preprocess.json", "thresholds.csv"),
        "general": 0.30,
        "character": 0.85,
        "kind": "v09",
    },
}
PIXAI_IDS = tuple(MODELS)

_session = None
_name = None
_tags = None
_ips = None
_transform = None
_thresholds = None
_categories = None
_config = None
_split = None

_RATING_LABELS = {
    "rating:g": "general",
    "rating:s": "sensitive",
    "rating:q": "questionable",
    "rating:e": "explicit",
}


def catalog():
    return [
        {
            "id": repo,
            "label": info["label"],
            "ready": model_ready("pixai", repo, info["files"]),
            "general": info["general"],
            "character": info["character"],
        }
        for repo, info in MODELS.items()
    ]


def unload() -> None:
    global _session, _name, _tags, _ips, _transform, _thresholds, _categories, _config, _split
    _session = None
    _name = None
    _tags = None
    _ips = None
    _transform = None
    _thresholds = None
    _categories = None
    _config = None
    _split = None
    gc.collect()
    release_cuda_cache()


def _parse_ips(value):
    if isinstance(value, dict):
        return value
    if not isinstance(value, str) or not value.strip():
        return {}
    try:
        parsed = json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _size(data) -> int:
    raw = 448
    if isinstance(data, dict):
        raw = data.get("size", data.get("image_size", 448))
    if isinstance(raw, (list, tuple)):
        raw = raw[0] if raw else 448
    try:
        size = int(raw)
    except (TypeError, ValueError):
        size = 448
    return size if size > 0 else 448


def _vec3(value, default):
    try:
        array = np.array(value, dtype=np.float32).reshape(-1)
        if array.size == 3:
            return array
    except (TypeError, ValueError):
        pass
    return np.array(default, dtype=np.float32)


def _ensure_ir9(path: Path) -> None:
    """ONNX Runtime 1.17 reads IR 9; the v1.0 export is IR 10."""
    marker = path.with_name(path.name + ".ir9")
    if marker.is_file():
        return
    try:
        with path.open("rb") as handle:
            head = handle.read(2)
    except OSError:
        return
    if head == b"\x08\x09":
        marker.write_text("ok", encoding="ascii")
        return
    import onnx

    model = onnx.load(str(path))
    if model.ir_version > 9:
        model.ir_version = 9
        temporary = path.with_name(path.name + ".tmp")
        onnx.save(model, str(temporary))
        os.replace(temporary, path)
        log.info("Patched %s to ONNX IR 9", path.name)
    marker.write_text("ok", encoding="ascii")


def _load(repo: str, progress) -> None:
    global _session, _name, _tags, _ips, _transform, _thresholds, _categories, _config, _split
    if _name == repo and _session is not None:
        return
    unload()
    info = MODELS[repo]
    files = ensure_files("pixai", repo, info["files"], progress)
    if info["kind"] == "v10":
        _ensure_ir9(Path(files["model.onnx"]))
    progress("Loading PixAI tagger")
    _session = create_session(files["model.onnx"])
    if info["kind"] == "v10":
        with open(files["config.json"], "r", encoding="utf-8") as handle:
            _config = json.load(handle)
        _tags = _config["tags"]
        _split = _config["tags_split"]
        _thresholds = _config["category_best_threshold"]
        _transform = _transform_v10
        _ips = {}
        _categories = {}
    else:
        _tags = pd.read_csv(files["selected_tags.csv"])
        _ips = {}
        if "ips" in _tags.columns:
            _tags["ips"] = _tags["ips"].apply(_parse_ips)
            for tag, ips in zip(_tags["name"], _tags["ips"]):
                if ips:
                    _ips[tag] = ips
        with open(files["preprocess.json"], "r", encoding="utf-8") as handle:
            data = json.load(handle)
        size = _size(data)
        mean = _vec3(data.get("mean"), [0.48145466, 0.4578275, 0.40821073])
        std = _vec3(data.get("std"), [0.26862954, 0.26130258, 0.27577711])

        def transform(image, size=size, mean=mean, std=std):
            if image.mode != "RGB":
                image = image.convert("RGB")
            image = image.resize((size, size), Image.Resampling.LANCZOS)
            array = np.asarray(image, dtype=np.float32) / 255.0
            array = (array - mean) / std
            return np.transpose(array, (2, 0, 1))

        _transform = transform
        _thresholds = {}
        _categories = {}
        thresholds = files.get("thresholds.csv")
        if thresholds and os.path.exists(thresholds):
            table = pd.read_csv(thresholds, keep_default_na=False)
            for item in table.to_dict("records"):
                _thresholds.setdefault(item["category"], item["threshold"])
                _categories[item["category"]] = item["name"]
        else:
            _thresholds = {0: 0.3, 4: 0.85, 9: 0.85}
            _categories = {0: "general", 4: "character", 9: "rating"}
        _config = None
        _split = None
    _name = repo


def _open_rgb(path: str) -> Image.Image:
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw)
        if image.mode != "RGB":
            image = image.convert("RGB")
        return image.copy()


def _transform_v10(image, size: int = 1008):
    if image.mode != "RGB":
        image = image.convert("RGBA")
        canvas = Image.new("RGBA", image.size, (255, 255, 255, 255))
        canvas.alpha_composite(image)
        image = canvas.convert("RGB")
    width, height = image.size
    scale = min(size / width, size / height)
    new_width, new_height = int(width * scale), int(height * scale)
    image = image.resize((new_width, new_height), Image.Resampling.BILINEAR)
    canvas = Image.new("RGB", (size, size), (0, 0, 0))
    canvas.paste(image, ((size - new_width) // 2, (size - new_height) // 2))
    array = np.asarray(canvas, dtype=np.float32) / 255.0
    array = (array - 0.5) / 0.5
    return np.transpose(array, (2, 0, 1))


def _values_v09(path: str, general: float, character: float) -> dict:
    image = _open_rgb(path)
    tensor = _transform(image)
    if len(tensor.shape) == 3:
        tensor = np.expand_dims(tensor, axis=0)
    outputs = _session.get_outputs()
    values = _session.run([item.name for item in outputs], {"input": tensor.astype(np.float32)})
    named = {item.name: value[0] for item, value in zip(outputs, values)}
    prediction = np.asarray(named.get("prediction", np.array([]))).reshape(-1)
    if prediction.size == 0 or prediction.size != len(_tags):
        raise RuntimeError("PixAI returned a prediction that does not match its tag list.")
    chosen = {"general": general, "character": character}
    order = []
    for category in sorted(set(_tags["category"].tolist())):
        mask = (_tags["category"] == category).to_numpy()
        names = _tags.loc[mask, "name"].tolist()
        scores = prediction[mask]
        label = _categories.get(category, f"category_{category}")
        threshold = chosen.get(label, _thresholds.get(category, 0.85))
        kept = {
            name: float(score)
            for name, score, keep in zip(names, scores, scores >= threshold)
            if keep
        }
        named[label] = dict(sorted(kept.items(), key=lambda pair: (-pair[1], pair[0])))
        order.append(label)
    named["_category_order"] = order
    if _ips:
        mapping = {}
        counts = defaultdict(int)
        tags = {}
        for label in order:
            if label != "rating":
                tags.update(named.get(label) or {})
        for tag in tags:
            if tag in _ips:
                mapping[tag] = _ips[tag]
                for ip_name in _ips[tag]:
                    counts[ip_name] += 1
        named["ips_mapping"] = mapping
        named["ips"] = [name for name, _count in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))]
    return named


def _values_v10(path: str, general: float, character: float) -> dict:
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw)
        tensor = _transform_v10(image)
    if len(tensor.shape) == 3:
        tensor = np.expand_dims(tensor, axis=0)
    outputs = _session.get_outputs()
    values = _session.run([item.name for item in outputs], {"pixel_values": tensor.astype(np.float32)})
    named = {item.name: value[0] for item, value in zip(outputs, values)}
    probs = np.asarray(named.get("probs", np.array([]))).reshape(-1)
    if probs.size == 0 or probs.size != len(_tags):
        raise RuntimeError("PixAI v1.0 returned a prediction that does not match its tag list.")
    result = {}
    start = 0
    for category, count in _split:
        scores = probs[start:start + count]
        names = _tags[start:start + count]
        if category in {"general", "character"}:
            threshold = general if category == "general" else character
        else:
            threshold = float(_thresholds.get(category, 0.2))
        if category == "rating":
            scores_by_label = {
                _rating_label(name): float(score)
                for name, score in zip(names, scores)
            }
            result["rating"] = {
                label: scores_by_label.get(label, 0.0)
                for label in ("general", "sensitive", "questionable", "explicit")
            }
        else:
            kept = sorted(
                ((name, float(score)) for name, score in zip(names, scores) if score >= threshold),
                key=lambda pair: (-pair[1], pair[0]),
            )
            result[category] = dict(kept)
        start += count
    return result


def _rating_label(name: str) -> str:
    return _RATING_LABELS.get(name, name.replace("rating:", "").replace("_", " "))


def rate(path: str, repo: str | None = None) -> dict:
    """Run only the rating head for one image, used to backfill old history."""
    repo = repo if repo in MODELS else DEFAULT_PIXAI
    info = MODELS[repo]
    _load(repo, lambda message: None)
    try:
        if info["kind"] == "v10":
            values = _values_v10(path, info["general"], info["character"])
        else:
            values = _values_v09(path, info["general"], info["character"])
        raw = values.get("rating") or {}
        return {
            _rating_label(str(key)): float(value)
            for key, value in raw.items()
            if isinstance(value, (int, float))
        }
    finally:
        unload()


def _escape(name: str) -> str:
    return str(name).replace("(", "\\(").replace(")", "\\)").replace("_", " ")


def _stem(path: str) -> str:
    import re

    stem = os.path.splitext(os.path.basename(path or ""))[0]
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")
    return (stem or "image")[:80]


def _format_ips(ips, mapping) -> str:
    parts = []
    if ips:
        parts.append(", ".join(_escape(item) for item in ips))
    for character, names in (mapping or {}).items():
        parts.append(f"{_escape(character)}: {', '.join(_escape(item) for item in names)}")
    return ", ".join(parts)


def run(items, settings, progress) -> dict:
    repo = settings.get("model") or DEFAULT_PIXAI
    if repo not in MODELS:
        repo = DEFAULT_PIXAI
    info = MODELS[repo]
    general = _clamp(settings.get("general"), info["general"])
    character = _clamp(settings.get("character"), info["character"])
    folder = outputs_dir() / ("pixai-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    folder.mkdir(parents=True, exist_ok=True)
    results = {}
    packaged = []
    warnings = []
    counters = defaultdict(int)
    total = max(1, len(items))
    try:
        for index, item in enumerate(items):
            if cancelled():
                warnings.append("Stopped.")
                break
            path = item.get("path")
            name = _stem(path)
            try:
                if not path or not os.path.isfile(path):
                    warnings.append(f"{name}: file is missing")
                    continue
                counters[name] += 1
                if counters[name] > 1:
                    name = f"{name}_{counters[name]:02d}"
                progress(f"Image {index + 1}/{total}", index / total)
                _load(repo, lambda message: progress(message, index / total))
                if info["kind"] == "v10":
                    values = _values_v10(path, general, character)
                    character_tags = values.get("character") or {}
                    general_tags = values.get("general") or {}
                    copyright_tags = values.get("copyright") or {}
                    style_tags = values.get("style") or {}
                    meta_tags = values.get("meta") or {}
                    rating_tags = values.get("rating") or {}
                    character_text = ", ".join(_escape(tag) for tag in character_tags)
                    general_text = ", ".join(_escape(tag) for tag in general_tags)
                    copyright_text = ", ".join(_escape(tag) for tag in copyright_tags)
                    style_text = ", ".join(_escape(tag) for tag in style_tags)
                    meta_text = ", ".join(_escape(tag) for tag in meta_tags)
                    combined = ", ".join(
                        part for part in (character_text, general_text, copyright_text, style_text, meta_text) if part
                    )
                    fields = [
                        {"id": "character", "label": "Character tags", "value": character_text, "rows": 3},
                        {"id": "general", "label": "General tags", "value": general_text, "rows": 4},
                        {"id": "copyright", "label": "Copyright / IP", "value": copyright_text, "rows": 3},
                        {"id": "style", "label": "Style tags", "value": style_text, "rows": 3},
                        {"id": "meta", "label": "Meta tags", "value": meta_text, "rows": 2},
                        {"id": "combined", "label": "Combined tags", "value": combined, "rows": 6},
                    ]
                    detail = {
                        "model": repo,
                        "character_tags": list(character_tags.keys()),
                        "general_tags": list(general_tags.keys()),
                        "copyright_tags": list(copyright_tags.keys()),
                        "style_tags": list(style_tags.keys()),
                        "meta_tags": list(meta_tags.keys()),
                        "rating_tags": list(rating_tags.keys()),
                        "rating": {label: float(value) for label, value in rating_tags.items()},
                        "combined_tags": combined,
                        "source": item.get("source") or "",
                    }
                    written = [
                        (f"character_tags-{name}.txt", character_text),
                        (f"general_tags-{name}.txt", general_text),
                        (f"copyright_tags-{name}.txt", copyright_text),
                        (f"style_tags-{name}.txt", style_text),
                        (f"meta_tags-{name}.txt", meta_text),
                        (f"combined_tags-{name}.txt", combined),
                    ]
                else:
                    values = _values_v09(path, general, character)
                    order = values.get("_category_order", [])
                    general_tags = values.get("general") if isinstance(values.get("general"), dict) else {}
                    character_tags = values.get("character") if isinstance(values.get("character"), dict) else {}
                    rating_tags = values.get("rating") if isinstance(values.get("rating"), dict) else {}
                    if not general_tags and order:
                        general_tags = values.get(order[0], {}) if isinstance(values.get(order[0]), dict) else {}
                    ips = values.get("ips") or []
                    mapping = values.get("ips_mapping") or {}
                    character_text = ", ".join(_escape(tag) for tag in character_tags)
                    general_text = ", ".join(_escape(tag) for tag in general_tags)
                    ips_text = _format_ips(ips, mapping)
                    combined = ", ".join(part for part in (character_text, general_text, ips_text) if part)
                    fields = [
                        {"id": "character", "label": "Character tags", "value": character_text, "rows": 3},
                        {"id": "general", "label": "General tags", "value": general_text, "rows": 4},
                        {"id": "ips", "label": "IPS detection", "value": ips_text, "rows": 4},
                        {"id": "combined", "label": "Combined tags", "value": combined, "rows": 6},
                    ]
                    detail = {
                        "model": repo,
                        "character_tags": list(character_tags.keys()),
                        "general_tags": list(general_tags.keys()),
                        "rating_tags": list(rating_tags.keys()),
                        "rating": {_rating_label(str(key)): float(value) for key, value in rating_tags.items()},
                        "ips_result": ips,
                        "ips_mapping": mapping,
                        "source": item.get("source") or "",
                    }
                    written = [
                        (f"character_tags-{name}.txt", character_text),
                        (f"general_tags-{name}.txt", general_text),
                        (f"ips_detection-{name}.txt", ips_text),
                        (f"combined_tags-{name}.txt", combined),
                    ]
                for filename, content in written:
                    dest = folder / filename
                    dest.write_text(content, encoding="utf-8")
                    packaged.append((str(dest), filename))
                detail_path = folder / f"detailed_json-{name}.json"
                detail_path.write_text(json.dumps(detail, indent=2, ensure_ascii=False), encoding="utf-8")
                packaged.append((str(detail_path), detail_path.name))
                ext = os.path.splitext(path)[1].lower()
                if ext not in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".avif"}:
                    ext = ".png"
                copied = folder / f"{name}{ext}"
                try:
                    shutil.copy2(path, copied)
                    packaged.append((str(copied), copied.name))
                except OSError:
                    pass
                source_path = source_file(folder, name, item.get("source"))
                if source_path:
                    packaged.append((source_path, os.path.basename(source_path)))
                results[item.get("id")] = {
                    "rating": {_escape(key): float(value) for key, value in rating_tags.items()},
                    "fields": fields,
                    "prompt_source": combined,
                    "prompt": "",
                }
            except Exception as exc:
                warnings.append(f"{name}: {exc}")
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

