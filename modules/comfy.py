"""Read the generation recipe stored inside an image.

ComfyUI stores two graphs in a PNG: ``workflow`` (the canvas graph a user can
re-open) and ``prompt`` (the API graph that actually ran).  A1111-style savers
write a ``parameters`` block, and NovelAI, InvokeAI, Fooocus and SD.Next write
JSON under keys of their own.  Everything here is read-only: no model, no
network, no ComfyUI process.

The module normalises all of that into the same shape:

* ``inspect(path)``  -> element groups for the Metadata tab, one field per value
* ``detail(path)``   -> structured rows for the ComfyUI tab (no giant JSON blobs)
* ``json_text(path)`` -> the raw workflow, API prompt, or metadata on demand
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter, OrderedDict

from PIL import Image

EMPTY = ("Not Available",) * 15
NOT_RECORDED = "Not recorded"

MODEL_SUFFIXES = (".safetensors", ".ckpt", ".gguf", ".pth", ".pt", ".bin", ".sft", ".onnx")

SAMPLER_CLASSES = {
    "KSampler",
    "KSamplerAdvanced",
    "KSampler (Efficient)",
    "KSampler Adv. (Efficient)",
    "KSampler SDXL (Eff.)",
    "KSamplerVariationsStochastic+",
    "KSamplerVariationsWithNoise+",
    "KSampler //Inspire",
    "KSamplerAdvanced //Inspire",
    "SamplerCustom",
    "SamplerCustomAdvanced",
}
SAMPLER_HINT = re.compile(r"(^|[\s(/])K?Sampler(?!\s*Select)|SamplerCustom", re.I)
OUTPUT_CLASS = re.compile(r"(SaveImage|Save Animated|SaveVideo|Image Saver|PreviewImage|SaveAudio)", re.I)

SAMPLER_ALIASES = {
    "euler": "Euler",
    "euler_ancestral": "Euler a",
    "euler_cfg_pp": "Euler CFG++",
    "euler_ancestral_cfg_pp": "Euler a CFG++",
    "heun": "Heun",
    "heunpp2": "Heun++",
    "dpm_2": "DPM2",
    "dpm_2_ancestral": "DPM2 a",
    "lms": "LMS",
    "dpm_fast": "DPM fast",
    "dpm_adaptive": "DPM adaptive",
    "dpmpp_2s_ancestral": "DPM++ 2S a",
    "dpmpp_2s_ancestral_cfg_pp": "DPM++ 2S a CFG++",
    "dpmpp_sde": "DPM++ SDE",
    "dpmpp_sde_gpu": "DPM++ SDE (GPU)",
    "dpmpp_2m": "DPM++ 2M",
    "dpmpp_2m_cfg_pp": "DPM++ 2M CFG++",
    "dpmpp_2m_sde": "DPM++ 2M SDE",
    "dpmpp_2m_sde_gpu": "DPM++ 2M SDE (GPU)",
    "dpmpp_2m_sde_heun": "DPM++ 2M SDE Heun",
    "dpmpp_3m_sde": "DPM++ 3M SDE",
    "dpmpp_3m_sde_gpu": "DPM++ 3M SDE (GPU)",
    "ddim": "DDIM",
    "uni_pc": "UniPC",
    "uni_pc_bh2": "UniPC bh2",
    "lcm": "LCM",
    "ipndm": "IPNDM",
    "ipndm_v": "IPNDM V",
    "deis": "DEIS",
    "res_multistep": "Res Multistep",
    "res_multistep_cfg_pp": "Res Multistep CFG++",
    "res_multistep_ancestral": "Res Multistep a",
    "gradient_estimation": "Gradient Estimation",
    "er_sde": "ER SDE",
    "seeds_2": "SEEDS 2",
    "seeds_3": "SEEDS 3",
    "sa_solver": "SA Solver",
    "ddpm": "DDPM",
}

SCHEDULER_ALIASES = {
    "normal": "Normal",
    "karras": "Karras",
    "exponential": "Exponential",
    "sgm_uniform": "SGM Uniform",
    "simple": "Simple",
    "ddim_uniform": "DDIM Uniform",
    "beta": "Beta",
    "linear_quadratic": "Linear Quadratic",
    "kl_optimal": "KL Optimal",
    "align_your_steps": "Align Your Steps",
    "gits": "GITS",
    "bong_tangent": "Bong Tangent",
}

INPUT_ALIASES = {
    "seed": ("seed", "noise_seed", "seed_value", "noise_seed_value", "rand_seed", "seed_num"),
    "steps": ("steps", "steps_value", "num_steps", "steps_count"),
    "cfg": ("cfg", "cfg_scale", "scale", "guidance"),
    "sampler": ("sampler_name", "sampler", "sampler_sel", "sampler_type"),
    "scheduler": ("scheduler", "scheduler_name", "noise_schedule", "schedule"),
    "denoise": ("denoise", "denoising_strength"),
}

SETTING_KEYS = (
    "Steps|Sampler|Schedule type|Scheduler|CFG scale|CFG|Seed|Size|Model hash|Model|"
    "VAE hash|VAE|Denoising strength|Clip skip|Version|Hashes|Lora hashes|TI hashes|"
    "Variation seed|Variation seed strength|Face restoration|Hires upscale|Hires upscaler|"
    "Hires steps|Hires sampler|Hires checkpoint|Hires denoising strength|Token merging ratio|"
    "ENSD|Eta|RNG|Created Date|Generator|Prompt guidance|Shift|Distilled CFG Scale|"
    "T5 max length|Embedding|Lora|Comfy|Fooocus|NSFW|Style|Sampler method|Width|Height"
)
SETTING_RE = re.compile(r"^\s*(?:%s)\s*:" % SETTING_KEYS, re.I)
SETTING_PAIR_RE = re.compile(r"([A-Za-z][\w .\-+/]*?)\s*:\s*")

_CACHE: OrderedDict = OrderedDict()
_CACHE_SIZE = 24


# --------------------------------------------------------------------------- io

def _text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray)):
        return _comment_text(bytes(value))
    return ""


def _comment_text(raw: bytes) -> str:
    """Decode an EXIF UserComment: an 8-byte charset header, then the payload."""
    header, body = raw[:8], raw[8:]
    upper = header.upper()
    if upper.startswith(b"UNICODE"):
        return body.decode("utf-16-le", "ignore").strip("\x00").strip()
    if upper.startswith(b"ASCII") or upper.startswith(b"JIS"):
        return body.decode("utf-8", "ignore").strip("\x00").strip()
    return raw.decode("utf-8", "ignore").strip("\x00").strip()


def _merge_json_text(target: dict, text: str) -> None:
    data = _parse_json(text)
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, str) and key not in target:
                target[key] = value
        return
    if text and "parameters" not in target:
        target["parameters"] = text


def _exif_fields(raw) -> dict:
    found = {}
    if not raw:
        return found
    try:
        exif = Image.Exif()
        exif.load(bytes(raw))
    except Exception:
        return found
    for tag, value in exif.items():
        if tag in (0x9286, 37510):  # UserComment
            text = _comment_text(value) if isinstance(value, (bytes, bytearray)) else str(value or "")
            if text.strip():
                _merge_json_text(found, text)
        elif tag == 0x010E and isinstance(value, str) and value.strip():  # ImageDescription
            _merge_json_text(found, value)
    return found


def read_metadata(path: str) -> dict:
    """Everything textual an image carries. Bytes are decoded, never kept."""
    out: dict = {}
    try:
        with Image.open(path) as image:
            chunks = {**dict(image.info), **(getattr(image, "text", None) or {})}
            exif = image.info.get("exif")
            try:
                exif = exif or image.getexif().tobytes()
            except Exception:
                pass
    except Exception as exc:
        return {"_error": f"Could not read the file: {exc}"}
    for key, value in chunks.items():
        if key.lower() == "exif":
            continue
        if isinstance(value, (bytes, bytearray)):
            if key.lower() in {"comment", "description", "parameters", "prompt", "workflow"}:
                out[key] = _comment_text(bytes(value))
            continue
        if isinstance(value, str):
            out[key] = value
    for key, value in _exif_fields(exif).items():
        out.setdefault(key, value)
    return out


def _lookup(meta: dict, *names: str) -> str:
    lowered = {key.lower(): key for key in meta}
    for name in names:
        key = lowered.get(name.lower())
        if key is None:
            continue
        value = _text(meta[key])
        if value.strip():
            return value
    return ""


def _parse_json(value):
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or text[0] not in "{[":
        return None
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------- a1111 text

def _split_pairs(text: str) -> dict:
    """Split ``Steps: 20, Sampler: Euler`` while respecting quotes and braces."""
    pairs: dict = {}
    chunk = []
    depth = 0
    quote = ""
    for char in text:
        if quote:
            chunk.append(char)
            if char == quote:
                quote = ""
            continue
        if char in "\"'":
            quote = char
            chunk.append(char)
            continue
        if char in "{[(":
            depth += 1
        elif char in "}])":
            depth = max(0, depth - 1)
        if char == "," and depth == 0:
            pairs.update(_pair_from("".join(chunk)))
            chunk = []
            continue
        chunk.append(char)
    pairs.update(_pair_from("".join(chunk)))
    return pairs


def _pair_from(text: str) -> dict:
    text = text.strip()
    if not text:
        return {}
    match = re.match(r"^([^:]{1,40}?)\s*:\s*(.*)$", text, re.S)
    if not match:
        return {}
    key, value = match.group(1).strip(), match.group(2).strip()
    if not key:
        return {}
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return {key: value}


def parse_parameters(text: str) -> dict:
    """A1111 / Forge / Image Saver parameter block into prompts and settings."""
    result: dict = {"positive": "", "negative": "", "settings": {}}
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not raw:
        return result
    lines = raw.split("\n")
    start = None
    for index, line in enumerate(lines):
        if SETTING_RE.match(line) and ("," in line or re.search(r"\bSteps\s*:", line, re.I)):
            start = index
    if start is None:
        result["positive"] = raw
        return result
    head = lines[:start]
    tail = "\n".join(lines[start:])
    settings = _split_pairs(tail)
    if "Embedding" in settings and "prompt" in settings:
        result["positive"] = settings.pop("prompt", "")
    result["settings"] = settings

    negative_at = None
    for index, line in enumerate(head):
        match = re.match(r"^\s*Negative prompt\s*:\s*(.*)$", line, re.I)
        if match:
            negative_at = index
            head[index] = match.group(1)
    if negative_at is None:
        joined = "\n".join(head)
        match = re.split(r"\n\s*Negative prompt\s*:\s*", joined, maxsplit=1, flags=re.I)
        if len(match) == 2:
            result["positive"] = match[0].strip()
            result["negative"] = match[1].strip()
            return result
        result["positive"] = joined.strip()
        return result
    result["positive"] = "\n".join(head[:negative_at]).strip()
    result["negative"] = "\n".join(head[negative_at:]).strip()
    return result


def _setting(settings: dict, *names: str) -> str:
    lowered = {key.lower(): value for key, value in settings.items()}
    for name in names:
        value = lowered.get(name.lower())
        if value not in (None, ""):
            return str(value)
    return ""


def split_sampler(text: str) -> tuple[str, str]:
    """Split ``Euler a Karras`` into a sampler and the scheduler people glued on."""
    clean = (text or "").strip()
    low = clean.lower()
    for key, label in SCHEDULER_ALIASES.items():
        for candidate in (key.replace("_", " "), label.lower()):
            if len(low) > len(candidate) + 1 and low.endswith(" " + candidate):
                return clean[: -(len(candidate) + 1)].strip(), label
    return clean, ""


def saved_sampling(parsed: dict) -> dict:
    settings = parsed.get("settings") or {}
    size = _setting(settings, "Size")
    width = height = ""
    if "x" in size:
        parts = size.lower().split("x", 1)
        width, height = parts[0].strip(), parts[1].strip()
    sampler, glued = split_sampler(_setting(settings, "Sampler", "Sampler method"))
    return {
        "seed": _setting(settings, "Seed"),
        "steps": _setting(settings, "Steps"),
        "cfg": _setting(settings, "CFG scale", "CFG"),
        "sampler": sampler,
        "scheduler": _setting(settings, "Schedule type", "Scheduler") or glued,
        "denoise": _setting(settings, "Denoising strength", "Hires denoising strength"),
        "clip_skip": _setting(settings, "Clip skip"),
        "model": _setting(settings, "Model"),
        "model_hash": _setting(settings, "Model hash"),
        "vae": _setting(settings, "VAE"),
        "vae_hash": _setting(settings, "VAE hash"),
        "width": width,
        "height": height,
        "version": _setting(settings, "Version"),
        "hires_upscaler": _setting(settings, "Hires upscaler"),
        "hires_upscale": _setting(settings, "Hires upscale"),
        "hires_steps": _setting(settings, "Hires steps"),
        "lora_hashes": _setting(settings, "Lora hashes"),
        "hashes": _setting(settings, "Hashes"),
        "generator": _setting(settings, "Generator"),
        "extra": settings,
    }


# ----------------------------------------------------------------- graph tools

def _graph(raw) -> dict:
    """API prompt dict with node ids folded into each node."""
    data = _parse_json(raw)
    if not isinstance(data, dict):
        return {}
    if isinstance(data.get("nodes"), list):
        return {}
    graph = {}
    for key, node in data.items():
        if not isinstance(node, dict):
            continue
        if "class_type" not in node and "inputs" not in node:
            continue
        graph[str(key)] = {**node, "id": str(key)}
    return graph


def _ui(raw) -> dict:
    data = _parse_json(raw)
    if isinstance(data, dict) and isinstance(data.get("nodes"), list):
        return data
    return {}


def _linked(graph: dict, value):
    """Return the node an input reference points at, or None for a literal."""
    if isinstance(value, (list, tuple)) and len(value) == 2 and isinstance(value[1], int):
        node = graph.get(str(value[0]))
        if isinstance(node, dict):
            return node
    return None


def _pick(graph: dict, node, keys, depth: int = 0):
    if depth > 8 or not isinstance(node, dict):
        return None
    inputs = node.get("inputs") or {}
    for key in keys:
        if key not in inputs:
            continue
        value = inputs[key]
        linked = _linked(graph, value)
        if linked is None:
            if isinstance(value, (str, int, float)):
                return value
            continue
        found = _pick(graph, linked, keys, depth + 1)
        if found is not None:
            return found
    for key in keys:
        linked = _linked(graph, inputs.get(key))
        if linked is None:
            continue
        scalars = [
            item for item in (linked.get("inputs") or {}).values()
            if _linked(graph, item) is None and not isinstance(item, (dict, list))
        ]
        if len(scalars) == 1:
            return scalars[0]
    return None


def _consumers(graph: dict) -> Counter:
    counts: Counter = Counter()
    for node in graph.values():
        for value in (node.get("inputs") or {}).values():
            linked = _linked(graph, value)
            if linked is not None:
                counts[str(linked.get("id"))] += 1
    return counts


def _chain(graph: dict, start: str) -> list[str]:
    """Walk the image/latent chain back from an output node."""
    chain: list[str] = []
    seen: set[str] = set()
    current = str(start)
    while current in graph and current not in seen and len(chain) < 80:
        seen.add(current)
        node = graph[current]
        chain.append(current)
        following = None
        inputs = node.get("inputs") or {}
        for key in ("images", "image", "samples", "latent", "latent_image", "pixels", "lama"):
            linked = _linked(graph, inputs.get(key))
            if linked is not None:
                following = str(linked.get("id"))
                break
        if following is None:
            break
        current = following
    return chain


def _is_sampler(node) -> bool:
    if not isinstance(node, dict):
        return False
    cls = str(node.get("class_type", ""))
    if cls in SAMPLER_CLASSES:
        return True
    if "SamplerSelect" in cls or "Scheduler" in cls:
        return False
    return bool(SAMPLER_HINT.search(cls))


def _output_ids(graph: dict) -> list[str]:
    saves, previews = [], []
    for key, node in graph.items():
        cls = str(node.get("class_type", ""))
        if not OUTPUT_CLASS.search(cls):
            continue
        inputs = node.get("inputs") or {}
        if "images" in inputs or "image" in inputs:
            (saves if "save" in cls.lower() or "saver" in cls.lower() else previews).append(key)
    return saves + previews


def _primary(graph: dict) -> tuple[str, list[str]]:
    """The sampler that fed the saved image, plus every sampler on the chain."""
    for output in _output_ids(graph):
        path = _chain(graph, output)
        samplers = [key for key in path if _is_sampler(graph.get(key))]
        if samplers:
            return samplers[0], samplers
    samplers = [key for key, node in graph.items() if _is_sampler(node)]
    return (samplers[0] if samplers else ""), samplers


def _upstream_ids(graph: dict, start: str, limit: int = 400) -> list[str]:
    """Every node that feeds this one, nearest first."""
    order: list[str] = []
    seen: set[str] = set()
    queue = [str(start)]
    while queue and len(order) < limit:
        node_id = queue.pop(0)
        if node_id in seen or node_id not in graph:
            continue
        seen.add(node_id)
        order.append(node_id)
        for value in (graph[node_id].get("inputs") or {}).values():
            linked = _linked(graph, value)
            if linked is not None and str(linked.get("id")) not in seen:
                queue.append(str(linked.get("id")))
    return order


HELPER_INPUTS = {
    "RandomNoise": {"seed": ("noise_seed", "seed")},
    "KSamplerSelect": {"sampler": ("sampler_name",)},
    "BasicScheduler": {"steps": ("steps",), "denoise": ("denoise",), "scheduler": ("scheduler",)},
    "KarrasScheduler": {"steps": ("steps",), "scheduler": ("scheduler",)},
    "ExponentialScheduler": {"steps": ("steps",), "scheduler": ("scheduler",)},
    "PolyexponentialScheduler": {"steps": ("steps",), "scheduler": ("scheduler",)},
    "SDTurboScheduler": {"steps": ("steps",)},
    "AlignYourStepsScheduler": {"steps": ("steps",), "scheduler": ("scheduler",)},
    "CFGGuider": {"cfg": ("cfg",)},
    "FluxGuidance": {"cfg": ("guidance",)},
}


def _helper_sampling(graph: dict, start: str) -> dict:
    """Values that live beside a SamplerCustom instead of inside it."""
    found: dict = {}
    for node_id in _upstream_ids(graph, start):
        node = graph.get(node_id) or {}
        spec = HELPER_INPUTS.get(str(node.get("class_type") or ""))
        if not spec:
            continue
        for key, aliases in spec.items():
            if key in found:
                continue
            value = _pick(graph, node, aliases)
            if value is not None and value != "":
                found[key] = value
    return found


def _traced_sampling(graph: dict, node) -> dict:
    if not isinstance(node, dict):
        return {}
    values = {}
    for key, aliases in INPUT_ALIASES.items():
        found = _pick(graph, node, aliases)
        if found is not None:
            values[key] = found
    for key in ("start_at_step", "end_at_step", "add_noise", "return_with_leftover_noise"):
        if key in (node.get("inputs") or {}):
            value = node["inputs"][key]
            if _linked(graph, value) is None:
                values[key] = value
    return values


def _text_of(graph: dict, node, depth: int = 0) -> str:
    if depth > 12 or not isinstance(node, dict):
        return ""
    inputs = node.get("inputs") or {}
    if "inputcount" in inputs or "string_1" in inputs:
        count = inputs.get("inputcount") or 0
        try:
            count = int(count)
        except (TypeError, ValueError):
            count = 0
        parts = []
        for index in range(1, max(count, 12) + 1):
            key = f"string_{index}"
            if key not in inputs:
                continue
            value = inputs[key]
            linked = _linked(graph, value)
            if linked is None:
                text = str(value or "")
            else:
                text = _text_of(graph, linked, depth + 1)
            if text:
                parts.append(text)
        delimiter = str(inputs.get("delimiter") or ", ")
        return delimiter.join(parts)
    for key in ("text", "string", "text_g", "text_l", "prompt", "value", "populated_text"):
        if key not in inputs:
            continue
        value = inputs[key]
        linked = _linked(graph, value)
        if linked is not None:
            text = _text_of(graph, linked, depth + 1)
        elif isinstance(value, str):
            text = value
        else:
            text = ""
        if text.strip():
            return text
    return ""


def _placeholder(text: str) -> bool:
    clean = (text or "").strip()
    return bool(clean) and bool(re.fullmatch(r"[A-Z][A-Z0-9_]{3,}", clean))


def _sampler_prompt(graph: dict, primary, side: str = "positive", avoid: str = "") -> str:
    """Find the prompt that fed a sampler, including SamplerCustom guider chains."""
    if not isinstance(primary, dict):
        return ""
    inputs = primary.get("inputs") or {}
    keys = ("positive", "+ve") if side == "positive" else ("negative", "-ve")
    for key in keys:
        text = _prompt_from(graph, inputs.get(key))
        if text and text != avoid:
            return text
    node_id = str(primary.get("id") or "")
    if not node_id:
        return ""
    for candidate in _upstream_ids(graph, node_id):
        node = graph.get(candidate) or {}
        inner = node.get("inputs") or {}
        wanted = keys if side == "negative" else ("conditioning", "positive", "conditioning_1")
        for key in wanted:
            if key not in inner:
                continue
            text = _prompt_from(graph, inner[key])
            if text and text != avoid:
                return text
    return ""


def _prompt_from(graph: dict, value, depth: int = 0, seen=None) -> str:
    linked = _linked(graph, value)
    if linked is None or depth > 12:
        return ""
    seen = seen or set()
    node_id = str(linked.get("id"))
    if node_id in seen:
        return ""
    seen.add(node_id)
    cls = str(linked.get("class_type", ""))
    inputs = linked.get("inputs") or {}
    textish = ("Text" in cls or "String" in cls or "Prompt" in cls) and "Sampler" not in cls
    if textish:
        text = _text_of(graph, linked)
        if text.strip() and not _placeholder(text):
            return text
    for key in ("positive", "+ve", "conditioning", "conditioning_1", "conditioning_to", "text", "anything"):
        if key in inputs:
            text = _prompt_from(graph, inputs[key], depth + 1, seen)
            if text:
                return text
    skip = {
        "model", "clip", "vae", "samples", "latent", "latent_image", "seed", "noise_seed",
        "steps", "cfg", "width", "height", "batch_size", "denoise", "scheduler", "sampler_name",
        "filename", "filename_prefix", "images", "image", "optional_vae",
    }
    for key, item in inputs.items():
        if key.lower() in skip:
            continue
        text = _prompt_from(graph, item, depth + 1, seen)
        if text:
            return text
    return ""


# ---------------------------------------------------------------------- models

def _value_text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    return ""


def _looks_like_model(value: str) -> bool:
    lowered = value.lower()
    return any(lowered.endswith(suffix) or (suffix + " ") in lowered for suffix in MODEL_SUFFIXES)


def _role_of(cls: str, key: str, name: str) -> str:
    low = f"{cls} {key}".lower()
    if "lora" in low:
        return "LoRA"
    if "vae" in low:
        return "VAE"
    if "clip" in low or "text encoder" in low or "t5" in low:
        return "CLIP / text encoder"
    if "upscale" in low:
        return "Upscale model"
    if "control" in low:
        return "ControlNet"
    if "hypernetwork" in low:
        return "Hypernetwork"
    if "embeddings" in low or "embedding" in low:
        return "Embedding"
    if "unet" in low or "diffusion" in low:
        return "UNET"
    if "checkpoint" in low or "ckpt" in low:
        return "Checkpoint"
    return "Base model"


def _model_rows(graph: dict) -> tuple[list[dict], list[dict]]:
    counts = _consumers(graph)
    models: list[dict] = []
    loras: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for node_id, node in graph.items():
        cls = str(node.get("class_type", ""))
        inputs = node.get("inputs") or {}
        used = counts.get(node_id, 0) > 0
        for key, value in inputs.items():
            if isinstance(value, dict) and "lora" in value:
                name = str(value.get("lora") or "")
                if not name:
                    continue
                loras.append({
                    "name": name,
                    "strength": _number(value.get("strength")),
                    "clip": _number(value.get("strengthTwo")),
                    "enabled": bool(value.get("on", True)),
                    "node": node_id,
                    "used": used,
                })
                continue
            name = _value_text(value)
            if not name or not _looks_like_model(name):
                continue
            role = _role_of(cls, key, name)
            if role == "LoRA":
                strength = _pick(graph, node, ("strength_model", "strength")) if "LoraLoader" in cls else None
                clip = _pick(graph, node, ("strength_clip",)) if "LoraLoader" in cls else None
                loras.append({
                    "name": name,
                    "strength": _number(strength),
                    "clip": _number(clip),
                    "enabled": used,
                    "node": node_id,
                    "used": used,
                })
                continue
            marker = (role, name)
            if marker in seen:
                continue
            seen.add(marker)
            models.append({"role": role, "name": name, "node": node_id, "used": used})
    order = {"Checkpoint": 0, "UNET": 1, "Base model": 2, "CLIP / text encoder": 3, "VAE": 4, "Upscale model": 5}
    models.sort(key=lambda row: (not row["used"], order.get(row["role"], 9), row["name"].lower()))
    loras.sort(key=lambda row: (not row["enabled"], row["name"].lower()))
    return models, loras


def _fill(target: dict, key: str, value) -> None:
    if target.get(key) in (None, "") and value not in (None, ""):
        target[key] = value


def _novelai_sampler(value) -> str:
    text = str(value or "").strip()
    for prefix in ("k_", "n_"):
        if text.startswith(prefix):
            return text[len(prefix):]
    return text


def _number(value) -> str:
    if value is None or value == "":
        return ""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:.4f}".rstrip("0").rstrip(".")


def _friendly(table: dict, value: str) -> str:
    if not value:
        return ""
    key = str(value).strip().lower().replace(" ", "_")
    return table.get(key, str(value))


def _pretty_filter(table: dict, value: str) -> str:
    """``euler`` becomes ``Euler``; ``euler_ancestral`` keeps both names."""
    if not value:
        return ""
    pretty = _friendly(table, value)
    if pretty.lower() == str(value).strip().lower():
        return pretty
    return f"{value} ({pretty})"


def _sampler_key(value: str) -> str:
    text = str(value or "").strip().lower().replace(" ", "_")
    for key, label in SAMPLER_ALIASES.items():
        if text == key or text == label.lower().replace(" ", "_"):
            return key
    return text


# ------------------------------------------------------------------- ui graph

def _ui_groups(nodes: list, groups: list) -> dict:
    membership = {}
    for node in nodes:
        pos = node.get("pos") or [0, 0]
        size = node.get("size") or [0, 0]
        try:
            cx = float(pos[0]) + float(size[0]) / 2
            cy = float(pos[1]) + float(size[1]) / 2
        except (TypeError, ValueError, IndexError):
            continue
        best = None
        for group in groups or []:
            bound = group.get("bounding") or []
            if len(bound) != 4:
                continue
            try:
                gx, gy, gw, gh = (float(item) for item in bound)
            except (TypeError, ValueError):
                continue
            if gx <= cx <= gx + gw and gy <= cy <= gy + gh:
                area = gw * gh
                if best is None or area < best[0]:
                    best = (area, group.get("title") or "Group")
        if best:
            membership[str(node.get("id"))] = best[1]
    return membership


def _ui_node_rows(ui: dict) -> list[dict]:
    nodes = ui.get("nodes") or []
    groups = ui.get("groups") or []
    membership = _ui_groups(nodes, groups)
    rows = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        values = node.get("widgets_values")
        summary = _widget_summary(node.get("type") or "", values)
        mode = int(node.get("mode") or 0)
        rows.append({
            "id": str(node.get("id")),
            "class": str(node.get("type") or "Node"),
            "title": str(node.get("title") or ""),
            "group": membership.get(str(node.get("id")), ""),
            "mode": mode,
            "state": {0: "", 2: "muted", 4: "bypassed"}.get(mode, "off"),
            "values": summary,
        })
    rows.sort(key=_id_key)
    return rows


def _id_key(row: dict):
    text = str(row.get("id") or "")
    try:
        return (0, int(text), "")
    except ValueError:
        return (1, 0, text)


def _widget_summary(cls: str, values) -> str:
    if values in (None, [], {}):
        return ""
    if isinstance(values, dict):
        values = list(values.values())
    if not isinstance(values, list):
        values = [values]
    parts = []
    for value in values:
        if isinstance(value, dict):
            inner = value.get("lora") or value.get("name")
            if inner:
                parts.append(str(inner))
            continue
        if isinstance(value, (list, tuple)):
            continue
        if isinstance(value, bool):
            continue
        text = _value_text(value)
        if not text:
            continue
        if len(text) > 90:
            text = text[:87].rstrip() + "…"
        parts.append(text)
    return " · ".join(parts[:6])


def _ui_sampling(ui: dict) -> dict:
    """Last-resort sampling values from the canvas widgets of standard nodes."""
    for node in ui.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        cls = str(node.get("type") or "")
        values = node.get("widgets_values") or []
        if not isinstance(values, list) or not values:
            continue
        if cls == "KSampler" and len(values) >= 7:
            return {"seed": values[0], "steps": values[2], "cfg": values[3], "sampler": values[4], "scheduler": values[5], "denoise": values[6]}
        if cls == "KSamplerAdvanced" and len(values) >= 10:
            return {"seed": values[1], "steps": values[3], "cfg": values[4], "sampler": values[5], "scheduler": values[6], "start_at_step": values[7], "end_at_step": values[8]}
        if cls in {"Input Parameters (Image Saver)", "Input Parameters"} and len(values) >= 7:
            return {"seed": values[0], "steps": values[2], "cfg": values[3], "sampler": values[4], "scheduler": values[5], "denoise": values[6]}
    return {}


# -------------------------------------------------------------------- analysis

def _cached_meta(path: str) -> dict:
    try:
        stat = os.stat(path)
        key = (os.path.abspath(path), stat.st_mtime_ns, stat.st_size)
    except OSError:
        key = (os.path.abspath(path), 0, 0)
    cached = _CACHE.get(key)
    if cached is not None:
        _CACHE.move_to_end(key)
        return cached
    value = read_metadata(path)
    _CACHE[key] = value
    while len(_CACHE) > _CACHE_SIZE:
        _CACHE.popitem(last=False)
    return value


def analyse(path: str) -> dict:
    """Parse once, answer every question from the result."""
    meta = _cached_meta(path) if path else {"_error": "No image was picked."}
    if "_error" in meta:
        return {"ok": False, "error": meta["_error"], "meta": {}, "keys": [], "format": "none"}

    parameters_text = _lookup(meta, "parameters")
    prompt_raw = _lookup(meta, "prompt")
    workflow_raw = _lookup(meta, "workflow")
    comment = _lookup(meta, "comment", "description")
    comment_json = _parse_json(comment) if comment else None

    graph = _graph(prompt_raw)
    ui = _ui(workflow_raw)

    parsed = parse_parameters(parameters_text)
    if not parameters_text and comment and not isinstance(comment_json, dict):
        parsed = parse_parameters(comment)
        parameters_text = comment if parsed.get("settings") else ""

    novelai = {}
    for candidate in (comment, _lookup(meta, "dream")):
        data = _parse_json(candidate) if candidate else None
        if isinstance(data, dict) and ("uc" in data or "noise_schedule" in data):
            novelai = data
            break

    invoke = {}
    for name in ("invokeai_metadata", "sd-metadata", "invokeai_graph"):
        data = _parse_json(_lookup(meta, name))
        if isinstance(data, dict):
            invoke = data
            break

    saved = saved_sampling(parsed)
    prompt_source = "saved parameters" if parsed.get("positive") else ""
    if novelai:
        _fill(saved, "seed", novelai.get("seed"))
        _fill(saved, "steps", novelai.get("steps"))
        _fill(saved, "cfg", novelai.get("scale"))
        _fill(saved, "sampler", _novelai_sampler(novelai.get("sampler")))
        _fill(saved, "scheduler", novelai.get("noise_schedule"))
        if not parsed.get("positive"):
            parsed["positive"] = str(novelai.get("prompt") or "")
            parsed["negative"] = str(novelai.get("uc") or "")
            prompt_source = "NovelAI comment" if parsed["positive"] else ""
    if invoke:
        _fill(saved, "seed", invoke.get("seed"))
        _fill(saved, "steps", invoke.get("steps"))
        _fill(saved, "cfg", invoke.get("cfg_scale") or invoke.get("cfg"))
        _fill(saved, "sampler", invoke.get("scheduler") or invoke.get("sampler"))
        _fill(saved, "width", invoke.get("width"))
        _fill(saved, "height", invoke.get("height"))
        _fill(saved, "model", invoke.get("model", {}).get("model_name") if isinstance(invoke.get("model"), dict) else "")
        if not parsed.get("positive"):
            parsed["positive"] = str(invoke.get("prompt") or invoke.get("positive_prompt") or "")
            parsed["negative"] = str(invoke.get("negative_prompt") or "")
            prompt_source = "InvokeAI metadata" if parsed["positive"] else ""

    primary_id, sampler_ids = _primary(graph)
    primary = graph.get(primary_id) if primary_id else None
    traced = _traced_sampling(graph, primary)
    if primary_id:
        helpers = _helper_sampling(graph, primary_id)
        if helpers:
            traced = {**helpers, **traced}
    if not traced and ui:
        traced = _ui_sampling(ui)

    graph_positive = graph_negative = ""
    if isinstance(primary, dict):
        graph_positive = _sampler_prompt(graph, primary, "positive")
        graph_negative = _sampler_prompt(graph, primary, "negative", avoid=graph_positive)
    if not graph_positive:
        graph_positive = _ui_prompt(ui, "POSITIVE")
    if not graph_negative:
        graph_negative = _ui_prompt(ui, "NEGATIVE")

    positive = parsed.get("positive") or graph_positive
    negative = parsed.get("negative") or graph_negative
    if not prompt_source:
        prompt_source = "graph" if graph_positive else "not found"

    models, loras = _model_rows(graph)
    if not models and ui:
        models = _ui_models(ui)

    clip_skip = saved.get("clip_skip") or _clip_skip(graph, primary_id)

    latent = _latent_size(graph, primary_id)
    width = saved.get("width") or latent.get("width") or ""
    height = saved.get("height") or latent.get("height") or ""
    batch = latent.get("batch") or ""

    ui_nodes = ui.get("nodes") or []
    ui_links = ui.get("links") or []
    groups = [str(group.get("title") or "Group") for group in (ui.get("groups") or []) if isinstance(group, dict)]

    counts = Counter(str(node.get("class_type") or "Unknown") for node in graph.values())
    muted = sum(1 for node in ui_nodes if isinstance(node, dict) and int(node.get("mode") or 0) in (2, 4))

    mismatches = _mismatches(saved, traced)
    notes = _notes(saved, traced, graph, ui, parameters_text, prompt_source, mismatches)
    fmt = _format_name(meta, graph, ui, parsed, novelai, invoke, saved)

    return {
        "ok": True,
        "path": path,
        "format": fmt["id"],
        "format_label": fmt["label"],
        "format_detail": fmt["detail"],
        "meta": meta,
        "keys": sorted(meta.keys()),
        "parameters": parameters_text,
        "prompt_raw": prompt_raw,
        "workflow_raw": workflow_raw,
        "graph": graph,
        "ui": ui,
        "counts": counts,
        "saved": saved,
        "traced": traced,
        "primary_id": primary_id,
        "sampler_ids": sampler_ids,
        "positive": positive,
        "negative": negative,
        "graph_positive": graph_positive,
        "graph_negative": graph_negative,
        "prompt_source": prompt_source,
        "models": models,
        "loras": loras,
        "width": width,
        "height": height,
        "batch": batch,
        "clip_skip": clip_skip,
        "ui_nodes": ui_nodes,
        "ui_links": ui_links,
        "groups": groups,
        "muted": muted,
        "mismatches": mismatches,
        "notes": notes,
    }


def _format_name(meta, graph, ui, parsed, novelai, invoke, saved) -> dict:
    keys = {key.lower() for key in meta}
    if graph or ui:
        parts = []
        if ui:
            parts.append("canvas graph")
        if graph:
            parts.append("API prompt")
        return {"id": "comfyui", "label": "ComfyUI", "detail": " + ".join(parts)}
    if novelai:
        return {"id": "novelai", "label": "NovelAI", "detail": "Comment JSON"}
    if invoke:
        return {"id": "invokeai", "label": "InvokeAI", "detail": "invoke metadata"}
    if saved.get("generator"):
        return {"id": "other", "label": saved["generator"], "detail": "parameters"}
    if "parameters" in keys or parsed.get("positive"):
        return {"id": "a1111", "label": "A1111 / Forge", "detail": "parameters"}
    return {"id": "none", "label": "No generation metadata", "detail": "plain image"}


def _ui_prompt(ui: dict, wanted: str) -> str:
    for node in ui.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        title = str(node.get("title") or "").upper()
        if wanted not in title:
            continue
        values = node.get("widgets_values") or []
        if isinstance(values, list):
            for value in values:
                if isinstance(value, str) and value.strip() and not _placeholder(value):
                    return value
    return ""


def _ui_models(ui: dict) -> list[dict]:
    rows = []
    for node in ui.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        cls = str(node.get("type") or "")
        values = node.get("widgets_values")
        if not isinstance(values, list) or not values:
            continue
        name = values[0] if isinstance(values[0], str) else ""
        if not name or not _looks_like_model(name):
            continue
        rows.append({"role": _role_of(cls, "", name), "name": name, "node": str(node.get("id")), "used": int(node.get("mode") or 0) == 0})
    return rows


def _clip_skip(graph: dict, primary_id: str) -> str:
    for node in graph.values():
        cls = str(node.get("class_type") or "")
        if "CLIPSetLastLayer" in cls:
            value = (node.get("inputs") or {}).get("stop_at_clip_layer")
            if isinstance(value, (int, float)):
                return str(abs(int(value)))
    if primary_id:
        value = _pick(graph, graph.get(primary_id), ("clip_skip",))
        if isinstance(value, (int, float)):
            return str(int(value))
    return ""


def _latent_size(graph: dict, primary_id: str) -> dict:
    node = graph.get(primary_id) if primary_id else None
    seen = set()
    for _ in range(24):
        if not isinstance(node, dict):
            break
        node_id = str(node.get("id"))
        if node_id in seen:
            break
        seen.add(node_id)
        inputs = node.get("inputs") or {}
        width = _pick(graph, node, ("width", "Width"))
        height = _pick(graph, node, ("height", "Height"))
        batch = _pick(graph, node, ("batch_size", "batch"))
        if isinstance(width, (int, float)) and isinstance(height, (int, float)):
            return {
                "width": str(int(width)),
                "height": str(int(height)),
                "batch": str(int(batch)) if isinstance(batch, (int, float)) else "",
            }
        following = _linked(graph, inputs.get("latent_image")) or _linked(graph, inputs.get("latent"))
        node = following
    return {}


def _mismatches(saved: dict, traced: dict) -> dict:
    out = {}
    for key in ("steps", "cfg", "sampler", "scheduler", "seed"):
        left, right = saved.get(key), traced.get(key)
        if left in (None, "") or right in (None, ""):
            continue
        if key in {"steps", "seed"}:
            try:
                same = int(float(left)) == int(float(right))
            except (TypeError, ValueError):
                same = str(left) == str(right)
        elif key == "cfg":
            try:
                same = abs(float(left) - float(right)) < 0.02
            except (TypeError, ValueError):
                same = str(left) == str(right)
        else:
            same = _sampler_key(str(left)) == _sampler_key(str(right))
        if not same:
            out[key] = {"saved": left, "graph": right}
    return out


def _notes(saved, traced, graph, ui, parameters_text, prompt_source, mismatches) -> list[str]:
    notes = []
    if saved.get("steps") and not traced.get("steps"):
        notes.append("Sampling values come from a saved metadata block in the file.")
    if traced and not saved.get("steps"):
        notes.append("No A1111 block here. Sampling values were traced through the node graph.")
    if mismatches:
        pairs = ", ".join(f"{key} {value['saved']} → {value['graph']}" for key, value in mismatches.items())
        notes.append(f"The saved parameters and the sampler node disagree ({pairs}). The block is what other readers show; the graph is what actually ran.")
    if prompt_source == "graph":
        notes.append("Prompts were rebuilt by following the conditioning links back to their text nodes.")
    if graph and not ui:
        notes.append("Only the API prompt is saved. There is no canvas graph to open in ComfyUI.")
    if ui and not graph:
        notes.append("Only the canvas graph is saved. No executed API prompt.")
    canvas_samplers = [
        node for node in (ui.get("nodes") or [])
        if isinstance(node, dict) and _is_sampler({**node, "class_type": node.get("type")})
    ]
    if ui and not canvas_samplers:
        notes.append("The canvas has no plain sampler node; the sampler lives inside a custom node.")
    if not parameters_text and not graph:
        notes.append("This image has no ComfyUI graph. A1111, NovelAI, and InvokeAI blocks are read where present.")
    return notes


# ----------------------------------------------------------------------- output

def _field(ident, label, value, rows=1, lazy=""):
    text = "" if lazy else (NOT_RECORDED if value in (None, "") else str(value))
    field = {"id": ident, "label": label, "value": text, "rows": rows}
    if lazy:
        field["lazy"] = lazy
    return field


def _mp(width: str, height: str) -> str:
    try:
        return f"{(int(width) * int(height)) / 1_000_000:.1f} MP"
    except (TypeError, ValueError):
        return ""


def _ratio(width: str, height: str) -> str:
    try:
        from math import gcd

        w, h = int(width), int(height)
        divisor = gcd(w, h)
        return f"{w // divisor}:{h // divisor}"
    except (TypeError, ValueError, ZeroDivisionError):
        return ""


def _value(analysis: dict, key: str) -> str:
    saved = analysis.get("saved") or {}
    traced = analysis.get("traced") or {}
    if saved.get(key) not in (None, ""):
        return str(saved[key])
    if traced.get(key) not in (None, ""):
        return _number(traced[key]) if key != "sampler" else str(traced[key])
    return ""


def _summary_fields(analysis: dict) -> list[dict]:
    width, height = str(analysis.get("width") or ""), str(analysis.get("height") or "")
    size = f"{width} × {height} · {_mp(width, height)} · {_ratio(width, height)}" if width and height else NOT_RECORDED
    try:
        stat = os.stat(analysis.get("path") or "")
        file_line = f"{stat.st_size / 1024:.0f} KB · {os.path.splitext(analysis['path'])[1].lstrip('.').upper()}"
    except OSError:
        file_line = NOT_RECORDED
    graph_nodes = len(analysis.get("graph") or {})
    ui_nodes = len(analysis.get("ui_nodes") or [])
    ui_links = len(analysis.get("ui_links") or [])
    groups = analysis.get("groups") or []
    graph_line = []
    if ui_nodes or ui_links:
        graph_line.append(f"{ui_nodes} nodes · {ui_links} links")
    if groups:
        graph_line.append(f"{len(groups)} groups")
    if graph_nodes:
        graph_line.append(f"{graph_nodes} executed")
    if analysis.get("muted"):
        graph_line.append(f"{analysis['muted']} muted/bypassed")
    version = (analysis.get("saved") or {}).get("version") or ""
    return [
        _field("format", "Format", analysis.get("format_label") or NOT_RECORDED),
        _field("detail", "Stored as", analysis.get("format_detail") or NOT_RECORDED),
        _field("size", "Image", size),
        _field("file", "File", file_line),
        _field("generator", "Generator", version or NOT_RECORDED),
        _field("graph", "Graph", " · ".join(graph_line) or NOT_RECORDED),
        _field("keys", "Metadata blocks", ", ".join(analysis.get("keys") or []) or NOT_RECORDED, 2),
        _field("notes", "What was recovered", "\n".join(f"• {note}" for note in (analysis.get("notes") or [])) or "Everything needed was stored plainly.", 6),
    ]


def _sampling_fields(analysis: dict) -> list[dict]:
    saved = analysis.get("saved") or {}
    traced = analysis.get("traced") or {}
    sampler = _value(analysis, "sampler")
    scheduler = _value(analysis, "scheduler")
    sampler = _pretty_filter(SAMPLER_ALIASES, sampler)
    scheduler = _pretty_filter(SCHEDULER_ALIASES, scheduler)
    start = traced.get("start_at_step")
    end = traced.get("end_at_step")
    span = f"{_number(start)} → {_number(end)}" if start is not None and end is not None else ""
    fields = [
        _field("seed", "Seed", _value(analysis, "seed")),
        _field("steps", "Steps", _value(analysis, "steps")),
        _field("cfg", "CFG scale", _value(analysis, "cfg")),
        _field("sampler", "Sampler", sampler),
        _field("scheduler", "Scheduler", scheduler),
        _field("denoise", "Denoise", _value(analysis, "denoise")),
    ]
    if span:
        fields.append(_field("span", "Step span", span))
    if analysis.get("clip_skip"):
        fields.append(_field("clip", "Clip skip", analysis["clip_skip"]))
    if analysis.get("batch"):
        fields.append(_field("batch", "Batch size", analysis["batch"]))
    if analysis.get("primary_id"):
        fields.append(_field("node", "Sampler node", f"#{analysis['primary_id']} {analysis['graph'][analysis['primary_id']].get('class_type', '')}".strip()))
    if analysis.get("mismatches"):
        rows = "\n".join(
            f"{key}: saved {value['saved']} · graph {value['graph']}"
            for key, value in analysis["mismatches"].items()
        )
        fields.append(_field("mismatch", "Saved vs executed", rows, 4))
    elif traced and saved.get("steps"):
        fields.append(_field("agree", "Saved vs executed", "Identical. The PNG block matches the sampler node.", 2))
    return fields


def _model_text(analysis: dict) -> str:
    rows = analysis.get("models") or []
    if not rows:
        return NOT_RECORDED
    lines = []
    for row in rows[:16]:
        flag = "" if row.get("used") else "  (not wired into the output)"
        lines.append(f"{row['role']}: {row['name']}{flag}")
    if len(rows) > 16:
        lines.append(f"… {len(rows) - 16} more loaders. Open the ComfyUI tab for the full list.")
    return "\n".join(lines)


def _lora_text(analysis: dict) -> str:
    rows = analysis.get("loras") or []
    if not rows:
        return "None recorded"
    active = [row for row in rows if row.get("enabled")]
    shown = active or rows
    lines = []
    for row in shown[:20]:
        strength = row.get("strength") or ""
        clip = row.get("clip") or ""
        bits = []
        if strength:
            bits.append(f"model {strength}")
        if clip and clip != strength:
            bits.append(f"clip {clip}")
        state = "" if row.get("enabled") else "  [off]"
        lines.append(f"{row['name']}  ({', '.join(bits) or 'strength not recorded'}){state}")
    if len(rows) > len(shown):
        lines.append(f"… {len(rows) - len(shown)} more disabled slots. Open the ComfyUI tab for the full list.")
    return "\n".join(lines)


def _api_text(analysis: dict) -> str:
    graph = analysis.get("graph") or {}
    if not graph:
        return "No API prompt in this file."
    nodes = len(graph)
    counts = analysis.get("counts") or Counter()
    lines = [f"{nodes} executed nodes"]
    for name, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:24]:
        lines.append(f"  {count:>3}  {name}")
    if len(counts) > 24:
        lines.append(f"  …  {len(counts) - 24} more node types")
    return "\n".join(lines)


def _groups_text(analysis: dict) -> str:
    groups = analysis.get("groups") or []
    return "\n".join(groups) if groups else "The canvas has no groups."


def inspect(path: str) -> dict:
    """Element groups for the Metadata tab."""
    if not path or not os.path.isfile(path):
        return _pack("File is missing.", "No image was picked, so there is nothing to read.")
    analysis = analyse(path)
    if not analysis.get("ok"):
        return _pack("Could not read the image", str(analysis.get("error") or NOT_RECORDED))
    if analysis.get("format") == "none":
        return _pack(
            "No generation metadata",
            "This image carries no ComfyUI graph, parameters block, NovelAI comment, or InvokeAI metadata. "
            "PNG and WebP keep it; JPEG and most exporters throw it away.",
            analysis,
        )
    groups = [
        {"id": "summary", "label": "Summary", "fields": _summary_fields(analysis)},
        {"id": "sampling", "label": "Sampling", "fields": _sampling_fields(analysis)},
        {
            "id": "prompts",
            "label": "Prompts",
            "fields": [
                _field("positive", "Positive prompt", analysis.get("positive") or NOT_RECORDED, 7),
                _field("negative", "Negative prompt", analysis.get("negative") or NOT_RECORDED, 5),
                _field("source", "Where the text came from", analysis.get("prompt_source") or NOT_RECORDED),
            ],
        },
        {
            "id": "models",
            "label": "Models",
            "fields": [
                _field("base", "Checkpoints & loaders", _model_text(analysis), 8),
                _field("loras", "LoRAs", _lora_text(analysis), 7),
                _field("clip", "Clip skip", analysis.get("clip_skip") or NOT_RECORDED),
            ],
        },
        {"id": "nodes", "label": "Nodes", "fields": [
            _field("summary", "Node counts", _api_text(analysis), 10),
            _field("groups", "Canvas groups", _groups_text(analysis), 5),
        ]},
        {
            "id": "workflow",
            "label": "Workflow",
            "fields": [
                _field("json", "Workflow (canvas graph)", "", 18, lazy="workflow"),
                _field("prompt", "API prompt (executed)", "", 14, lazy="prompt"),
            ],
        },
        {
            "id": "raw",
            "label": "Raw",
            "fields": [
                _field("parameters", "Parameters block", analysis.get("parameters") or "No A1111-style parameters block.", 8),
                _field("blocks", "Stored blocks", "\n".join(f"{key}: {len(str(analysis['meta'].get(key, ''))):,} chars" for key in analysis.get("keys") or []) or NOT_RECORDED, 5),
            ],
        },
    ]
    payload = {
        "format": analysis.get("format"),
        "format_label": analysis.get("format_label"),
        "format_detail": analysis.get("format_detail"),
        "groups": groups,
        "warnings": analysis.get("notes") or [],
        "summary": {
            "format": analysis.get("format_label"),
            "width": analysis.get("width"),
            "height": analysis.get("height"),
            "nodes": len(analysis.get("graph") or {}),
        },
    }
    return payload


def _pack(title: str, message: str, analysis: dict | None = None) -> dict:
    return {
        "format": (analysis or {}).get("format", "none"),
        "format_label": (analysis or {}).get("format_label", ""),
        "format_detail": (analysis or {}).get("format_detail", ""),
        "groups": [
            {
                "id": "summary",
                "label": "Summary",
                "fields": [_field("note", title, message, 5)],
            }
        ],
        "warnings": [message],
        "summary": {},
    }


# ---------------------------------------------------------------- comfyui tab

def _sample_rows(analysis: dict) -> list[dict]:
    saved = analysis.get("saved") or {}
    traced = analysis.get("traced") or {}
    rows = []
    for key, label in (
        ("seed", "Seed"),
        ("steps", "Steps"),
        ("cfg", "CFG scale"),
        ("sampler", "Sampler"),
        ("scheduler", "Scheduler"),
        ("denoise", "Denoise"),
    ):
        value = _value(analysis, key)
        origin = "saved" if saved.get(key) not in (None, "") else ("graph" if traced.get(key) not in (None, "") else "")
        if key == "sampler" and value:
            pretty = _friendly(SAMPLER_ALIASES, value)
            display = pretty if pretty.lower() == value.lower() else (f"{value} · {pretty}" if pretty != value else value)
        elif key == "scheduler" and value:
            pretty = _friendly(SCHEDULER_ALIASES, value)
            display = pretty if pretty.lower() == value.lower() else (f"{value} · {pretty}" if pretty != value else value)
        else:
            display = _number(value) if value else ""
        rows.append({"label": label, "value": display, "origin": origin})
    if analysis.get("clip_skip"):
        rows.append({"label": "Clip skip", "value": str(analysis["clip_skip"]), "origin": "saved" if saved.get("clip_skip") else "graph"})
    if analysis.get("batch"):
        rows.append({"label": "Batch", "value": str(analysis["batch"]), "origin": "graph"})
    if analysis.get("mismatches"):
        rows.append({
            "label": "Graph says",
            "value": " · ".join(f"{key} {value['graph']}" for key, value in analysis["mismatches"].items()),
            "origin": "warning",
        })
    return [row for row in rows if row["value"]]


def _glance_rows(analysis: dict) -> list[dict]:
    width, height = str(analysis.get("width") or ""), str(analysis.get("height") or "")
    size = f"{width} × {height}" if width and height else ""
    if size and _mp(width, height):
        size = f"{size} · {_mp(width, height)}"
    graph_nodes = len(analysis.get("graph") or {})
    ui_nodes = len(analysis.get("ui_nodes") or [])
    ui_links = len(analysis.get("ui_links") or [])
    rows = [
        {"label": "Format", "value": analysis.get("format_label") or "Unknown", "origin": ""},
        {"label": "Stored as", "value": analysis.get("format_detail") or "", "origin": ""},
        {"label": "Image", "value": size, "origin": ""},
        {"label": "Graph", "value": f"{ui_nodes} nodes · {ui_links} links" if ui_nodes else "", "origin": ""},
        {"label": "Executed", "value": f"{graph_nodes} nodes" if graph_nodes else "", "origin": ""},
        {"label": "Groups", "value": f"{len(analysis.get('groups') or [])}" if analysis.get("groups") else "", "origin": ""},
        {"label": "Prompt source", "value": analysis.get("prompt_source") or "", "origin": ""},
    ]
    try:
        path = analysis.get("path") or ""
        stat = os.stat(path)
        rows.insert(2, {"label": "File", "value": f"{stat.st_size / 1024:.0f} KB · {os.path.splitext(path)[1].lstrip('.').upper()}", "origin": ""})
    except OSError:
        pass
    return [row for row in rows if row["value"]]


def detail(path: str) -> dict:
    """Compact structure for the ComfyUI tab: rows, node list, no raw JSON."""
    if not path or not os.path.isfile(path):
        return {"ok": False, "error": "That file is gone.", "format": "none"}
    analysis = analyse(path)
    if not analysis.get("ok"):
        return {"ok": False, "error": str(analysis.get("error") or "Could not read that image."), "format": "none"}

    nodes = _ui_node_rows(analysis.get("ui") or {})
    if not nodes:
        counts = _consumers(analysis.get("graph") or {})
        nodes = [
            {
                "id": node_id,
                "class": str(node.get("class_type") or "Node"),
                "title": str((node.get("_meta") or {}).get("title") or ""),
                "group": "",
                "mode": 0,
                "state": "",
                "values": _api_input_summary(analysis["graph"], node),
                "used": counts.get(node_id, 0) > 0,
            }
            for node_id, node in (analysis.get("graph") or {}).items()
        ]
        nodes.sort(key=_id_key)

    counts = Counter(node["class"] for node in nodes)
    top = [{"name": name, "count": count} for name, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:8]]
    return {
        "ok": True,
        "format": analysis.get("format"),
        "format_label": analysis.get("format_label"),
        "format_detail": analysis.get("format_detail"),
        "glance": _glance_rows(analysis),
        "sampling": _sample_rows(analysis),
        "positive": analysis.get("positive") or "",
        "negative": analysis.get("negative") or "",
        "prompt_source": analysis.get("prompt_source") or "",
        "models": analysis.get("models") or [],
        "loras": analysis.get("loras") or [],
        "groups": analysis.get("groups") or [],
        "nodes": nodes,
        "top_nodes": top,
        "node_count": len(nodes),
        "link_count": len(analysis.get("ui_links") or []),
        "warnings": analysis.get("notes") or [],
        "has_workflow": bool(analysis.get("workflow_raw")),
        "has_prompt": bool(analysis.get("prompt_raw")),
        "parameters": analysis.get("parameters") or "",
    }


def quick(path: str) -> dict:
    """A tiny badge for a gallery thumbnail, without the whole node list."""
    if not path or not os.path.isfile(path):
        return {"format": "none", "format_label": "Missing"}
    analysis = analyse(path)
    if not analysis.get("ok"):
        return {"format": "none", "format_label": "Unreadable", "error": analysis.get("error")}
    return {
        "format": analysis.get("format"),
        "format_label": analysis.get("format_label"),
        "nodes": len(analysis.get("ui_nodes") or []),
        "links": len(analysis.get("ui_links") or []),
        "executed": len(analysis.get("graph") or {}),
        "has_workflow": bool(analysis.get("workflow_raw")),
        "has_prompt": bool(analysis.get("prompt_raw")),
        "steps": _value(analysis, "steps"),
        "seed": _value(analysis, "seed"),
        "sampler": _value(analysis, "sampler"),
    }


def _api_input_summary(graph: dict, node: dict) -> str:
    parts = []
    for key, value in (node.get("inputs") or {}).items():
        linked = _linked(graph, value)
        if linked is not None:
            continue
        if isinstance(value, (dict, list)):
            continue
        text = _value_text(value)
        if not text:
            continue
        if len(text) > 70:
            text = text[:67].rstrip() + "…"
        parts.append(f"{key}={text}")
    return " · ".join(parts[:6])


def json_text(path: str, which: str = "workflow") -> dict:
    """The full payload on demand, so lists stay light."""
    if not path or not os.path.isfile(path):
        return {"ok": False, "error": "That file is gone."}
    meta = _cached_meta(path)
    if "_error" in meta:
        return {"ok": False, "error": meta["_error"]}
    stem = os.path.splitext(os.path.basename(path))[0]
    which = (which or "workflow").lower()
    if which == "prompt":
        raw = _lookup(meta, "prompt")
        if not raw:
            return {"ok": False, "error": "This image has no API prompt. Only the canvas graph was saved."}
        name = f"{stem}-api-prompt.json"
    elif which == "metadata":
        payload = {key: value for key, value in meta.items()}
        return {"ok": True, "text": json.dumps(payload, indent=2, ensure_ascii=False), "name": f"{stem}-metadata.json"}
    else:
        raw = _lookup(meta, "workflow")
        if not raw:
            if _lookup(meta, "prompt"):
                return json_text(path, "prompt")
            return {"ok": False, "error": "This image has no ComfyUI workflow."}
        name = f"{stem}-workflow.json"
    pretty = _parse_json(raw)
    text = json.dumps(pretty, indent=2, ensure_ascii=False) if pretty is not None else raw
    return {"ok": True, "text": text, "name": name}
