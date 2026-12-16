"""Kandinsky ImageSR 2.0 upscaling, GGUF Q8_0, one step, no prompt.

The model comes from the official Kandinsky Lab GGUF repo. The Q8_0 transformer
is 4.2 GB; the matching FLUX.1 VAE and the config bundle sit beside it in
``models/kandinsky/Kandinsky-ImageSR-2.0``. Everything is local after the first
download. x1 enhances at the native size, x2 and x4 upscale.
"""

from __future__ import annotations

import gc
import json
import logging
import math
import os
import re
import sys
import threading
import time
import zipfile
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageFilter

from modules.gallery import preview_url, thumbnail
from modules.paths import models_dir, outputs_dir
from modules.runtime import cancelled

_VENDOR = Path(__file__).resolve().parent.parent / "vendor"
if str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

log = logging.getLogger("multitagger.upscale")


class Stopped(Exception):
    """Raised between model tiles when the operator presses Stop."""

REPO = "kandinskylab/Kandinsky-ImageSR-2.0-GGUF"
WEIGHTS = "Kandinsky-ImageSR-2.0-x1-Q8_0.gguf"
FOLDER = "Kandinsky-ImageSR-2.0"
BUNDLE_FILES = (
    "model_index.json",
    "transformer/config.json",
    "vae/config.json",
    "vae/diffusion_pytorch_model.safetensors",
)
BUNDLE_BYTES = {
    "model_index.json": 300,
    "transformer/config.json": 500,
    "vae/config.json": 500,
    "vae/diffusion_pytorch_model.safetensors": 150_000_000,
}
WEIGHTS_BYTES = 4_243_504_000
SCALES = (1, 2, 4)
MAX_OUTPUT_SIDE = 8192
MIN_OUTPUT_SIDE = 64
FORMATS = ("png", "jpeg", "webp")
DEFAULT_FORMAT = "png"
DEFAULT_QUALITY = 95
DEFAULT_POLISH = 0
DEFAULT_OVERLAP = 0.25
DEFAULT_MAX_SIDE = 8192
CREATIVITY_LABELS = ("Faithful", "Faithful", "Gentle", "Gentle", "Balanced", "Detail", "Detail", "Inventive", "Inventive")
CREATIVITY_TIMESTEPS = {
    1: (0.005, 0.01, 0.015, 0.02, 0.025, 0.035, 0.05, 0.07, 0.10),
    2: (0.07, 0.086, 0.118, 0.134, 0.15, 0.18, 0.21, 0.27, 0.30),
    4: (0.17, 0.1885, 0.207, 0.2255, 0.244, 0.278, 0.312, 0.346, 0.38),
}
PRESETS = (
    {
        "id": "faithful",
        "label": "Faithful",
        "detail": "Keep the original, fix softness.",
        "scale": 2,
        "creativity": 1,
        "polish": 0,
    },
    {
        "id": "balanced",
        "label": "Balanced",
        "detail": "The default the model was tuned around.",
        "scale": 2,
        "creativity": 4,
        "polish": 0,
    },
    {
        "id": "portrait",
        "label": "Portrait",
        "detail": "Faces and skin, light detail.",
        "scale": 2,
        "creativity": 3,
        "polish": 12,
    },
    {
        "id": "text",
        "label": "Text safe",
        "detail": "Logos, type, line art. Almost no invention.",
        "scale": 2,
        "creativity": 0,
        "polish": 0,
    },
    {
        "id": "texture",
        "label": "Texture",
        "detail": "Fabric, foliage, grain. More detail.",
        "scale": 4,
        "creativity": 6,
        "polish": 10,
    },
    {
        "id": "max",
        "label": "Max",
        "detail": "4x and the strongest calibrated setting.",
        "scale": 4,
        "creativity": 8,
        "polish": 18,
    },
)

_LOCK = threading.RLock()
_PIPELINE = None
_LOADED = ""
_DEVICE = "cpu"
_ENTRIES: dict = {}
_TORCH_LOADED = False


