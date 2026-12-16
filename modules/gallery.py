"""Turn picked files, videos, and clipboard images into gallery entries."""

from __future__ import annotations

import base64
import io
import os
from collections import OrderedDict
from pathlib import Path

from PIL import Image, ImageOps

from modules.paths import imports_dir

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".gif", ".avif"}
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv", ".wmv", ".m4v"}
MAX_ITEMS = 40
_PREVIEWS: OrderedDict = OrderedDict()
_PREVIEW_CACHE = 6


def kind_of(path: str) -> str:
    ext = os.path.splitext(path or "")[1].lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in VIDEO_EXTS:
        return "video"
    return "unsupported"


def thumbnail(path: str, edge: int = 360) -> str:
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw).convert("RGB")
        image.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=82)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def image_info(path: str) -> dict:
    """Size, format, and file facts used by the preview modal."""
    info: dict = {}
    try:
        with Image.open(path) as image:
            width, height = image.size
            try:
                orientation = image.getexif().get(0x0112, 1)
            except Exception:
                orientation = 1
            if orientation in {5, 6, 7, 8}:
                width, height = height, width
            info["width"], info["height"] = width, height
            info["format"] = (image.format or os.path.splitext(path)[1].lstrip(".") or "image").upper()
    except Exception:
        return {}
    try:
        stat = os.stat(path)
        info["bytes"] = stat.st_size
        info["mtime"] = stat.st_mtime
    except OSError:
        pass
    return info


def preview_url(path: str, edge: int = 2400) -> str:
    """A large preview, cached briefly so the arrows feel instant."""
    try:
        stamp = os.stat(path).st_mtime_ns
    except OSError:
        stamp = 0
    key = (path, stamp)
    cached = _PREVIEWS.get(key)
    if cached:
        _PREVIEWS.move_to_end(key)
        return cached
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw)
        alpha = image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info)
        image.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        if alpha:
            image.save(buffer, format="PNG", optimize=True)
            mime = "image/png"
        else:
            image.convert("RGB").save(buffer, format="JPEG", quality=90)
            mime = "image/jpeg"
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    url = f"data:{mime};base64,{encoded}"
    _PREVIEWS[key] = url
    while len(_PREVIEWS) > _PREVIEW_CACHE:
        _PREVIEWS.popitem(last=False)
    return url


def clipboard_text() -> str:
    """Read CF_UNICODETEXT with the Win32 API; ImageGrab only handles images."""
    if os.name != "nt":
        return ""
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    user32.CloseClipboard.restype = wintypes.BOOL
    kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    if not user32.OpenClipboard(None):
        return ""
    try:
        handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
        if not handle:
            return ""
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            return ""
        try:
            return ctypes.wstring_at(pointer)[:20000]
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def expand_paths(paths, limit: int) -> tuple[list[str], list[str]]:
    """Images pass through. Videos become frames. Returns paths and warnings."""
    from modules.video_processor import process_video_upload

    images: list[str] = []
    warnings: list[str] = []
    for raw in paths or []:
        path = str(raw)
        if not path or not os.path.isfile(path):
            continue
        media = kind_of(path)
        if media == "image":
            images.append(path)
        elif media == "video":
            frames, _folder = process_video_upload(path)
            if not frames:
                warnings.append(f"Could not read frames from {os.path.basename(path)}.")
            images.extend(frames)
        else:
            warnings.append(f"{os.path.basename(path)} is not a supported image or video.")
        if len(images) >= limit:
            images = images[:limit]
            warnings.append(f"Only the first {MAX_ITEMS} images are kept.")
            break
    return images, warnings


def paste_clipboard() -> tuple[list[str], list[str]]:
    from PIL import ImageGrab

    data = ImageGrab.grabclipboard()
    if data is None:
        return [], ["The clipboard does not have an image."]
    if isinstance(data, list):
        paths = [item for item in data if isinstance(item, str) and os.path.isfile(item)]
        if not paths:
            return [], ["The clipboard files are not images."]
        return expand_paths(paths, MAX_ITEMS)
    if not isinstance(data, Image.Image):
        return [], ["The clipboard does not have an image."]
    folder = imports_dir() / "clipboard"
    folder.mkdir(parents=True, exist_ok=True)
    index = len(list(folder.glob("clipboard-*.png"))) + 1
    dest = folder / f"clipboard-{index:03d}.png"
    ImageOps.exif_transpose(data).convert("RGB").save(dest, format="PNG")
    return [str(dest)], []


def safe_name(path: str) -> str:
    return Path(path).name or "image"


def source_file(folder, name: str, source) -> str | None:
    """Write a source URL beside an output image, when the image came from a link."""
    text = str(source or "").strip()
    if not text:
        return None
    path = Path(folder) / f"source-{name}.txt"
    try:
        path.write_text(text + "\n", encoding="utf-8")
        return str(path)
    except OSError:
        return None
