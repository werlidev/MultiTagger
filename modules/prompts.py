"""Turn tags into a prompt with the Qwen captioner. The model downloads on demand."""

from __future__ import annotations

from modules import captioner
from modules.caption_prompts import DEFAULT_TAG_PROMPT, STYLES, SYSTEM_PROMPTS
from modules.runtime import INFERENCE_LOCK


def generate(message, style="Creative", progress=None, on_token=None) -> str:
    text = "" if message is None else str(message).strip()
    if not text:
        return ""
    if len(text) > 6000:
        text = text[:6000]
    system_prompt = SYSTEM_PROMPTS.get(style, SYSTEM_PROMPTS.get(DEFAULT_TAG_PROMPT, ""))
    with INFERENCE_LOCK:
        try:
            return captioner.generate_text(text, system_prompt, progress=progress, on_token=on_token)
        except Exception as exc:
            return f"Inference error: {exc}"
