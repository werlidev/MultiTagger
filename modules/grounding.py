"""Ostris Caption Grounding 2B: find the places a caption names, on the image.

The model takes the picture plus the caption with each word numbered, and
answers one line per phrase: ``first last x1 y1 x2 y2 [x1 y1 x2 y2 ...]`` with
the box on a 0 to 1000 scale of the image. Everything here is built around that
one contract: number the words in, parse the numbers out.
"""

from __future__ import annotations

import gc
import logging
import os
import re
import shutil
import threading
import time
import zipfile
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageOps

from modules.gallery import source_file
from modules.paths import models_dir, outputs_dir, repo_folder
from modules.runtime import cancelled

log = logging.getLogger("multitagger.grounding")

MODEL_ID = "ostris/caption_grounding_2B"
LABEL = "Ostris Caption Grounding 2B"
WEIGHTS = "ostris_caption_grounding_2B.safetensors"
FILES = (
    "config.json",
    "generation_config.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "chat_template.jinja",
    "model.safetensors.index.json",
    "video_preprocessor_config.json",
    WEIGHTS,
)
MODES = ("auto", "gpu", "low", "cpu")
MODE_LABELS = {
    "auto": "Auto (fits the card)",
    "gpu": "FP16 on the GPU",
    "low": "FP16, split with the CPU",
    "cpu": "CPU only",
}
EDGES = (512, 768, 1024)
DEFAULT_EDGE = 1024
DEFAULT_TOKENS = 1024
MAX_TOKENS = 2048
MIN_IMAGE_EDGE = 64

_lock = threading.RLock()
_model = None
_processor = None
_mode = None
_device = "cpu"
_torch_loaded = False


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


def _candidates() -> tuple[Path, ...]:
    return (
        models_dir() / "caption_grounding" / "caption_grounding",
        repo_folder("grounding", MODEL_ID),
    )


def folder() -> Path:
    """Where the weights live. The plain `hf download` folder is accepted too."""
    places = _candidates()
    for path in places:
        if (path / WEIGHTS).is_file() and (path / "config.json").is_file():
            return path
    for path in places:
        try:
            if path.is_dir() and any(path.iterdir()):
                return path
        except OSError:
            continue
    return places[-1]


def ready() -> bool:
    base = folder()
    try:
        return all((base / name).is_file() and (base / name).stat().st_size > 0 for name in FILES)
    except OSError:
        return False


def catalog() -> list[dict]:
    return [{"id": MODEL_ID, "label": LABEL, "ready": ready(), "folder": str(folder())}]


def ensure(progress=None) -> Path:
    """Download only the files that are missing, into the same folder."""
    base = folder()
    missing = [name for name in FILES if not (base / name).is_file() or (base / name).stat().st_size == 0]
    if not missing:
        return base
    from huggingface_hub import hf_hub_download

    for name in missing:
        _notify(progress, f"Downloading {LABEL} / {name}")
        try:
            hf_hub_download(repo_id=MODEL_ID, filename=name, local_dir=str(base))
        except TypeError:
            hf_hub_download(repo_id=MODEL_ID, filename=name, local_dir=str(base), local_dir_use_symlinks=False)
    return base


def unload() -> None:
    global _model, _processor, _mode, _device
    with _lock:
        _model = None
        _processor = None
        _mode = None
        _device = "cpu"
    gc.collect()
    if not _torch_loaded:
        return
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        log.debug("Could not clear the CUDA cache", exc_info=True)


def _free_gib() -> float:
    try:
        import torch

        if torch.cuda.is_available():
            free, _total = torch.cuda.mem_get_info()
            return free / 1024**3
    except Exception:
        log.debug("Could not read the free VRAM", exc_info=True)
    return 0.0


def _resolve(mode: str) -> str:
    mode = mode if mode in MODES else "auto"
    if mode == "auto":
        free = _free_gib()
        if free >= 4.7:
            return "gpu"
        return "low" if free >= 2.6 else "cpu"
    return mode


def _load(mode: str, progress=None) -> None:
    global _model, _processor, _mode, _device, _torch_loaded
    wanted = _resolve(mode)
    with _lock:
        if _model is not None and (wanted == _mode or (mode == "auto" and _mode in {"gpu", "low"})):
            # A loaded model is holding the VRAM the check counts as free.
            return
        unload()
        _notify(progress, "Preparing the grounding model…", 0.02)
        base = ensure(progress)
        _notify(progress, f"Loading {LABEL} ({MODE_LABELS.get(wanted, wanted)})…", 0.06)

        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        _torch_loaded = True
        _processor = AutoProcessor.from_pretrained(base)

        kwargs = {"dtype": torch.float16, "attn_implementation": "sdpa"}
        if wanted == "cpu":
            _notify(progress, "Loading the grounding model on the CPU, this is patient work…", 0.08)
            model = AutoModelForImageTextToText.from_pretrained(
                base,
                dtype=torch.float32,
                attn_implementation="sdpa",
            )
            model.to("cpu")
            device = "cpu"
        else:
            free = _free_gib()
            budget = free - 0.4 if wanted == "gpu" else max(2.0, free - 1.7)
            log.info("Grounding model: mode %s, %.1f GiB free, budget %.1f GiB", wanted, free, budget)
            model, device = _load_split(base, budget, progress, **kwargs)
        model.eval()
        _model = model
        _mode = wanted
        _device = device
        _notify(progress, f"Grounding model ready on the {'GPU' if device == 'cuda' else 'CPU'}.", 0.1)


