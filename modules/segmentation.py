"""Clothing segmentation with the two SegFormer checkpoints from the
Multi-Clothing-Segmentation Space.

The photo goes through a SegFormer human parser, every pixel gets a label, and
the categories the operator ticks are kept while the rest becomes transparent
(or a solid colour). The label map is written beside the cut-out so the
selection can be re-rendered without running the network again.
"""

from __future__ import annotations

import gc
import io
import json
import logging
import os
import re
import threading
import time
import zipfile
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from modules.gallery import source_file
from modules.paths import imports_dir, models_dir, outputs_dir
from modules.runtime import cancelled

log = logging.getLogger("multitagger.segmentation")

SOURCE_FILES = ("config.json", "preprocessor_config.json", "model.safetensors")
BACKGROUNDS = ("transparent", "white", "black", "green")
BACKGROUND_COLORS = {
    "white": (255, 255, 255),
    "black": (0, 0, 0),
    "green": (0, 177, 64),
}
VIEWS = ("cutout", "mask", "overlay")
DEFAULT_EDGE = 1600
MIN_EDGE = 512
MAX_EDGE = 4096

CATEGORY_COLORS = {
    "face": "#d98a72",
    "hair": "#8a5a3b",
    "top": "#3a8fd9",
    "upper-clothes": "#3a8fd9",
    "dress": "#a44fb8",
    "skirt": "#d96a9a",
    "pants": "#3b6ea8",
    "belt": "#b08a3e",
    "bag": "#c46a2a",
    "hat": "#c9a227",
    "scarf": "#2b9e9e",
    "glasses": "#7a5fd0",
    "sunglasses": "#7a5fd0",
    "arms": "#c98f77",
    "left-arm": "#c98f77",
    "right-arm": "#cf9a82",
    "hands": "#e0b39b",
    "legs": "#c7a07f",
    "left-leg": "#c7a07f",
    "right-leg": "#cfa98a",
    "feet": "#5f6f86",
    "left-shoe": "#5f6f86",
    "right-shoe": "#6d7d94",
    "torso": "#bfae9c",
    "jewelry": "#e0c04a",
}
FALLBACK_COLORS = (
    "#4c9c4b",
    "#3a72c9",
    "#c9a227",
    "#a44fb8",
    "#2b9e9e",
    "#c46a2a",
    "#7a5fd0",
    "#c2407f",
)
BODY_PARTS = frozenset(
    {
        "Face",
        "Hair",
        "Arms",
        "Hands",
        "Legs",
        "Feet",
        "Torso",
        "Left-leg",
        "Right-leg",
        "Left-arm",
        "Right-arm",
    }
)


@dataclass(frozen=True)
class ModelSpec:
    key: str
    label: str
    hub_id: str
    folder: str
    labels: dict[str, int]
    clothing: frozenset[str]
    defaults: tuple[str, ...]

    @property
    def categories(self) -> list[str]:
        return [name for name in self.labels if name != "Background"]

    @property
    def clothing_categories(self) -> list[str]:
        return [name for name in self.categories if name in self.clothing]


MODEL_SPECS = (
    ModelSpec(
        key="fashn-human-parser",
        label="FASHN Human Parser (SegFormer-B4)",
        hub_id="fashn-ai/fashn-human-parser",
        folder="fashn-human-parser",
        labels={
            "Background": 0,
            "Face": 1,
            "Hair": 2,
            "Top": 3,
            "Dress": 4,
            "Skirt": 5,
            "Pants": 6,
            "Belt": 7,
            "Bag": 8,
            "Hat": 9,
            "Scarf": 10,
            "Glasses": 11,
            "Arms": 12,
            "Hands": 13,
            "Legs": 14,
            "Feet": 15,
            "Torso": 16,
            "Jewelry": 17,
        },
        clothing=frozenset(
            {
                "Top",
                "Dress",
                "Skirt",
                "Pants",
                "Belt",
                "Bag",
                "Hat",
                "Scarf",
                "Glasses",
                "Jewelry",
            }
        ),
        defaults=("Top", "Dress", "Skirt", "Pants"),
    ),
    ModelSpec(
        key="segformer_b2_clothes",
        label="SegFormer-B2 Clothes (ATR)",
        hub_id="mattmdjaga/segformer_b2_clothes",
        folder="segformer_b2_clothes",
        labels={
            "Background": 0,
            "Hat": 1,
            "Hair": 2,
            "Sunglasses": 3,
            "Upper-clothes": 4,
            "Skirt": 5,
            "Pants": 6,
            "Dress": 7,
            "Belt": 8,
            "Left-shoe": 9,
            "Right-shoe": 10,
            "Face": 11,
            "Left-leg": 12,
            "Right-leg": 13,
            "Left-arm": 14,
            "Right-arm": 15,
            "Bag": 16,
            "Scarf": 17,
        },
        clothing=frozenset(
            {
                "Hat",
                "Sunglasses",
                "Upper-clothes",
                "Skirt",
                "Pants",
                "Dress",
                "Belt",
                "Bag",
                "Scarf",
            }
        ),
        defaults=("Upper-clothes", "Skirt", "Pants", "Dress"),
    ),
)