def base_folder() -> Path:
    path = models_dir() / "kandinsky" / FOLDER
    path.mkdir(parents=True, exist_ok=True)
    return path


def weights_path() -> Path:
    return base_folder() / WEIGHTS


def _file_ok(path: Path, minimum: int) -> bool:
    try:
        return path.is_file() and path.stat().st_size >= minimum
    except OSError:
        return False


def missing_files() -> list[str]:
    base = base_folder()
    missing = [name for name, size in BUNDLE_BYTES.items() if not _file_ok(base / name, size)]
    if not _file_ok(weights_path(), WEIGHTS_BYTES - 1024 * 1024):
        missing.append(WEIGHTS)
    return missing


def ready() -> bool:
    return not missing_files()


def model_size() -> int:
    total = 0
    for path in (weights_path(), *[base_folder() / name for name in BUNDLE_FILES]):
        try:
            total += path.stat().st_size
        except OSError:
            pass
    return total


def catalog() -> list[dict]:
    return [
        {
            "id": "kandinsky-imagesr-2.0-q8",
            "label": "Kandinsky ImageSR 2.0 · Q8_0",
            "repo": REPO,
            "quant": "Q8_0",
            "weights": WEIGHTS,
            "ready": ready(),
            "folder": str(base_folder()),
            "size": WEIGHTS_BYTES,
            "vram": "4.4 GB of weights",
            "scales": list(SCALES),
            "creativity": 8,
            "license": "MIT weights · Apache-2.0 VAE",
        }
    ]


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


class _Meter:
    """Minimal tqdm replacement that forwards download progress to the UI."""

    def __init__(self, progress, label, start, span, *args, **kwargs):
        self.progress = progress
        self.label = label
        self.start = start
        self.span = span
        self.total = kwargs.get("total") or 0
        self.n = 0
        self.disable = True

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def update(self, amount=1):
        try:
            self.n += int(amount)
        except (TypeError, ValueError):
            return
        if not self.total:
            return
        fraction = min(1.0, max(0.0, self.n / self.total))
        _notify(
            self.progress,
            f"Downloading {self.label} · {fraction * 100:.0f}%",
            self.start + self.span * fraction,
        )

    def set_description(self, *_args, **_kwargs):
        return None

    def set_postfix(self, *_args, **_kwargs):
        return None

    def close(self):
        return None

    def refresh(self, *_args, **_kwargs):
        return None

    def reset(self, total=None):
        self.n = 0
        if total is not None:
            self.total = total


def _meter_factory(progress, label, start, span):
    def factory(*args, **kwargs):
        return _Meter(progress, label, start, span, *args, **kwargs)

    return factory


def ensure(progress=None) -> Path:
    """Download the config bundle and the Q8_0 transformer if they are missing."""
    base = base_folder()
    missing = missing_files()
    if not missing:
        return base
    from huggingface_hub import hf_hub_download

    _notify(progress, "Preparing the ImageSR model…", 0.01)
    total = len(missing)
    for index, name in enumerate(missing):
        start = 0.02 + 0.58 * index / max(1, total)
        span = 0.58 / max(1, total)
        label = "the transformer" if name == WEIGHTS else name.replace("/", " / ")
        _notify(progress, f"Downloading {label}…", start)
        try:
            hf_hub_download(
                repo_id=REPO,
                filename=name,
                local_dir=str(base),
                tqdm_class=_meter_factory(progress, label, start, span),
            )
        except TypeError:
            hf_hub_download(repo_id=REPO, filename=name, local_dir=str(base))
    still = missing_files()
    if still:
        raise RuntimeError("The Kandinsky ImageSR download did not finish: " + ", ".join(still))
    return base


def _torch():
    import torch

    return torch


def _empty_cache() -> None:
    if not _TORCH_LOADED:
        return
    try:
        torch = _torch()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        log.debug("Could not clear the CUDA cache", exc_info=True)


def unload() -> None:
    global _PIPELINE, _LOADED, _DEVICE
    with _LOCK:
        _PIPELINE = None
        _LOADED = ""
        _DEVICE = "cpu"
    gc.collect()
    _empty_cache()