def _load_split(base, budget: float, progress, **kwargs):
    """Place as much of the model on the card as the budget allows, rest on the CPU."""
    import torch
    from transformers import AutoModelForImageTextToText

    for attempt in (budget, max(1.8, budget - 0.8)):
        memory = {0: f"{max(1.0, attempt):.2f}GiB", "cpu": "64GiB"}
        try:
            model = AutoModelForImageTextToText.from_pretrained(
                base,
                device_map="auto",
                max_memory=memory,
                low_cpu_mem_usage=True,
                **kwargs,
            )
        except (RuntimeError, ValueError, torch.cuda.OutOfMemoryError) as exc:
            log.warning("Grounding model did not fit in %.1f GiB: %s", attempt, exc)
            try:
                del model
            except UnboundLocalError:
                pass
            torch.cuda.empty_cache()
            continue
        return model, "cuda"
    raise RuntimeError("The grounding model did not fit on the GPU, even split with the CPU.")


def _prepare_image(path: str, edge: int) -> Image.Image:
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw)
        if image.mode != "RGB":
            image = image.convert("RGBA")
            canvas = Image.new("RGBA", image.size, (255, 255, 255, 255))
            canvas.alpha_composite(image)
            image = canvas.convert("RGB")
        longest = max(1, min(4096, int(edge)))
        area = longest * longest
        image.thumbnail((longest, longest), Image.Resampling.LANCZOS)
        image.load()
        prepared = image.copy()
    _processor.image_processor.size = {"shortest_edge": max(256 * 256, MIN_IMAGE_EDGE ** 2), "longest_edge": area}
    return prepared


def _numbered(words: list[str]) -> str:
    return " ".join(f"{index}:{word}" for index, word in enumerate(words))


class _Cancel:
    """Stopping criterion; transformers only calls it with tensor arguments."""

    def __call__(self, input_ids=None, scores=None, **kwargs):
        return cancelled()