MODELS = {spec.key: spec for spec in MODEL_SPECS}
DEFAULT_MODEL = MODEL_SPECS[0].key

_lock = threading.RLock()
_render_lock = threading.RLock()
_model = None
_processor = None
_loaded_key: str | None = None
_device = "cpu"
_torch_loaded = False
_cpu_only = False
_entries: dict[str, dict] = {}
_cache: OrderedDict[str, dict] = OrderedDict()
_CACHE_SIZE = 2


def _notify(progress, message, fraction=None, extra=None) -> None:
    if not progress:
        return
    try:
        progress(message, fraction, extra)
    except TypeError:
        try:
            progress(message, fraction)
        except TypeError:
            progress(message)


def _clamp(value, fallback: int, low: int, high: int) -> int:
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return fallback
    return max(low, min(high, number))


def get_spec(key: str | None) -> ModelSpec:
    return MODELS.get(str(key or ""), MODEL_SPECS[0])


def _candidates(spec: ModelSpec) -> tuple[Path, ...]:
    safe = spec.hub_id.replace("/", "--")
    return (
        models_dir() / "clothes" / spec.folder,
        imports_dir() / "clothing_seg" / "clothing_seg" / spec.folder,
        models_dir() / "clothes" / safe,
    )


def folder(spec: ModelSpec) -> Path:
    places = _candidates(spec)
    for path in places:
        if (path / "model.safetensors").is_file() and (path / "config.json").is_file():
            return path
    for path in places:
        try:
            if path.is_dir() and any(path.iterdir()):
                return path
        except OSError:
            continue
    return places[0]


def ready(spec: ModelSpec) -> bool:
    base = folder(spec)
    try:
        return all((base / name).is_file() and (base / name).stat().st_size > 0 for name in SOURCE_FILES)
    except OSError:
        return False


def catalog() -> list[dict]:
    result = []
    for spec in MODEL_SPECS:
        colors = {}
        for index, name in enumerate(spec.categories):
            colors[name] = CATEGORY_COLORS.get(name.lower()) or FALLBACK_COLORS[index % len(FALLBACK_COLORS)]
        result.append(
            {
                "id": spec.key,
                "label": spec.label,
                "hub_id": spec.hub_id,
                "ready": ready(spec),
                "folder": str(folder(spec)),
                "defaults": list(spec.defaults),
                "categories": [
                    {
                        "id": name,
                        "label": name,
                        "index": spec.labels[name],
                        "clothing": name in spec.clothing,
                        "body": name in BODY_PARTS,
                        "color": colors[name],
                    }
                    for name in spec.categories
                ],
            }
        )
    return result


def ensure(spec: ModelSpec, progress=None) -> Path:
    base = folder(spec)
    base.mkdir(parents=True, exist_ok=True)
    missing = [
        name
        for name in SOURCE_FILES
        if not (base / name).is_file() or (base / name).stat().st_size == 0
    ]
    if not missing:
        return base
    from huggingface_hub import hf_hub_download

    for name in missing:
        _notify(progress, f"Downloading {spec.label} / {name}")
        try:
            hf_hub_download(repo_id=spec.hub_id, filename=name, local_dir=str(base))
        except TypeError:
            hf_hub_download(
                repo_id=spec.hub_id,
                filename=name,
                local_dir=str(base),
                local_dir_use_symlinks=False,
            )
    return base


def unload() -> None:
    global _model, _processor, _loaded_key, _device
    with _lock:
        _model = None
        _processor = None
        _loaded_key = None
        _device = "cpu"
        with _render_lock:
            _cache.clear()
    gc.collect()
    if not _torch_loaded:
        return
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        log.debug("Could not clear the CUDA cache", exc_info=True)


def forget(item_id: str) -> None:
    item_id = str(item_id or "")
    with _render_lock:
        _entries.pop(item_id, None)
        _cache.pop(item_id, None)