def _vram_gb() -> float:
    try:
        torch = _torch()
        if not torch.cuda.is_available():
            return 0.0
        props = torch.cuda.get_device_properties(0)
        return float(props.total_memory) / (1024**3)
    except Exception:
        return 0.0


def _select_device() -> str:
    try:
        torch = _torch()
        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


def _enable_fp16_transformer() -> None:
    """Let the baked transformer run under FP16 autocast on pre-Ampere cards."""
    import torch
    from kandinsky_image_sr.baked_transformer import KandinskyImageSRBakedTransformer3DModel as cls

    if getattr(cls, "_multitagger_fp16", False):
        return
    from diffusers.models.modeling_outputs import Transformer2DModelOutput
    from diffusers.models.transformers.transformer_kandinsky import fractal_flatten, fractal_unflatten

    def forward(
        self,
        hidden_states,
        encoder_hidden_states,
        timestep,
        pooled_projections,
        visual_rope_pos,
        text_rope_pos,
        scale_factor=(1.0, 1.0, 1.0),
        sparse_params=None,
        return_dict=True,
        baked_timestep_indices=None,
    ):
        del encoder_hidden_states, pooled_projections, text_rope_pos
        if hidden_states.shape[2:4] != (self.baked_latent_size, self.baked_latent_size):
            raise ValueError(
                f"baked transformer expects {self.baked_latent_size}x{self.baked_latent_size} latents, "
                f"got {tuple(hidden_states.shape[2:4])}"
            )
        if self.config.baked_visual_modulation:
            if hidden_states.device.type != "cuda" or hidden_states.dtype not in (torch.float16, torch.bfloat16):
                raise ValueError("The baked modulation bundle requires a CUDA FP16 or BF16 transformer")
            if hidden_states.shape[0] != 1:
                raise ValueError("The baked modulation bundle requires one tile per transformer call")
        timestep_indices = (
            self._timestep_indices(timestep) if baked_timestep_indices is None else baked_timestep_indices
        )
        time_embed = self.time_embed_table.index_select(0, timestep_indices)
        visual_embed = self.visual_embeddings(hidden_states)
        visual_shape = visual_embed.shape[:-1]
        visual_rope = self.visual_rope_embeddings(visual_shape, visual_rope_pos, scale_factor)
        to_fractal = sparse_params["to_fractal"] if sparse_params is not None else False
        visual_embed, visual_rope = fractal_flatten(visual_embed, visual_rope, visual_shape, block_mask=to_fractal)
        for block in self.visual_transformer_blocks:
            visual_embed = block(visual_embed, time_embed, visual_rope, sparse_params, timestep_indices)
        visual_embed = fractal_unflatten(visual_embed, visual_shape, block_mask=to_fractal)
        output = self.out_layer(visual_embed, None, time_embed)
        if not return_dict:
            return output
        return Transformer2DModelOutput(sample=output)

    cls.forward = forward
    cls._multitagger_fp16 = True


def _compute_dtype(device: str):
    torch = _torch()
    if device != "cuda":
        return torch.float32
    major, minor = torch.cuda.get_device_capability(0)
    # Maxwell, Pascal and Volta have no native bfloat16. Float16 is both faster
    # and avoids the emulated bf16 path that can trip the Windows TDR watchdog.
    return torch.bfloat16 if (major, minor) >= (8, 0) else torch.float16