def _ground_one(path: str, caption: str, edge: int, max_tokens: int) -> tuple[str, float]:
    import torch
    from transformers import StoppingCriteriaList

    image = _prepare_image(path, edge)
    words = caption.split()
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {"type": "text", "text": _numbered(words)},
            ],
        }
    ]
    inputs = _processor.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    )
    device = getattr(_model, "device", "cpu")
    inputs = {name: value.to(device) for name, value in inputs.items() if hasattr(value, "to")}
    started = time.monotonic()
    with torch.inference_mode():
        output = _model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            do_sample=False,
            use_cache=True,
            stopping_criteria=StoppingCriteriaList([_Cancel()]),
        )
    seconds = time.monotonic() - started
    text = _processor.decode(output[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
    return text, seconds


def _clamp_int(value, fallback: int, low: int, high: int) -> int:
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return fallback
    return max(low, min(high, number))


def parse_answer(answer: str, words: list[str]) -> list[dict]:
    """One phrase per line: first last x1 y1 x2 y2 [more boxes]."""
    phrases: list[dict] = []
    seen: dict[tuple[int, int], dict] = {}
    for line in (answer or "").splitlines():
        numbers = [int(value) for value in re.findall(r"-?\d+", line)]
        if len(numbers) < 6:
            continue
        first, last = numbers[0], numbers[1]
        if not 0 <= first <= last < len(words):
            continue
        coordinates = numbers[2:]
        coordinates = coordinates[: (len(coordinates) // 4) * 4]
        boxes = []
        for index in range(0, len(coordinates), 4):
            x1, y1, x2, y2 = coordinates[index: index + 4]
            x1, x2 = sorted((max(0, min(1000, x1)), max(0, min(1000, x2))))
            y1, y2 = sorted((max(0, min(1000, y1)), max(0, min(1000, y2))))
            if x2 - x1 < 2 or y2 - y1 < 2:
                continue
            boxes.append([x1, y1, x2, y2])
        if not boxes:
            continue
        key = (first, last)
        if key in seen:
            seen[key]["boxes"].extend(boxes)
            continue
        phrase = {
            "first": first,
            "last": last,
            "text": " ".join(words[first: last + 1]),
            "boxes": boxes,
        }
        seen[key] = phrase
        phrases.append(phrase)
    phrases.sort(key=lambda item: (item["first"], item["last"]))
    return phrases


def boxes_lines(phrases: list[dict]) -> str:
    lines = []
    for phrase in phrases:
        numbers = [phrase["first"], phrase["last"]]
        for box in phrase["boxes"]:
            numbers.extend(box)
        lines.append(" ".join(str(value) for value in numbers))
    return "\n".join(lines)


def read_caption(path: str) -> str:
    """A caption file sitting beside the image, the way AI Toolkit keeps them."""
    target = Path(path)
    for name in (target.with_suffix(".txt"), target.with_suffix(".caption")):
        try:
            if name.is_file() and name.stat().st_size < 64 * 1024:
                text = name.read_text(encoding="utf-8", errors="replace").strip()
                if text:
                    return text
        except OSError:
            continue
    return ""


def _stem(path: str) -> str:
    stem = os.path.splitext(os.path.basename(path or ""))[0]
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")
    return (stem or "image")[:80]


def describe(path: str, progress=None) -> str:
    """Write a plain caption with the Qwen captioner, used when the box is empty."""
    from modules import captioner

    text, _seconds = captioner.describe(path, progress=progress)
    return text


def run(items, settings, progress) -> dict:
    mode = settings.get("quantize") if settings.get("quantize") in MODES else "auto"
    edge = _clamp_int(settings.get("edge"), DEFAULT_EDGE, 256, 1024)
    max_tokens = _clamp_int(settings.get("max_tokens"), DEFAULT_TOKENS, 64, MAX_TOKENS)
    recaption = bool(settings.get("recaption"))
    typed = settings.get("captions") if isinstance(settings.get("captions"), dict) else {}
    folder = outputs_dir() / ("ground-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    folder.mkdir(parents=True, exist_ok=True)

    results: dict = {}
    warnings: list[str] = []
    packaged: list[tuple[str, str]] = []
    counters: dict[str, int] = {}
    total = max(1, len(items))

    captions: dict[str, str] = {}
    for item in items:
        item_id = item.get("id")
        path = item.get("path") or ""
        text = str(typed.get(item_id) or "").strip()
        if not text and path:
            text = read_caption(path)
        captions[item_id] = text

    needs_caption = [
        item for item in items
        if recaption or not captions.get(item.get("id"))
    ]
    if needs_caption:
        from modules import captioner

        unload()
        for index, item in enumerate(needs_caption):
            if cancelled():
                break
            path = item.get("path")
            if not path or not os.path.isfile(path):
                continue
            _notify(
                progress,
                f"Writing a caption {index + 1}/{len(needs_caption)}…",
                0.02 + 0.2 * index / max(1, len(needs_caption)),
            )
            try:
                text = describe(path)
                if text:
                    captions[item.get("id")] = text
            except Exception as exc:
                log.warning("Caption failed for %s", path, exc_info=True)
                warnings.append(f"{_stem(path)}: the captioner failed ({exc})")
        captioner.unload()

    if not cancelled():
        _load(mode, progress)

    for index, item in enumerate(items):
        if cancelled():
            warnings.append("Stopped.")
            break
        path = item.get("path")
        item_id = item.get("id")
        name = _stem(path)
        try:
            if not path or not os.path.isfile(path):
                warnings.append(f"{name}: file is missing")
                continue
            counters[name] = counters.get(name, 0) + 1
            if counters[name] > 1:
                name = f"{name}_{counters[name]:02d}"
            caption = (captions.get(item_id) or "").strip()
            if not caption:
                warnings.append(f"{name}: no caption to ground")
                continue
            _notify(progress, f"Grounding {index + 1}/{total}…", 0.1 + 0.88 * index / total)
            answer, seconds = _ground_one(path, caption, edge, max_tokens)
            phrases = parse_answer(answer, caption.split())
            if not phrases and not cancelled():
                warnings.append(f"{name}: the model returned no boxes")
            payload = {
                "caption": caption,
                "words": caption.split(),
                "phrases": phrases,
                "answer": answer,
                "model": MODEL_ID,
                "device": "GPU" if _device == "cuda" else "CPU",
                "mode": _mode or mode,
                "seconds": round(seconds, 1),
            }
            results[item_id] = payload
            (folder / f"{name}.txt").write_text(caption, encoding="utf-8")
            packaged.append((str(folder / f"{name}.txt"), f"{name}.txt"))
            (folder / f"{name}.boxes.txt").write_text(boxes_lines(phrases), encoding="utf-8")
            packaged.append((str(folder / f"{name}.boxes.txt"), f"{name}.boxes.txt"))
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
            _notify(progress, f"Grounded {index + 1}/{total}.", 0.1 + 0.88 * (index + 1) / total, {"id": item_id, "result": payload})
        except Exception as exc:
            log.warning("Grounding failed for %s", path, exc_info=True)
            warnings.append(f"{name}: {exc}")

    zip_path = ""
    if packaged:
        zip_path = str(folder / f"MultiTagger-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for source, arcname in packaged:
                archive.write(source, arcname=arcname)
    return {"results": results, "warnings": warnings, "zip": zip_path, "output_dir": str(folder)}
