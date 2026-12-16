"""Read previous runs from outputs/ for the History tab.

The History tab is read-only: it lists the images that were copied into each
output folder and the tags, caption, or workflow that belongs to them.  The
scanner is deliberately forgiving because older output folders were written by
several versions of the app.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
import zipfile
from collections import OrderedDict
from pathlib import Path

from modules.gallery import image_info, preview_url, thumbnail
from modules.paths import outputs_dir

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".avif"}
KINDS = {
    "wd": "WD",
    "pixai": "PixAI",
    "caption": "Caption",
    "ground": "Grounding",
    "clothes": "Clothing",
    "upscale": "Upscale",
}
RUN_PREFIXES = tuple(f"{kind}-" for kind in KINDS)
THUMB_CACHE_SIZE = 80
_PREVIEWS: OrderedDict[tuple[str, int, str], str] = OrderedDict()
_LOCK = threading.RLock()


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _format_tag(value) -> str:
    text = str(value or "").replace("\\", "").replace("_", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text.replace("(", r"\(").replace(")", r"\)")


def _format_tags(values) -> str:
    if not values:
        return ""
    if isinstance(values, str):
        values = values.split(",")
    return ", ".join(_format_tag(value) for value in values if str(value).strip())


def _rating_label(name: str) -> str:
    text = str(name or "").strip().lower()
    text = text.replace("rating:", "").replace("rating_", "").replace("_", " ").strip()
    return {"g": "general", "s": "sensitive", "q": "questionable", "e": "explicit"}.get(text, text)


def _rating_scores(detail: dict) -> dict:
    for key in ("rating", "rating_scores"):
        raw = detail.get(key)
        if not isinstance(raw, dict):
            continue
        scores = {}
        for label, value in raw.items():
            try:
                scores[_rating_label(str(label))] = float(value)
            except (TypeError, ValueError):
                continue
        if scores:
            return scores
    raw = detail.get("rating_tags")
    if isinstance(raw, dict):
        scores = {}
        for label, value in raw.items():
            try:
                scores[_rating_label(str(label))] = float(value)
            except (TypeError, ValueError):
                continue
        if scores:
            return scores
    return {}


def _run_kind(folder: Path) -> str:
    name = folder.name.lower()
    for kind in KINDS:
        if name.startswith(f"{kind}-"):
            return kind
    return ""


def _run_date(folder: Path) -> float:
    try:
        return folder.stat().st_mtime
    except OSError:
        return 0.0


def _entry_id(path: Path) -> str:
    return hashlib.sha1(str(path).encode("utf-8", "replace")).hexdigest()[:16]


def _thumb(path: Path, kind: str = "") -> str:
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        stamp = 0
    key = (str(path), stamp, kind)
    with _LOCK:
        cached = _PREVIEWS.get(key)
        if cached is not None:
            _PREVIEWS.move_to_end(key)
            return cached
    try:
        if kind == "clothes":
            from modules.segmentation import thumbnail as clothes_thumbnail

            value = clothes_thumbnail(str(path), edge=300)
        else:
            value = thumbnail(str(path), edge=300)
    except Exception:
        value = ""
    with _LOCK:
        _PREVIEWS[key] = value
        while len(_PREVIEWS) > THUMB_CACHE_SIZE:
            _PREVIEWS.popitem(last=False)
    return value


def _pixai_fields(detail: dict) -> tuple[list[dict], str, dict]:
    character = _format_tags(detail.get("character_tags"))
    general = _format_tags(detail.get("general_tags"))
    copyright_tags = _format_tags(detail.get("copyright_tags"))
    style = _format_tags(detail.get("style_tags"))
    meta = _format_tags(detail.get("meta_tags"))
    combined = _format_tags(detail.get("combined_tags"))
    fields = [
        {"id": "character", "label": "Character tags", "value": character, "rows": 3},
        {"id": "general", "label": "General tags", "value": general, "rows": 4},
        {"id": "copyright", "label": "Copyright / IP", "value": copyright_tags, "rows": 3},
        {"id": "style", "label": "Style tags", "value": style, "rows": 2},
        {"id": "meta", "label": "Meta tags", "value": meta, "rows": 2},
        {"id": "combined", "label": "Combined tags", "value": combined, "rows": 6},
    ]
    fields = [field for field in fields if field["value"]]
    return fields, combined, _rating_scores(detail)


def _wd_fields(folder: Path, stem: str) -> tuple[list[dict], str, dict]:
    output = _read_text(folder / f"{stem}.txt")
    categorized = _read_text(folder / f"{stem}_categorized.txt")
    combined = output or categorized
    fields = []
    if output:
        fields.append({"id": "output", "label": "Output", "value": output, "rows": 6})
    if categorized:
        fields.append({"id": "categorized", "label": "Categorized tags", "value": categorized, "rows": 6})
    if not fields:
        fields.append({"id": "output", "label": "Output", "value": "The tag files for this image are missing.", "rows": 2})
    rating = {}
    detail_path = folder / f"detailed_json-{stem}.json"
    if detail_path.is_file():
        try:
            detail = json.loads(detail_path.read_text(encoding="utf-8"))
            if isinstance(detail, dict):
                rating = _rating_scores(detail)
                if not combined:
                    combined = str(detail.get("combined_tags") or "")
        except (OSError, ValueError):
            pass
    return fields, combined, rating


def _caption_fields(folder: Path, stem: str) -> tuple[list[dict], str, dict]:
    text = _read_text(folder / f"{stem}.txt")
    fields = [{"id": "caption", "label": "Caption", "value": text or "The caption file for this image is missing.", "rows": 8}]
    return fields, text, {}


def _ground_fields(folder: Path, stem: str, words: list[str]) -> list[dict]:
    """The caption plus the phrases the boxes belong to, in the AI Toolkit format."""
    fields = _caption_fields(folder, stem)[0]
    boxes = _read_text(folder / f"{stem}.boxes.txt")
    phrases = []
    for line in boxes.splitlines():
        try:
            numbers = [int(value) for value in line.split()]
        except ValueError:
            continue
        if len(numbers) < 6:
            continue
        first, last = numbers[0], numbers[1]
        coordinates = numbers[2:]
        boxes_for = len(coordinates) // 4
        label = " ".join(words[first: last + 1]) if words else f"{first}-{last}"
        phrases.append(f"{label} · {boxes_for} box{'es' if boxes_for != 1 else ''}")
    if phrases:
        fields.append({
            "id": "phrases",
            "label": "Phrases and boxes",
            "value": "\n".join(phrases),
            "rows": min(14, max(4, len(phrases))),
        })
        fields.append({
            "id": "boxes",
            "label": "Boxes file",
            "value": boxes,
            "rows": 6,
        })
    return fields


def _clothes_fields(folder: Path, stem: str) -> tuple[list[dict], str, dict]:
    """The categories kept by the clothing parser, with their pixel shares."""
    detail_path = folder / f"detailed_json-{stem}.json"
    detail = {}
    if detail_path.is_file():
        try:
            loaded = json.loads(detail_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                detail = loaded
        except (OSError, ValueError):
            detail = {}
    if not detail:
        text = _read_text(folder / f"{stem}.txt")
        fields = [{"id": "cutout", "label": "Cut-out", "value": text or "The cut-out files for this image are missing.", "rows": 6}]
        return fields, text, {}
    kept = [str(name) for name in detail.get("kept") or []]
    selected = [str(name) for name in detail.get("selected") or []]
    rows = detail.get("categories") or []
    percentages = []
    for row in rows:
        try:
            percentages.append(f"{row.get('name')} {float(row.get('percent') or 0):.1f}%")
        except (TypeError, ValueError):
            continue
    combined = ", ".join(kept) or ", ".join(str(row.get("name")) for row in rows if isinstance(row, dict))
    if kept:
        kept_text = ", ".join(kept)
    elif selected:
        kept_text = "none of the ticked categories were found — the cut-out is empty"
    else:
        kept_text = "nothing ticked — the cut-out is empty"
    facts = [
        f"Model: {detail.get('model_label') or detail.get('model') or 'SegFormer'}",
        f"Kept: {kept_text}",
        f"Device: {detail.get('device') or 'CPU'}",
    ]
    try:
        facts.append(f"Time: {float(detail.get('seconds') or 0):.2f}s")
    except (TypeError, ValueError):
        pass
    if detail.get("width") and detail.get("height"):
        facts.append(f"Size: {detail.get('width')} × {detail.get('height')}")
    if detail.get("background"):
        facts.append(f"Background: {str(detail.get('background')).title()}")
    fields = [
        {"id": "kept", "label": "Kept visible", "value": "\n".join(facts), "rows": max(4, len(facts) + 1)},
    ]
    if percentages:
        fields.append(
            {
                "id": "categories",
                "label": "Categories found",
                "value": "\n".join(percentages),
                "rows": min(14, max(4, len(percentages))),
            }
        )
    return fields, combined, {}


def _upscale_fields(folder: Path, stem: str) -> tuple[list[dict], str, dict]:
    """The recipe and size change for a Kandinsky ImageSR result."""
    detail_path = folder / f"detailed_json-{stem}.json"
    detail = {}
    if detail_path.is_file():
        try:
            loaded = json.loads(detail_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                detail = loaded
        except (OSError, ValueError):
            detail = {}
    if not detail:
        return [{"id": "result", "label": "Result", "value": "The recipe for this upscale is missing.", "rows": 4}], "", {}
    scale = int(detail.get("scale") or 0)
    facts = [f"Model: {detail.get('model_label') or 'Kandinsky ImageSR 2.0'}", f"Scale: ×{scale}"]
    if detail.get("source_width") and detail.get("source_height") and detail.get("output_width") and detail.get("output_height"):
        facts.append(
            f"Size: {detail.get('source_width')} × {detail.get('source_height')} → "
            f"{detail.get('output_width')} × {detail.get('output_height')} px"
        )
    facts.append(f"Creativity: {detail.get('creativity')} · {detail.get('creativity_label') or ''}".rstrip(" ·"))
    if detail.get("one_step_t") is not None:
        facts.append(f"Flow timestep: {detail.get('one_step_t')}")
    if detail.get("tiles"):
        facts.append(f"Tiles: {detail.get('tiles')}")
    facts.append(f"Device: {detail.get('device') or 'GPU'}")
    try:
        facts.append(f"Time: {float(detail.get('seconds') or 0):.1f}s")
    except (TypeError, ValueError):
        pass
    recipe = [
        f"Overlap: {detail.get('overlap')}",
        f"Tiles at once: {detail.get('tile_batch')}",
        f"Polish: {detail.get('polish')}",
        f"Format: {str(detail.get('format') or 'png').upper()}",
    ]
    if detail.get("resized"):
        recipe.append("The input was resized to fit the output side limit.")
    fields = [
        {"id": "result", "label": "Result", "value": "\n".join(facts), "rows": max(4, len(facts) + 1)},
        {"id": "recipe", "label": "Recipe", "value": "\n".join(recipe), "rows": 5},
    ]
    return fields, "\n".join(facts + recipe), {}


def _fields_for(folder: Path, kind: str, stem: str) -> tuple[list[dict], str, dict]:
    if kind == "pixai":
        detail_path = folder / f"detailed_json-{stem}.json"
        if detail_path.is_file():
            try:
                detail = json.loads(detail_path.read_text(encoding="utf-8"))
                if isinstance(detail, dict):
                    return _pixai_fields(detail)
            except (OSError, ValueError):
                pass
    if kind == "caption":
        return _caption_fields(folder, stem)
    if kind == "ground":
        text = _read_text(folder / f"{stem}.txt")
        words = text.split()
        return _ground_fields(folder, stem, words), text, {}
    if kind == "clothes":
        return _clothes_fields(folder, stem)
    if kind == "upscale":
        return _upscale_fields(folder, stem)
    if kind == "wd":
        return _wd_fields(folder, stem)
    # Unknown or partially written folders still get a useful entry.
    for fallback in (f"{stem}.txt", f"detailed_json-{stem}.json"):
        path = folder / fallback
        if path.is_file():
            return [{"id": "output", "label": "Result", "value": _read_text(path), "rows": 6}], _read_text(path), {}
    return [], "", {}


def _zip_path(folder: Path) -> Path | None:
    zips = sorted(folder.glob("MultiTagger-*.zip"), key=lambda path: path.stat().st_mtime, reverse=True)
    for path in zips:
        if path.is_file():
            return path
    return None


def _source_for(folder: Path, stem: str) -> str:
    for name in (f"source-{stem}.txt", f"{stem}_source.txt"):
        path = folder / name
        if path.is_file():
            text = _read_text(path)
            if text:
                return text.splitlines()[0].strip()
    detail_path = folder / f"detailed_json-{stem}.json"
    if detail_path.is_file():
        try:
            detail = json.loads(detail_path.read_text(encoding="utf-8"))
            if isinstance(detail, dict):
                return str(detail.get("source") or "").strip()
        except (OSError, ValueError):
            pass
    return ""


def _make_zip(folder: Path) -> Path | None:
    existing = _zip_path(folder)
    if existing:
        return existing
    try:
        destination = outputs_dir() / ".history-zips" / f"{folder.name}.zip"
        destination.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.iterdir()):
                if path.is_file() and path != destination:
                    archive.write(path, arcname=path.name)
        return destination
    except OSError:
        return None


def _entry(folder: Path, kind: str, path: Path, with_thumb: bool) -> dict:
    stem = path.stem
    fields, combined, rating = _fields_for(folder, kind, stem)
    try:
        stat = path.stat()
        size = stat.st_size
        modified = stat.st_mtime
    except OSError:
        size = 0
        modified = _run_date(folder)
    entry = {
        "id": _entry_id(path),
        "kind": kind,
        "kind_label": KINDS.get(kind, "Run"),
        "name": path.name,
        "folder": folder.name,
        "path": str(path),
        "folder_path": str(folder),
        "mtime": modified,
        "width": None,
        "height": None,
        "bytes": size,
        "format": "",
        "fields": fields,
        "rating": rating,
        "tags": combined,
        "source": _source_for(folder, stem),
        "prompt": "",
        "thumb": _thumb(path, kind) if with_thumb else "",
    }
    return entry


def _all_entries() -> list[dict]:
    root = outputs_dir()
    folders = []
    try:
        for folder in root.iterdir():
            if folder.is_dir() and folder.name.lower().startswith(RUN_PREFIXES):
                folders.append(folder)
    except OSError:
        return []
    folders.sort(key=lambda folder: (_run_date(folder), folder.name), reverse=True)
    entries: list[dict] = []
    for folder in folders:
        kind = _run_kind(folder)
        if not kind:
            continue
        try:
            files = [path for path in folder.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTS]
        except OSError:
            continue
        if kind == "clothes":
            kept_files = []
            for path in files:
                derived = False
                for suffix in (".labels.png", ".mask.png", ".overlay.png"):
                    if path.name.endswith(suffix):
                        primary = path.name[: -len(suffix)] + ".png"
                        if (folder / primary).is_file():
                            derived = True
                            break
                if not derived:
                    kept_files.append(path)
            files = kept_files
        files.sort(key=lambda path: path.name.lower())
        for path in files:
            entries.append(_entry(folder, kind, path, False))
    return entries


def _matches(entry: dict, query: str) -> bool:
    if not query:
        return True
    needle = query.casefold()
    if needle in entry["name"].casefold() or needle in entry["folder"].casefold():
        return True
    for field in entry.get("fields") or []:
        if needle in str(field.get("value") or "").casefold():
            return True
    return False


def _runs(entries: list[dict]) -> list[dict]:
    grouped: dict[str, dict] = {}
    for entry in entries:
        name = entry["folder"]
        run = grouped.get(name)
        if run is None:
            folder = Path(entry["folder_path"])
            run = grouped[name] = {
                "id": name,
                "kind": entry["kind"],
                "kind_label": entry["kind_label"],
                "name": name,
                "folder_path": str(folder),
                "mtime": _run_date(folder),
                "count": 0,
                "zip": bool(_zip_path(folder)),
            }
        run["count"] += 1
    return sorted(grouped.values(), key=lambda run: (run["mtime"], run["name"]), reverse=True)


def list_history(offset: int = 0, limit: int = 80, query: str = "", kind: str = "all") -> dict:
    """Return a page of output images plus run and summary information."""
    try:
        offset = max(0, int(offset))
    except (TypeError, ValueError):
        offset = 0
    try:
        limit = max(1, min(400, int(limit)))
    except (TypeError, ValueError):
        limit = 80
    query = str(query or "").strip()
    kind = kind if kind in KINDS else "all"

    entries = _all_entries()
    counts = {name: 0 for name in KINDS}
    total_bytes = 0
    last = 0.0
    for entry in entries:
        counts[entry["kind"]] = counts.get(entry["kind"], 0) + 1
        total_bytes += int(entry.get("bytes") or 0)
        last = max(last, float(entry.get("mtime") or 0))

    filtered = [
        entry for entry in entries
        if (kind == "all" or entry["kind"] == kind) and _matches(entry, query)
    ]
    page = filtered[offset:offset + limit]
    for entry in page:
        info = image_info(entry["path"])
        if info:
            entry.update(info)
        entry["thumb"] = _thumb(Path(entry["path"]), entry["kind"])
    public = []
    for entry in page:
        clean = dict(entry)
        clean.pop("path", None)
        clean.pop("folder_path", None)
        public.append(clean)

    runs = _runs(filtered)
    for run in runs:
        run.pop("folder_path", None)

    return {
        "ok": True,
        "items": public,
        "runs": runs,
        "stats": {
            "total": len(entries),
            "wd": counts.get("wd", 0),
            "pixai": counts.get("pixai", 0),
            "caption": counts.get("caption", 0),
            "ground": counts.get("ground", 0),
            "clothes": counts.get("clothes", 0),
            "upscale": counts.get("upscale", 0),
            "runs": len(runs),
            "bytes": total_bytes,
            "last": last,
        },
        "total": len(filtered),
        "offset": offset,
        "limit": limit,
        "has_more": offset + len(page) < len(filtered),
    }


def find(item_id: str) -> dict | None:
    item_id = str(item_id or "")
    if not item_id:
        return None
    for entry in _all_entries():
        if entry["id"] == item_id:
            return entry
    return None


def preview(item_id: str) -> dict:
    entry = find(item_id)
    if not entry:
        return {"ok": False, "error": "That history image is gone."}
    path = Path(entry["path"])
    if not path.is_file():
        return {"ok": False, "error": "That history image is gone."}
    try:
        url = preview_url(str(path))
    except Exception:
        return {"ok": False, "error": "Could not open that image."}
    info = image_info(str(path))
    if info:
        entry.update(info)
    entry.update({"id": item_id, "path": None, "thumb": ""})
    return {"ok": True, "url": url, **entry}


def folder_path(key: str) -> Path | None:
    key = str(key or "")
    if not key:
        return None
    root = outputs_dir()
    if not root.is_dir():
        return None
    for folder in root.iterdir():
        if folder.is_dir() and folder.name == key and folder.name.lower().startswith(RUN_PREFIXES):
            return folder
    return None


def file_for(item_id: str, what: str = "image") -> dict:
    entry = find(item_id)
    if not entry:
        return {"ok": False, "error": "That history image is gone."}
    if what == "zip":
        target = _make_zip(Path(entry["folder_path"]))
        if not target:
            return {"ok": False, "error": "Could not build a zip for that run."}
        return {"ok": True, "path": str(target), "name": target.name}
    target = Path(entry["path"])
    if not target.is_file():
        return {"ok": False, "error": "That history image is gone."}
    return {"ok": True, "path": str(target), "name": target.name}