def clear() -> None:
    with _render_lock:
        _entries.clear()
        _cache.clear()


def _select_device() -> str:
    if _cpu_only:
        return "cpu"
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        log.debug("Torch is not available, staying on the CPU", exc_info=True)
        return "cpu"


def _load(spec: ModelSpec, progress=None) -> None:
    global _model, _processor, _loaded_key, _device, _torch_loaded
    with _lock:
        if _model is not None and _processor is not None and _loaded_key == spec.key:
            return
        if _model is not None:
            unload()
        _model = None
        _processor = None
        _loaded_key = None
        base = ensure(spec, progress)
        _notify(progress, f"Loading {spec.label}…", 0.02)
        import torch
        from transformers import SegformerForSemanticSegmentation

        try:
            from transformers.models.segformer.image_processing_pil_segformer import (
                SegformerImageProcessorPil as Processor,
            )
        except ImportError:
            from transformers import SegformerImageProcessor as Processor

        _torch_loaded = True
        processor = Processor.from_pretrained(base)
        model = SegformerForSemanticSegmentation.from_pretrained(base)
        device = _select_device()
        model.to(device)
        model.eval()
        _warn_on_label_mismatch(spec, model)
        _processor = processor
        _model = model
        _loaded_key = spec.key
        _device = device
        log.info("Loaded %s from %s on %s", spec.key, base, device)


def _warn_on_label_mismatch(spec: ModelSpec, model) -> None:
    try:
        actual = {int(index): str(name).strip().lower() for index, name in model.config.id2label.items()}
    except Exception:
        return
    for name, index in spec.labels.items():
        if actual.get(index) != name.lower():
            log.warning(
                "Label mismatch for %s: id %s is %r in the checkpoint but %r in segmentation.py",
                spec.key,
                index,
                actual.get(index),
                name,
            )


def _is_oom(exc: BaseException) -> bool:
    try:
        import torch

        error = getattr(torch.cuda, "OutOfMemoryError", None)
        if error is not None and isinstance(exc, error):
            return True
    except Exception:
        pass
    return "out of memory" in str(exc).lower()


def _to_rgb(image: Image.Image) -> Image.Image:
    if image.mode == "RGB":
        return image
    if image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        canvas = Image.new("RGB", rgba.size, (255, 255, 255))
        canvas.paste(rgba, mask=rgba.getchannel("A"))
        return canvas
    return image.convert("RGB")


def _prepare(path: str, edge: int) -> Image.Image:
    with Image.open(path) as raw:
        image = _to_rgb(ImageOps.exif_transpose(raw))
        limit = _clamp(edge, DEFAULT_EDGE, MIN_EDGE, MAX_EDGE)
        longest = max(image.size)
        if longest > limit:
            scale = limit / longest
            size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
            image = image.resize(size, Image.Resampling.LANCZOS)
        image.load()
    return image


def _predict(image: Image.Image, spec: ModelSpec) -> tuple[np.ndarray, float]:
    global _cpu_only
    import torch
    import torch.nn.functional as functional

    started = time.monotonic()
    with _lock:
        _load(spec)
        inputs = _processor(images=image, return_tensors="pt")
        pixel_values = inputs["pixel_values"].to(_device)
        try:
            with torch.inference_mode():
                logits = _model(pixel_values=pixel_values).logits
        except RuntimeError as exc:
            if _device != "cuda" or not _is_oom(exc):
                raise
            log.warning("SegFormer ran out of VRAM, retrying on the CPU")
            _cpu_only = True
            unload()
            _load(spec)
            pixel_values = inputs["pixel_values"].to("cpu")
            with torch.inference_mode():
                logits = _model(pixel_values=pixel_values).logits
        upsampled = functional.interpolate(
            logits,
            size=(image.height, image.width),
            mode="bilinear",
            align_corners=False,
        )
        label_map = upsampled.argmax(dim=1)[0].to(torch.uint8).cpu().numpy()
    return label_map, time.monotonic() - started


def _color(name: str) -> str:
    key = str(name or "").lower()
    if key in CATEGORY_COLORS:
        return CATEGORY_COLORS[key]
    return FALLBACK_COLORS[abs(hash(key)) % len(FALLBACK_COLORS)]


def _hex_rgb(value: str) -> tuple[int, int, int]:
    text = str(value or "").lstrip("#")
    if len(text) != 6:
        return (120, 120, 120)
    try:
        return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))
    except ValueError:
        return (120, 120, 120)


