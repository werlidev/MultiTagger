"""Qwen3.5 picture captioner. CUDA first, CPU fallback, model downloaded on demand."""

from __future__ import annotations

import gc
import logging
import os
import re
import shutil
import threading
import time
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageOps

from modules.caption_prompts import DEFAULT_CAPTION_PROMPT, SYSTEM_PROMPTS
from modules.download import ensure_files, model_ready
from modules.gallery import source_file
from modules.paths import outputs_dir
from modules.runtime import cancelled

log = logging.getLogger("multitagger.captioner")

FILES = (
    "config.json",
    "generation_config.json",
    "processor_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "chat_template.jinja",
    "model.safetensors",
)
MODELS = {
    "agentlans/Qwen3.5-0.8B-Picture-Captioner-v1.2": "Qwen3.5 0.8B Captioner v1.2",
    "agentlans/Qwen3.5-0.8B-Picture-Captioner": "Qwen3.5 0.8B Captioner v1.0",
}
MODEL_IDS = tuple(MODELS)
DEFAULT_MODEL = "agentlans/Qwen3.5-0.8B-Picture-Captioner-v1.2"
DEFAULT_REQUEST = "Describe this image accurately and concisely."
MAX_IMAGE_EDGE = 768

_lock = threading.RLock()
_model = None
_processor = None
_repo = None
_device = None
_dtype = None
_torch_loaded = False


def _notify(progress, message, fraction=None) -> None:
    if not progress:
        return
    try:
        progress(message, fraction)
    except TypeError:
        progress(message)


def catalog() -> list[dict]:
    return [
        {
            "id": repo,
            "label": label,
            "ready": model_ready("captioner", repo, FILES),
        }
        for repo, label in MODELS.items()
    ]


def unload() -> None:
    global _model, _processor, _repo, _device, _dtype
    with _lock:
        _model = None
        _processor = None
        _repo = None
        _device = None
        _dtype = None
    gc.collect()
    if not _torch_loaded:
        return
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        log.debug("Could not clear the CUDA cache", exc_info=True)


def _choose_device():
    import torch

    if torch.cuda.is_available():
        try:
            free, _total = torch.cuda.mem_get_info()
            if free >= 2_400 * 1024 * 1024:
                torch.zeros(1, device="cuda")
                return "cuda", torch.float16
            log.info("Not enough free VRAM for the captioner; using the CPU")
        except Exception:
            log.warning("CUDA is not usable for the captioner; using the CPU", exc_info=True)
    return "cpu", torch.float32


def _load(repo: str, progress=None) -> None:
    global _model, _processor, _repo, _device, _dtype, _torch_loaded
    repo = repo if repo in MODELS else DEFAULT_MODEL
    with _lock:
        if _repo == repo and _model is not None:
            return
        unload()
        _notify(progress, "Preparing the caption model…", 0.02)
        files = ensure_files("captioner", repo, FILES, progress)
        folder = Path(files["config.json"]).parent
        _notify(progress, "Loading the caption model…", 0.04)
        from transformers import AutoModelForImageTextToText, AutoProcessor
        import torch

        _torch_loaded = True
        processor = AutoProcessor.from_pretrained(folder)
        processor.image_processor.size = {
            "shortest_edge": 256 * 256,
            "longest_edge": MAX_IMAGE_EDGE * MAX_IMAGE_EDGE,
        }
        device, dtype = _choose_device()
        model = None
        try:
            model = AutoModelForImageTextToText.from_pretrained(
                folder,
                dtype=dtype,
                attn_implementation="sdpa",
            )
            model.to(device)
            model.eval()
        except Exception:
            if device != "cuda":
                raise
            log.warning("Captioner could not start on CUDA; retrying on the CPU", exc_info=True)
            try:
                del model
            except UnboundLocalError:
                pass
            torch.cuda.empty_cache()
            device, dtype = "cpu", torch.float32
            model = AutoModelForImageTextToText.from_pretrained(
                folder,
                dtype=dtype,
                attn_implementation="sdpa",
            )
            model.to(device)
            model.eval()
        _model = model
        _processor = processor
        _repo = repo
        _device = device
        _dtype = dtype
        _notify(progress, f"Caption model ready on the {'GPU' if device == 'cuda' else 'CPU'}.", 0.08)


def _prepare_image(path: str) -> Image.Image:
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw)
        if image.mode != "RGB":
            image = image.convert("RGBA")
            canvas = Image.new("RGBA", image.size, (255, 255, 255, 255))
            canvas.alpha_composite(image)
            image = canvas.convert("RGB")
        image.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE), Image.Resampling.LANCZOS)
        image.load()
        return image.copy()