def _load_quantized(base: Path, device: str):
    """Official GGUF loader with a float16 path for pre-Ampere cards."""
    torch = _torch()
    dtype = _compute_dtype(device)
    if dtype == torch.bfloat16:
        from kandinsky_image_sr.quantization import load_quantized_pipeline

        return load_quantized_pipeline(str(base), str(weights_path()), device)

    import gguf
    from accelerate import init_empty_weights
    from diffusers.models.model_loading_utils import load_gguf_checkpoint
    from diffusers.quantizers.gguf.utils import GGUFLinear, GGUFParameter
    from kandinsky_image_sr import KandinskyImageSRBakedTransformer3DModel, KandinskyImageSRPipeline
    from kandinsky_image_sr.quantization import GGUF_ARCHITECTURE, GGUF_CONFIG, gguf_config

    _enable_fp16_transformer()
    cls = KandinskyImageSRBakedTransformer3DModel
    config = cls.load_config(str(base), subfolder="transformer")
    reader = gguf.GGUFReader(str(weights_path()))
    architecture = reader.get_field("general.architecture")
    stored_config = reader.get_field(GGUF_CONFIG)
    if architecture is None or architecture.contents() != GGUF_ARCHITECTURE:
        raise ValueError(f"{weights_path().name} is not a Kandinsky ImageSR GGUF file")
    if stored_config is None or stored_config.contents() != gguf_config(config):
        raise ValueError("The GGUF transformer config does not match the base ImageSR model")
    del reader

    with init_empty_weights(include_buffers=False):
        transformer = cls.from_config(config)
    expected = transformer.state_dict()
    tensors = load_gguf_checkpoint(str(weights_path()), return_tensors=True)
    if tensors.keys() != expected.keys():
        raise ValueError("The GGUF tensor names do not match the ImageSR transformer")

    target = torch.device(device)
    for name, value in tensors.items():
        if isinstance(value, GGUFParameter):
            owner, _, attr = name.rpartition(".")
            original = transformer.get_submodule(owner)
            if attr != "weight" or not isinstance(original, torch.nn.Linear) or value.quant_shape != expected[name].shape:
                raise ValueError(f"GGUF tensor {name!r} does not match a transformer linear layer")
            parent, _, child = owner.rpartition(".")
            replacement = GGUFLinear(
                original.in_features,
                original.out_features,
                bias=original.bias is not None,
                compute_dtype=dtype,
                device="meta",
            )
            replacement.requires_grad_(False)
            replacement.weight = value.to(target)
            transformer.get_submodule(parent).set_submodule(child, replacement)
            tensors[name] = replacement.weight
        else:
            keep_fp32 = any(key in name.split(".") for key in cls._keep_in_fp32_modules)
            tensors[name] = value.to(device=target, dtype=torch.float32 if keep_fp32 else dtype)
    transformer.load_state_dict(tensors, strict=True, assign=True)
    transformer = transformer.to(device=target).requires_grad_(False).eval()

    pipeline = KandinskyImageSRPipeline.from_pretrained(str(base), transformer=transformer, dtype=dtype)
    pipeline.vae.to(target)
    return pipeline


def load(progress=None) -> None:
    global _PIPELINE, _LOADED, _DEVICE, _TORCH_LOADED
    with _LOCK:
        key = f"{FOLDER}:{WEIGHTS}"
        if _PIPELINE is not None and _LOADED == key:
            return
        if _PIPELINE is not None:
            unload()
        import torch

        _TORCH_LOADED = True
        device = _select_device()
        if device != "cuda":
            raise RuntimeError(
                "Kandinsky ImageSR 2.0 needs an NVIDIA GPU with CUDA. "
                "This model is not wired for the CPU; use a CUDA machine or the official Space."
            )
        try:
            import diffusers  # noqa: F401
            import gguf  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "Kandinsky ImageSR needs diffusers and gguf. Run: pip install -r requirements.txt"
            ) from exc
        base = ensure(progress)
        _notify(progress, "Loading Kandinsky ImageSR 2.0…", 0.62)
        started = time.time()
        try:
            pipe = _load_quantized(base, device)
        except torch.cuda.OutOfMemoryError as exc:
            unload()
            raise RuntimeError(
                "The Q8_0 transformer did not fit in VRAM. Close another GPU app, "
                "or run the official Space on a larger card."
            ) from exc
        pipe.set_progress_bar_config(disable=True)
        if device == "cuda":
            # The VAE decodes 1024-pixel tiles; tiling and slicing keep
            # smaller cards inside their budget without touching the transformer.
            try:
                pipe.vae.enable_tiling()
                pipe.vae.enable_slicing()
            except Exception:
                log.debug("Could not enable VAE tiling", exc_info=True)
        _PIPELINE = pipe
        _LOADED = key
        _DEVICE = device
        log.info(
            "Loaded Kandinsky ImageSR 2.0 on %s in %.1fs (%.1f GB VRAM detected)",
            device,
            time.time() - started,
            _vram_gb(),
        )
        _notify(progress, f"Model ready on {'GPU' if device == 'cuda' else 'CPU'}.", 0.68)