def analyze(label_map: np.ndarray, spec: ModelSpec) -> list[dict]:
    counts = np.bincount(label_map.ravel(), minlength=len(spec.labels))
    total = max(1, int(label_map.size))
    rows = []
    for name in spec.categories:
        pixels = int(counts[spec.labels[name]])
        if not pixels:
            continue
        rows.append(
            {
                "name": name,
                "label": name,
                "percent": round(pixels / total * 100, 2),
                "pixels": pixels,
                "clothing": name in spec.clothing,
                "color": _color(name),
            }
        )
    return rows


def _selection(spec: ModelSpec, categories) -> list[str]:
    if isinstance(categories, str):
        categories = [categories]
    wanted = {str(name) for name in (categories or [])}
    return [name for name in spec.categories if name in wanted]


def _ids(spec: ModelSpec, names: list[str]) -> list[int]:
    return [spec.labels[name] for name in names]


def _mask_array(label_map: np.ndarray, spec: ModelSpec, names: list[str]) -> np.ndarray:
    ids = _ids(spec, names)
    if not ids:
        return np.zeros(label_map.shape, dtype=bool)
    return np.isin(label_map, ids)


def cutout_image(image: Image.Image, label_map: np.ndarray, spec: ModelSpec, names: list[str], background: str) -> tuple[Image.Image, bool]:
    selection = _mask_array(label_map, spec, names)
    if not selection.any():
        if background in BACKGROUND_COLORS:
            return Image.new("RGB", image.size, BACKGROUND_COLORS[background]), False
        return Image.new("RGBA", image.size, (0, 0, 0, 0)), False
    alpha = Image.fromarray(selection.astype(np.uint8) * 255, mode="L")
    result = image.convert("RGBA")
    result.putalpha(alpha)
    if background in BACKGROUND_COLORS:
        canvas = Image.new("RGBA", result.size, BACKGROUND_COLORS[background] + (255,))
        return Image.alpha_composite(canvas, result).convert("RGB"), True
    array = np.array(result)
    array[array[..., 3] == 0, :3] = 0
    return Image.fromarray(array, "RGBA"), True


def mask_image(label_map: np.ndarray, spec: ModelSpec, names: list[str], rows: list[dict]) -> Image.Image:
    height, width = label_map.shape
    output = np.zeros((height, width, 4), dtype=np.uint8)
    selected = set(names)
    for row in rows:
        region = label_map == spec.labels[row["name"]]
        if not region.any():
            continue
        red, green, blue = _hex_rgb(row["color"])
        output[region] = (red, green, blue, 235 if row["name"] in selected else 55)
    return Image.fromarray(output, "RGBA")


def overlay_image(image: Image.Image, label_map: np.ndarray, spec: ModelSpec, names: list[str], rows: list[dict]) -> Image.Image:
    base = image.convert("RGB")
    dimmed = Image.blend(base, Image.new("RGB", base.size, (0, 0, 0)), 0.5)
    height, width = label_map.shape
    layer = np.zeros((height, width, 4), dtype=np.uint8)
    selected = set(names)
    for row in rows:
        if row["name"] not in selected:
            continue
        region = label_map == spec.labels[row["name"]]
        if not region.any():
            continue
        red, green, blue = _hex_rgb(row["color"])
        layer[region] = (red, green, blue, 168)
    tint = Image.fromarray(layer, "RGBA")
    return Image.alpha_composite(dimmed.convert("RGBA"), tint).convert("RGB")


