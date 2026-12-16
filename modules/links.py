"""Download image links into imports/links. Used by the Link dialog and Paste."""

from __future__ import annotations

import io
import os
import re
import urllib.parse
from pathlib import Path

import requests
from PIL import Image

from modules.paths import imports_dir

URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
MAX_BYTES = 80 * 1024 * 1024
MAX_PIXELS = 120_000_000
MAX_LINKS = 20
FORMAT_EXT = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
    "GIF": ".gif",
    "BMP": ".bmp",
    "TIFF": ".tiff",
    "AVIF": ".avif",
}
MIME_EXT = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/bmp": ".bmp",
    "image/tiff": ".tiff",
    "image/avif": ".avif",
}
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36 MultiTagger/1.0"
    ),
    "Accept": "image/avif,image/webp,image/*,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Sec-Fetch-Dest": "image",
    "Sec-Fetch-Mode": "no-cors",
    "Sec-Fetch-Site": "cross-site",
}
# Several image boards answer a hotlink request with their HTML page unless a
# referer from the site itself is sent.  Gelbooru is the usual example.
REFERERS = (
    ("gelbooru.com", "https://gelbooru.com/"),
    ("rule34.xxx", "https://rule34.xxx/"),
    ("safebooru.org", "https://safebooru.org/"),
    ("danbooru.donmai.us", "https://danbooru.donmai.us/"),
    ("donmai.us", "https://danbooru.donmai.us/"),
    ("konachan.com", "https://konachan.com/"),
    ("konachan.net", "https://konachan.net/"),
    ("yande.re", "https://yande.re/"),
    ("e621.net", "https://e621.net/"),
    ("e926.net", "https://e926.net/"),
    ("sankakucomplex.com", "https://www.sankakucomplex.com/"),
    ("pximg.net", "https://www.pixiv.net/"),
    ("pixiv.net", "https://www.pixiv.net/"),
    ("twimg.com", "https://x.com/"),
    ("x.com", "https://x.com/"),
    ("twitter.com", "https://x.com/"),
)


def _headers(url: str) -> dict[str, str]:
    headers = dict(HEADERS)
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    referer = ""
    for suffix, candidate in REFERERS:
        if host == suffix or host.endswith("." + suffix):
            referer = candidate
            break
    if not referer and host:
        parts = host.split(".")
        if len(parts) >= 2:
            referer = f"https://{'.'.join(parts[-2:])}/"
    if referer:
        headers["Referer"] = referer
    return headers


def extract_urls(text: str) -> list[str]:
    found: list[str] = []
    for match in URL_RE.findall(text or ""):
        url = match.rstrip(".,;:!?)]}\"'")
        if url and url not in found:
            found.append(url)
    return found


def _short(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    text = f"{parts.netloc}{parts.path}"
    return text if len(text) <= 64 else text[:61] + "…"


def _filename(url: str, response: requests.Response, content_type: str) -> str:
    disposition = response.headers.get("Content-Disposition", "")
    match = re.search(r"filename\*?=(?:UTF-8''|\")?([^\";]+)", disposition, re.IGNORECASE)
    if match:
        name = urllib.parse.unquote(match.group(1).strip().strip('"'))
    else:
        name = Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path)).name
    name = re.sub(r"[^A-Za-z0-9._ -]+", "_", name).strip(" .")
    if not name:
        name = "image" + MIME_EXT.get(content_type, "")
    return name[:96]


def _unique(folder: Path, name: str) -> Path:
    stem, extension = os.path.splitext(name)
    candidate = folder / name
    index = 2
    while candidate.exists():
        candidate = folder / f"{stem}-{index}{extension}"
        index += 1
    return candidate


def download(url: str) -> str:
    """Fetch one link, validate it is an image, and keep the original bytes."""
    with requests.get(url, headers=_headers(url), stream=True, timeout=(10, 45), allow_redirects=True) as response:
        response.raise_for_status()
        declared = response.headers.get("Content-Length")
        if declared:
            try:
                declared_size = int(declared)
            except ValueError:
                declared_size = 0
            if declared_size > MAX_BYTES:
                raise ValueError("larger than 80 MB")
        data = bytearray()
        for chunk in response.iter_content(65536):
            if not chunk:
                continue
            data.extend(chunk)
            if len(data) > MAX_BYTES:
                raise ValueError("larger than 80 MB")
        content_type = (response.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        name = _filename(url, response, content_type)

    head = bytes(data[:512]).lstrip().lower()
    if content_type in {"text/html", "application/xhtml+xml"} or head.startswith((b"<!doctype html", b"<html")):
        raise ValueError("the site returned a web page instead of an image (hotlink protection)")

    try:
        with Image.open(io.BytesIO(data)) as probe:
            width, height = probe.size
            image_format = (probe.format or "").upper()
            probe.verify()
    except Exception as exc:
        raise ValueError("that link is not a readable image") from exc
    if width * height > MAX_PIXELS:
        raise ValueError("the image is too large to open")

    extension = FORMAT_EXT.get(image_format) or MIME_EXT.get(content_type) or Path(name).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".avif"}:
        extension = ".img"
    stem = Path(name).stem or "image"
    folder = imports_dir() / "links"
    folder.mkdir(parents=True, exist_ok=True)
    destination = _unique(folder, f"{stem}{extension}")
    destination.write_bytes(bytes(data))
    return str(destination)


def download_urls_with_sources(urls: list[str], limit: int = MAX_LINKS) -> tuple[list[dict], list[str]]:
    items: list[dict] = []
    warnings: list[str] = []
    for url in urls[:limit]:
        try:
            items.append({"path": download(url), "source": url})
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "?"
            warnings.append(f"{_short(url)}: the server returned {status}.")
        except requests.Timeout:
            warnings.append(f"{_short(url)}: the download timed out.")
        except requests.RequestException:
            warnings.append(f"{_short(url)}: could not download the image.")
        except ValueError as exc:
            warnings.append(f"{_short(url)}: {str(exc).rstrip('.')}.")
        except OSError as exc:
            warnings.append(f"{_short(url)}: could not save the image ({exc}).")
    if len(urls) > limit:
        warnings.append(f"Only the first {limit} links are used.")
    return items, warnings


def download_urls(urls: list[str], limit: int = MAX_LINKS) -> tuple[list[str], list[str]]:
    items, warnings = download_urls_with_sources(urls, limit)
    return [item["path"] for item in items], warnings