def _to_srgb(image: Image.Image) -> Image.Image:
    from kandinsky_image_sr.image_processor import to_srgb

    return to_srgb(image)


def _open_image(path: str) -> Image.Image:
    with Image.open(path) as raw:
        raw.load()
        return _to_srgb(raw)


def _fit_input(image: Image.Image, scale: int, max_side: int) -> tuple[Image.Image, str]:
    limit = max(MIN_OUTPUT_SIDE, int(max_side)) // scale
    longest = max(image.size)
    if longest <= limit:
        return image, ""
    ratio = limit / longest
    size = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
    resized = image.resize(size, Image.Resampling.LANCZOS)
    return resized, f"Input resized from {image.width} × {image.height} to keep the output under {max_side} px."


def _polish(image: Image.Image, amount: int) -> Image.Image:
    if amount <= 0:
        return image
    percent = max(1, min(250, round(amount * 1.6)))
    return image.filter(ImageFilter.UnsharpMask(radius=1.15, percent=percent, threshold=3))


def _json_safe(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return str(value)


def _write_detail(path: Path, payload: dict) -> None:
    try:
        path.write_text(json.dumps(_json_safe(payload), indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        log.warning("Could not write %s", path, exc_info=True)


def _png_metadata(payload: dict):
    from PIL.PngImagePlugin import PngInfo

    meta = PngInfo()
    meta.add_text("Software", "MultiTagger / Kandinsky ImageSR 2.0")
    try:
        meta.add_itxt("parameters", json.dumps(_json_safe(payload), ensure_ascii=False))
    except Exception:
        meta.add_text("parameters", json.dumps(_json_safe(payload), ensure_ascii=True))
    return meta


def _save(image: Image.Image, path: Path, fmt: str, quality: int, payload: dict) -> None:
    if fmt == "png":
        image.save(path, format="PNG", pnginfo=_png_metadata(payload), compress_level=6)
    elif fmt == "webp":
        image.save(path, format="WEBP", quality=quality, method=4)
    else:
        image.save(path, format="JPEG", quality=quality, optimize=True, progressive=True)


def _stem(path: str, fallback: str = "image") -> str:
    name = Path(path).stem if path else fallback
    cleaned = re.sub(r"[^\w.\- ]+", "_", name, flags=re.UNICODE).strip(" .")
    return cleaned[:90] or fallback


def _seconds(value: float) -> str:
    if value >= 60:
        return f"{value / 60:.1f} min"
    return f"{value:.1f}s"


def last_path(item_id: str) -> str:
    entry = _ENTRIES.get(str(item_id or ""))
    return str(entry.get("path") or "") if entry else ""


def preview(item_id: str) -> dict:
    """Large result preview plus the small queue thumbnail, on demand."""
    path = last_path(item_id)
    if not path or not os.path.isfile(path):
        return {"ok": False, "error": "That result is gone."}
    try:
        with Image.open(path) as image:
            width, height = image.size
        return {
            "ok": True,
            "url": preview_url(path, 1800),
            "thumb": thumbnail(path, 360),
            "width": width,
            "height": height,
        }
    except Exception as exc:
        log.warning("Could not preview %s", path, exc_info=True)
        return {"ok": False, "error": str(exc)}


def forget(item_id: str) -> None:
    _ENTRIES.pop(str(item_id or ""), None)


def clear() -> None:
    _ENTRIES.clear()


def _clamp(value, fallback, low, high):
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return fallback
    return max(low, min(high, number))


def _clamp_float(value, fallback, low, high):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return fallback
    return max(low, min(high, number))


def _settings(settings: dict) -> dict:
    scale = _clamp(settings.get("scale"), 2, 1, 4)
    if scale not in SCALES:
        scale = 2
    creativity = _clamp(settings.get("creativity"), 4, 0, 8)
    overlap = _clamp_float(settings.get("overlap"), DEFAULT_OVERLAP, 0.0, 0.75)
    # The baked modulation tables in the official Q8_0 bundle require one tile
    # per transformer call; batching tiles is not supported by this checkpoint.
    tile_batch = 1
    polish = _clamp(settings.get("polish"), DEFAULT_POLISH, 0, 100)
    quality = _clamp(settings.get("quality"), DEFAULT_QUALITY, 50, 100)
    max_side = _clamp(settings.get("max_side"), DEFAULT_MAX_SIDE, 1024, MAX_OUTPUT_SIDE)
    fmt = str(settings.get("format") or DEFAULT_FORMAT).lower()
    if fmt not in FORMATS:
        fmt = DEFAULT_FORMAT
    return {
        "scale": scale,
        "creativity": creativity,
        "timestep": CREATIVITY_TIMESTEPS[scale][creativity],
        "overlap": overlap,
        "tile_batch": tile_batch,
        "polish": polish,
        "quality": quality,
        "max_side": max_side,
        "format": fmt,
        "creativity_label": CREATIVITY_LABELS[creativity],
    }


def _estimate_tiles(width: int, height: int, scale: int, overlap: float) -> int:
    tile = 1024 // scale
    stride = max(1, int(tile * (1.0 - overlap)))
    cols = 1 + math.ceil(max(0, width - tile) / stride)
    rows = 1 + math.ceil(max(0, height - tile) / stride)
    return max(1, cols * rows)


def run(items, settings, progress) -> dict:
    config = _settings(settings if isinstance(settings, dict) else {})
    folder = outputs_dir() / ("upscale-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    folder.mkdir(parents=True, exist_ok=True)
    results: dict = {}
    warnings: list[str] = []
    packaged: list[tuple[str, str]] = []
    counters: dict[str, int] = {}
    manifest: list[dict] = []
    total = max(1, len(items))

    _notify(progress, "Preparing Kandinsky ImageSR 2.0…", 0.01)
    with _LOCK:
        load(progress)
        pipe = _PIPELINE
        device = _DEVICE
    if pipe is None:
        raise RuntimeError("The ImageSR model did not load.")
    device_label = "GPU" if device == "cuda" else "CPU"

    # Interrupt between tiles. A single 1024-pixel transformer kernel cannot be
    # killed safely mid-launch, but the tile after it can be skipped and the
    # half-finished item is discarded instead of being saved as "finished".
    original_tiles = pipe.__dict__.get("_multitagger_tile_predictions")
    if original_tiles is None:
        original_tiles = pipe._tile_predictions
        pipe.__dict__["_multitagger_tile_predictions"] = original_tiles

    def gated_tiles(chunks, prepare, timestep, device_arg, timestep_index, secondary_pipeline):
        for chunk, prediction in original_tiles(
            chunks, prepare, timestep, device_arg, timestep_index, secondary_pipeline
        ):
            if cancelled():
                raise Stopped()
            yield chunk, prediction

    pipe._tile_predictions = gated_tiles

    for index, item in enumerate(items):
        if cancelled():
            warnings.append("Stopped.")
            break
        path = item.get("path") or ""
        item_id = str(item.get("id") or "")
        name = _stem(path, item_id or "image")
        if not path or not os.path.isfile(path):
            warnings.append(f"{name}: the file is missing")
            continue
        started = time.time()
        source_width = source_height = 0
        try:
            counters[name] = counters.get(name, 0) + 1
            if counters[name] > 1:
                name = f"{name}_{counters[name]:02d}"
            _notify(
                progress,
                f"Upscaling {index + 1}/{total} · ×{config['scale']} · Creativity {config['creativity']}…",
                0.7 + 0.28 * index / total,
            )
            image = _open_image(path)
            source_width, source_height = image.size
            image, resize_note = _fit_input(image, config["scale"], config["max_side"])
            if resize_note:
                warnings.append(f"{name}: {resize_note}")
            tiles = _estimate_tiles(image.width, image.height, config["scale"], config["overlap"])
            result = pipe(
                image,
                upscale_factor=config["scale"],
                creativity=config["creativity"],
                overlap=config["overlap"],
                tile_batch_size=config["tile_batch"],
            ).images[0]
            if cancelled():
                raise Stopped()
            inference = time.time() - started
            if config["polish"]:
                result = _polish(result, config["polish"])
            suffix = {"png": ".png", "jpeg": ".jpg", "webp": ".webp"}[config["format"]]
            output_path = folder / f"{name}{suffix}"
            seconds_total = time.time() - started
            detail = {
                "model": "kandinsky-imagesr-2.0-q8",
                "model_label": "Kandinsky ImageSR 2.0 · Q8_0",
                "repo": REPO,
                "weights": WEIGHTS,
                "device": device_label,
                "scale": config["scale"],
                "creativity": config["creativity"],
                "creativity_label": config["creativity_label"],
                "one_step_t": config["timestep"],
                "overlap": config["overlap"],
                "tile_batch": config["tile_batch"],
                "tiles": tiles,
                "polish": config["polish"],
                "format": config["format"],
                "quality": config["quality"],
                "source": path,
                "source_width": source_width,
                "source_height": source_height,
                "output_width": result.width,
                "output_height": result.height,
                "inference_seconds": round(inference, 2),
                "seconds": round(seconds_total, 2),
                "resized": bool(resize_note),
                "created": datetime.now().isoformat(timespec="seconds"),
            }
            _save(result, output_path, config["format"], config["quality"], detail)
            detail["bytes"] = output_path.stat().st_size
            detail_path = folder / f"detailed_json-{name}.json"
            _write_detail(detail_path, detail)
            packaged.extend(
                [
                    (str(output_path), output_path.name),
                    (str(detail_path), detail_path.name),
                ]
            )
            entry = {"path": str(output_path), "detail": detail}
            _ENTRIES[item_id] = entry
            payload = {
                **detail,
                "id": item_id,
                "name": name,
                "output_name": output_path.name,
                "path": str(output_path),
                "thumb": thumbnail(str(output_path), 360),
                "folder": str(folder),
                "seconds_text": _seconds(seconds_total),
            }
            results[item_id] = payload
            manifest.append({key: payload[key] for key in ("name", "output_name", "output_width", "output_height", "scale", "creativity", "one_step_t", "seconds")})
            _notify(
                progress,
                f"Upscaled {index + 1}/{total}.",
                0.7 + 0.28 * (index + 1) / total,
                {"id": item_id, "result": payload},
            )
        except Stopped:
            warnings.append("Stopped.")
            break
        except Exception as exc:
            log.warning("ImageSR failed for %s", path, exc_info=True)
            message = str(exc).splitlines()[0] or type(exc).__name__
            if "out of memory" in message.lower():
                message = "The GPU ran out of memory. Try ×2, a smaller max side, or close another GPU app."
            elif "timed out" in message.lower():
                message = "The Windows GPU watchdog stopped a kernel. Close other GPU apps and try again; if it repeats, raise TdrDelay."
            warnings.append(f"{name}: {message}")

    zip_path = ""
    output_dir = str(folder)
    if not results:
        try:
            folder.rmdir()
            output_dir = ""
        except OSError:
            pass
    if results:
        manifest_path = folder / "upscale-manifest.json"
        _write_detail(
            manifest_path,
            {
                "model": "Kandinsky ImageSR 2.0 · Q8_0",
                "settings": config,
                "device": device_label,
                "images": manifest,
            },
        )
        packaged.append((str(manifest_path), manifest_path.name))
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
        "output_dir": output_dir,
        "settings": config,
        "device": device_label,
    }