def _messages(image, system: str, request: str) -> list[dict]:
    content = []
    if image is not None:
        content.append({"type": "image", "image": image})
    content.append({"type": "text", "text": request})
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": content})
    return messages


def _generate(image, system: str, request: str, temperature: float, max_tokens: int, progress=None, on_token=None, repo: str | None = None):
    import torch
    from transformers import StoppingCriteria, StoppingCriteriaList

    class _Cancel(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            return cancelled()

    with _lock:
        _load(repo or DEFAULT_MODEL, progress)
        messages = _messages(image, system, request)
        inputs = _processor.apply_chat_template(
            messages,
            add_generation_prompt=True,
            enable_thinking=False,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
        ).to(_device)
        input_tokens = int(inputs["input_ids"].shape[-1])
        options = {
            "max_new_tokens": max_tokens,
            "do_sample": temperature > 0,
            "use_cache": True,
            "stopping_criteria": StoppingCriteriaList([_Cancel()]),
        }
        if temperature > 0:
            options.update(temperature=temperature, top_p=0.9, top_k=40)
        _notify(progress, "Writing…", 0.55)
        started = time.monotonic()
        with torch.inference_mode():
            output = _model.generate(**inputs, **options)
        seconds = time.monotonic() - started
        text = _processor.tokenizer.decode(output[0, input_tokens:], skip_special_tokens=True).strip()
        if on_token and text:
            on_token(text)
        return text, seconds


DESCRIBE_SYSTEM = (
    "Describe the image in two or three plain sentences. Name the main subject, the clothing, "
    "the objects held or worn, and the setting. One flowing caption, no lists, no preamble."
)


def describe(path: str, progress=None) -> tuple[str, float]:
    """A plain, factual caption of one image, used by the grounding tab."""
    image = _prepare_image(path)
    return _generate(image, DESCRIBE_SYSTEM, "Describe this image.", 0.2, 256, progress=progress)


def generate_text(text: str, system: str, progress=None, on_token=None) -> str:
    value = (text or "").strip()
    if not value:
        return ""
    result, _seconds = _generate(
        None,
        system,
        value,
        temperature=0.7,
        max_tokens=768,
        progress=progress,
        on_token=on_token,
    )
    return result


def _stem(path: str) -> str:
    stem = os.path.splitext(os.path.basename(path or ""))[0]
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")
    return (stem or "image")[:80]


def _clamp_temperature(value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.6
    return number if 0 <= number <= 2 else 0.6


def _clamp_tokens(value) -> int:
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return 768
    return max(1, min(4096, number))


def run(items, settings, progress) -> dict:
    repo = settings.get("model")
    repo = repo if repo in MODELS else DEFAULT_MODEL
    prompt_key = settings.get("prompt") or DEFAULT_CAPTION_PROMPT
    request = str(settings.get("request") or "").strip()
    if prompt_key == "Custom":
        system = request
        user = DEFAULT_REQUEST
        if not system:
            system = ""
    else:
        system = SYSTEM_PROMPTS.get(prompt_key, SYSTEM_PROMPTS[DEFAULT_CAPTION_PROMPT])
        user = request or DEFAULT_REQUEST
    temperature = _clamp_temperature(settings.get("temperature"))
    max_tokens = _clamp_tokens(settings.get("max_tokens"))

    folder = outputs_dir() / ("caption-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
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
                progress(f"Image {index + 1}/{total}", 0.05 + 0.9 * index / total)
                image = _prepare_image(path)
                text, seconds = _generate(
                    image,
                    system,
                    user,
                    temperature,
                    max_tokens,
                    progress=lambda message, fraction=None: progress(message, 0.05 + 0.9 * (index + (fraction or 0)) / total),
                    repo=repo,
                )
                results[item.get("id")] = {
                    "text": text,
                    "fields": [{"id": "caption", "label": "Caption", "value": text, "rows": 10}],
                    "prompt_source": text,
                    "prompt": "",
                    "model": repo,
                    "device": "GPU" if _device == "cuda" else "CPU",
                    "seconds": round(seconds, 1),
                }
                (folder / f"{name}.txt").write_text(text, encoding="utf-8")
                packaged.append((str(folder / f"{name}.txt"), f"{name}.txt"))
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
            except Exception as exc:
                log.warning("Caption failed for %s", path, exc_info=True)
                warnings.append(f"{name}: {exc}")
    finally:
        pass

    zip_path = ""
    if packaged:
        zip_path = str(folder / f"MultiTagger-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for source, arcname in packaged:
                archive.write(source, arcname=arcname)
    return {"results": results, "warnings": warnings, "zip": zip_path, "output_dir": str(folder)}