def _image_url(image: Image.Image, edge: int = 2400) -> str:
    import base64

    preview = image.copy()
    preview.thumbnail((edge, edge), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    if preview.mode in {"RGBA", "LA"} or (preview.mode == "P" and "transparency" in preview.info):
        preview.save(buffer, format="PNG", compress_level=4)
        mime = "image/png"
    else:
        preview.convert("RGB").save(buffer, format="JPEG", quality=90)
        mime = "image/jpeg"
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def thumbnail(path: str, edge: int = 360) -> str:
    """A cut-out thumbnail on a checkerboard, so the alpha channel reads."""
    import base64

    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw)
        alpha = image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info)
        if alpha:
            rgba = image.convert("RGBA")
            rgba.thumbnail((edge, edge), Image.Resampling.LANCZOS)
            tile = max(8, edge // 18)
            board = Image.new("RGB", rgba.size, (232, 232, 232))
            draw = ImageDraw.Draw(board)
            for y in range(0, rgba.height, tile):
                for x in range(0, rgba.width, tile):
                    if ((x // tile) + (y // tile)) % 2:
                        draw.rectangle([x, y, x + tile - 1, y + tile - 1], fill=(204, 204, 204))
            board.paste(rgba, mask=rgba.getchannel("A"))
            image = board
        else:
            image = image.convert("RGB")
            image.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=84)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _stem(path: str) -> str:
    stem = os.path.splitext(os.path.basename(path or ""))[0]
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")
    return (stem or "image")[:80]


def _write_detail(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _write_text(path: Path, payload: dict, rows: list[dict]) -> None:
    lines = [f"Model: {payload.get('model_label')}"]
    kept = ", ".join(payload.get("kept") or []) or "none"
    lines.append(f"Kept: {kept}")
    for row in rows:
        lines.append(f"{row['name']} {row['percent']:.2f}%")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _load_entry(item_id: str, entry: dict) -> tuple[Image.Image, np.ndarray]:
    cached = _cache.get(item_id)
    if cached is not None and cached.get("entry") is entry:
        _cache.move_to_end(item_id)
        return cached["image"], cached["labels"]
    image = _prepare(entry["image"], entry["edge"])
    with Image.open(entry["labels"]) as raw:
        labels = np.array(raw.convert("L"), dtype=np.uint8)
    if labels.shape != (image.height, image.width):
        labels = np.array(
            Image.fromarray(labels, mode="L").resize(image.size, Image.Resampling.NEAREST),
            dtype=np.uint8,
        )
    _cache[item_id] = {"entry": entry, "image": image, "labels": labels}
    _cache.move_to_end(item_id)
    while len(_cache) > _CACHE_SIZE:
        _cache.popitem(last=False)
    return image, labels


def render_saved(item_id: str, categories, background: str = "transparent", view: str = "cutout") -> dict:
    item_id = str(item_id or "")
    view = view if view in VIEWS else "cutout"
    background = background if background in BACKGROUNDS else "transparent"
    with _render_lock:
        entry = _entries.get(item_id)
        if not entry:
            return {"ok": False, "error": "Segment this image first."}
        spec = get_spec(entry["model"])
        image, label_map = _load_entry(item_id, entry)
        rows = analyze(label_map, spec)
        names = _selection(spec, categories)
        kept_names = [name for name in names if any(row["name"] == name for row in rows)]
        folder = Path(entry["folder"])
        stem = entry["stem"]

        cutout, kept = cutout_image(image, label_map, spec, names, background)
        chosen = cutout
        if view == "mask":
            chosen = mask_image(label_map, spec, names, rows)
        elif view == "overlay":
            chosen = overlay_image(image, label_map, spec, names, rows)

        payload = dict(entry["detail"])
        payload.update(
            {
                "background": background,
                "selected": names,
                "kept": kept_names,
                "empty": not kept,
                "categories": rows,
            }
        )
        try:
            cutout.save(folder / f"{stem}.png", format="PNG")
            if view == "mask":
                chosen.save(folder / f"{stem}.mask.png", format="PNG")
            elif view == "overlay":
                chosen.save(folder / f"{stem}.overlay.png", format="PNG")
            _write_detail(folder / f"detailed_json-{stem}.json", payload)
            _write_text(folder / f"{stem}.txt", payload, rows)
        except OSError:
            log.debug("Could not update the segmentation files", exc_info=True)

        return {
            "ok": True,
            "url": _image_url(chosen),
            "view": view,
            "model": spec.key,
            "model_label": spec.label,
            "device": entry["device"],
            "seconds": entry["seconds"],
            "width": image.width,
            "height": image.height,
            "selected": names,
            "kept": kept_names,
            "empty": not kept,
            "stats": rows,
            "detected": [row["name"] for row in rows if row["clothing"]],
        }


def rebuild_zip(folder_path: str) -> str:
    """Zip the current files in a run folder, replacing the previous archive."""
    folder = Path(str(folder_path or ""))
    if not folder.is_dir():
        return ""
    for old in folder.glob("MultiTagger-*.zip"):
        try:
            old.unlink()
        except OSError:
            pass
    destination = folder / f"MultiTagger-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"
    try:
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.iterdir()):
                if path.is_file() and path != destination:
                    archive.write(path, arcname=path.name)
    except OSError:
        log.warning("Could not rebuild the clothing zip", exc_info=True)
        return ""
    return str(destination)


def run(items, settings, progress) -> dict:
    spec = get_spec(settings.get("model"))
    edge = _clamp(settings.get("edge"), DEFAULT_EDGE, MIN_EDGE, MAX_EDGE)
    background = settings.get("background") if settings.get("background") in BACKGROUNDS else "transparent"
    requested = _selection(spec, settings.get("categories"))
    folder = outputs_dir() / ("clothes-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    folder.mkdir(parents=True, exist_ok=True)

    results: dict = {}
    warnings: list[str] = []
    packaged: list[tuple[str, str]] = []
    counters: dict[str, int] = {}
    total = max(1, len(items))
    device = "CPU"

    _notify(progress, f"Preparing {spec.label}…", 0.01)
    ensure(spec, progress)
    _notify(progress, f"Loading {spec.label}…", 0.03)
    with _lock:
        _load(spec)
        device = "GPU" if _device == "cuda" else "CPU"

    for index, item in enumerate(items):
        if cancelled():
            warnings.append("Stopped.")
            break
        path = item.get("path") or ""
        item_id = str(item.get("id") or "")
        name = _stem(path)
        if not path or not os.path.isfile(path):
            warnings.append(f"{name}: the file is missing")
            continue
        try:
            counters[name] = counters.get(name, 0) + 1
            if counters[name] > 1:
                name = f"{name}_{counters[name]:02d}"
            _notify(progress, f"Segmenting {index + 1}/{total}…", 0.05 + 0.9 * index / total)
            image = _prepare(path, edge)
            label_map, seconds = _predict(image, spec)
            device = "GPU" if _device == "cuda" else "CPU"
            rows = analyze(label_map, spec)
            detected = [row["name"] for row in rows if row["clothing"]]
            names = requested
            kept_names = [entry for entry in names if any(row["name"] == entry for row in rows)]
            if not names:
                warnings.append(f"{name}: no categories are ticked, so the cut-out is empty")
            elif not kept_names:
                warnings.append(
                    f"{name}: none of the ticked categories were found, so the cut-out is empty"
                )

            cutout, kept = cutout_image(image, label_map, spec, names, background)
            mask = mask_image(label_map, spec, names, rows)
            overlay = overlay_image(image, label_map, spec, names, rows)

            detail = {
                "model": spec.key,
                "model_label": spec.label,
                "device": device,
                "seconds": round(seconds, 2),
                "width": image.width,
                "height": image.height,
                "background": background,
                "selected": list(names),
                "kept": kept_names,
                "empty": not kept,
                "categories": rows,
                "detected": detected,
            }

            cutout_path = folder / f"{name}.png"
            labels_path = folder / f"{name}.labels.png"
            mask_path = folder / f"{name}.mask.png"
            overlay_path = folder / f"{name}.overlay.png"
            cutout.save(cutout_path, format="PNG")
            Image.fromarray(label_map, mode="L").save(labels_path, format="PNG")
            mask.save(mask_path, format="PNG")
            overlay.save(overlay_path, format="PNG")
            _write_detail(folder / f"detailed_json-{name}.json", detail)
            _write_text(folder / f"{name}.txt", detail, rows)
            for produced in (cutout_path, labels_path, mask_path, overlay_path, folder / f"{name}.txt", folder / f"detailed_json-{name}.json"):
                packaged.append((str(produced), produced.name))
            source_path = source_file(folder, name, item.get("source"))
            if source_path:
                packaged.append((source_path, os.path.basename(source_path)))

            entry = {
                "image": path,
                "labels": str(labels_path),
                "folder": str(folder),
                "stem": name,
                "model": spec.key,
                "edge": edge,
                "device": device,
                "seconds": round(seconds, 2),
                "detail": detail,
            }
            _entries[item_id] = entry
            _cache.pop(item_id, None)

            payload = dict(detail)
            payload["item"] = item_id
            payload["stem"] = name
            results[item_id] = payload
            _notify(
                progress,
                f"Segmented {index + 1}/{total}.",
                0.05 + 0.9 * (index + 1) / total,
                {"id": item_id, "result": payload},
            )
        except Exception as exc:
            log.warning("Segmentation failed for %s", path, exc_info=True)
            warnings.append(f"{name}: {exc}")

    zip_path = ""
    if packaged:
        zip_path = str(folder / f"MultiTagger-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for source, arcname in packaged:
                try:
                    archive.write(source, arcname=arcname)
                except OSError:
                    pass
    return {
        "results": results,
        "warnings": warnings,
        "zip": zip_path,
        "output_dir": str(folder),
    }
