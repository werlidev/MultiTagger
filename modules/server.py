"""HTTP server so the desktop UI can also be opened in a browser or on a phone.

The desktop window keeps using pywebview's js_api.  When this server is on, the
same page talks to the very same ``DesktopApi`` object over JSON instead.

Uvicorn owns the socket and the event loop.  Uploads are streamed straight to
disk instead of being assembled in memory, and API work that can block runs in
a worker thread so one long ingest does not stall the other requests.
"""

from __future__ import annotations

import json
import logging
import mimetypes
import os
import re
import socket
import threading
import time
import urllib.parse
import uuid
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import ClientDisconnect

from modules.paths import imports_dir, resource_dir

MAX_UPLOAD = 512 * 1024 * 1024
MAX_JSON = 8 * 1024 * 1024
PAGES = {"tag", "pixai", "caption", "ground", "clothes", "upscale", "comfy", "meta"}
ALLOWED_METHODS = {
    "get_state",
    "set_preference",
    "get_font",
    "clear_font",
    "get_wallpaper",
    "clear_wallpaper",
    "add_urls",
    "preview",
    "history_list",
    "history_save",
    "history_open_folder",
    "history_rate",
    "comfy_detail",
    "comfy_json",
    "remove_item",
    "clear_gallery",
    "start_tag",
    "start_pixai",
    "start_caption",
    "start_ground",
    "start_clothes",
    "start_upscale",
    "resend_upscale",
    "upscale_preview",
    "ground_caption",
    "clothes_render",
    "stop",
    "create_prompt",
    "open_folder",
    "open_url",
    "open_source",
    "refresh_gpu",
    "server_info",
}
EXTRA_TYPES = {
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".ico": "image/x-icon",
    ".svg": "image/svg+xml",
}
NO_STORE = {"Cache-Control": "no-store"}
log = logging.getLogger("multitagger.server")


def lan_ip() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
        finally:
            sock.close()
    except OSError:
        return "127.0.0.1"


def _json(payload, status: int = 200) -> JSONResponse:
    return JSONResponse(payload, status_code=status, headers=NO_STORE)


def _error(message: str, status: int = 400) -> JSONResponse:
    return _json({"ok": False, "error": message}, status)


def _content_type(path: Path) -> str:
    return EXTRA_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(str(path))[0] or "application/octet-stream"


def _safe_filename(filename: str) -> str:
    name = re.sub(r"[^\w.\- ]+", "_", filename or "upload", flags=re.UNICODE).strip(" .") or "upload"
    if len(name) > 120:
        stem, suffix = os.path.splitext(name)
        name = stem[:100] + suffix
    return name


def _attachment(name: str) -> str:
    cleaned = "".join(ch for ch in (name or "download") if ch.isascii() and ch not in '"\r\n')
    return f'attachment; filename="{cleaned or "download"}"'


def _index_html(ui_dir: Path) -> HTMLResponse:
    target = ui_dir / "index.html"
    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        return _error(str(exc), 500)
    if 'name="multi-tagger-web"' not in text:
        text = text.replace("</head>", '<meta name="multi-tagger-web" content="1"></head>', 1)
    return HTMLResponse(text, headers=NO_STORE)


async def _save_upload(request: Request, filename: str) -> Path:
    folder = imports_dir() / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / uuid.uuid4().hex[:10] / _safe_filename(filename)
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        declared = int(request.headers.get("content-length") or 0)
    except (TypeError, ValueError):
        declared = 0
    if declared > MAX_UPLOAD:
        raise HTTPException(400, "That file is larger than 512 MB.")
    total = 0
    try:
        with destination.open("wb") as handle:
            async for chunk in request.stream():
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_UPLOAD:
                    raise HTTPException(400, "That file is larger than 512 MB.")
                handle.write(chunk)
        if total == 0:
            raise HTTPException(400, "The upload was empty.")
    except ClientDisconnect:
        try:
            destination.unlink()
        except OSError:
            pass
        raise HTTPException(400, "The upload was interrupted.")
    except BaseException:
        try:
            destination.unlink()
        except OSError:
            pass
        raise
    return destination


async def _call(method, *args):
    try:
        return await run_in_threadpool(method, *args)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


def create_app(api, ui_dir: Path) -> FastAPI:
    root = Path(ui_dir).resolve()
    app = FastAPI(title="MultiTagger", docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_request: Request, exc: StarletteHTTPException):
        return _error(str(exc.detail), exc.status_code)

    @app.exception_handler(Exception)
    async def _unhandled(_request: Request, exc: Exception):
        log.warning("Unhandled request error", exc_info=exc)
        return _error(str(exc) or "The server hit an error.", 500)

    @app.get("/", include_in_schema=False)
    @app.get("/index.html", include_in_schema=False)
    async def index():
        return _index_html(root)

    @app.get("/api/ping")
    async def ping():
        return _json({"ok": True, "app": "MultiTagger", "api": True})

    @app.get("/api/state")
    async def state():
        return _json(await _call(api.get_state))

    @app.get("/api/progress")
    async def progress(since: str = "0"):
        try:
            value = int(since)
        except (TypeError, ValueError):
            value = 0
        return _json(await _call(api.drain_events, value))

    @app.get("/api/zip")
    async def zip_page(page: str = "tag"):
        target = Path(await _call(api.zip_path, page) or "")
        if not target.is_file():
            raise HTTPException(404, "Run START first. The zip is created with the tags.")
        return FileResponse(target, media_type="application/zip", filename=target.name, headers=NO_STORE)

    @app.get("/api/history-file")
    async def history_file(id: str = "", what: str = "image"):
        payload = await _call(api.history_file, id, what)
        if not payload.get("ok"):
            raise HTTPException(404, payload.get("error") or "That history file is gone.")
        target = Path(payload.get("path") or "")
        if not target.is_file():
            raise HTTPException(404, "That history file is gone.")
        media = "application/zip" if what == "zip" else _content_type(target)
        return FileResponse(target, media_type=media, filename=payload.get("name") or target.name, headers=NO_STORE)

    @app.get("/api/comfy-file")
    async def comfy_file(page: str = "comfy", id: str = "", which: str = "workflow"):
        payload = await _call(api.comfy_json, page, id, which)
        if not payload.get("ok"):
            raise HTTPException(404, payload.get("error") or "That file has no metadata.")
        body = str(payload.get("text") or "").encode("utf-8")
        return Response(
            body,
            media_type="application/json; charset=utf-8",
            headers={**NO_STORE, "Content-Disposition": _attachment(str(payload.get("name") or "workflow.json"))},
        )

    @app.post("/api/upload")
    async def upload(request: Request, page: str = "tag"):
        if page not in PAGES:
            raise HTTPException(400, "That page is not available.")
        filename = urllib.parse.unquote(request.headers.get("X-Filename") or "upload")
        destination = await _save_upload(request, filename)
        try:
            payload = await run_in_threadpool(api._ingest, page, [str(destination)])
        except BaseException:
            try:
                destination.unlink()
            except OSError:
                pass
            raise
        if not payload.get("items"):
            try:
                destination.unlink()
                destination.parent.rmdir()
            except OSError:
                pass
        return _json(payload)

    @app.post("/api/font")
    async def font(request: Request):
        filename = urllib.parse.unquote(request.headers.get("X-Filename") or "font.ttf")
        destination = await _save_upload(request, filename)
        try:
            payload = await run_in_threadpool(api._install_font, str(destination))
        finally:
            try:
                destination.unlink()
            except OSError:
                pass
        return _json(payload)

    @app.post("/api/wallpaper")
    async def wallpaper(request: Request):
        filename = urllib.parse.unquote(request.headers.get("X-Filename") or "wallpaper.jpg")
        destination = await _save_upload(request, filename)
        try:
            payload = await run_in_threadpool(api._install_wallpaper, str(destination))
        finally:
            try:
                destination.unlink()
            except OSError:
                pass
        return _json(payload)

    @app.post("/api/{name}")
    async def action(name: str, request: Request):
        if name not in ALLOWED_METHODS:
            raise HTTPException(403, "That action is not available from the browser.")
        method = getattr(api, name, None)
        if not callable(method):
            raise HTTPException(404, "That action is not available.")
        try:
            declared = int(request.headers.get("content-length") or 0)
        except (TypeError, ValueError):
            declared = 0
        if declared > MAX_JSON:
            raise HTTPException(400, "The request is too large.")
        body = await request.body()
        if len(body) > MAX_JSON:
            raise HTTPException(400, "The request is too large.")
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(400, "The request was not valid JSON.")
        args = payload.get("args") if isinstance(payload, dict) else None
        if not isinstance(args, list):
            args = []
        return _json(await _call(method, *args))

    @app.options("/{path:path}", include_in_schema=False)
    async def options(path: str):
        return Response(status_code=204, headers={"Allow": "GET, POST, OPTIONS"})

    @app.get("/{path:path}", include_in_schema=False)
    async def static(path: str):
        try:
            target = (root / path.lstrip("/")).resolve()
        except OSError:
            raise HTTPException(404, "Not found.")
        if not target.is_relative_to(root):
            raise HTTPException(404, "Not found.")
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            raise HTTPException(404, "Not found.")
        if target.name == "index.html":
            return _index_html(target.parent)
        return FileResponse(target, media_type=_content_type(target), headers=NO_STORE)

    return app


class ApiServer:
    def __init__(self, api, port: int = 8765, host: str = "0.0.0.0", ui_dir: Path | None = None):
        self.api = api
        self.port = int(port)
        self.host = host
        self.ui_dir = Path(ui_dir) if ui_dir else resource_dir() / "desktop_ui"
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self._socket: socket.socket | None = None
        self._app: FastAPI | None = None
        self.error = ""
        self._lock = threading.Lock()

    def _application(self) -> FastAPI:
        if self._app is None:
            self._app = create_app(self.api, self.ui_dir)
        return self._app

    def start(self) -> bool:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return True
            self.error = ""
            listener = None
            last_error = None
            for _attempt in range(12):
                candidate = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                try:
                    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                        candidate.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                    else:
                        candidate.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    candidate.bind((self.host, self.port))
                    candidate.listen(2048)
                    candidate.setblocking(False)
                    listener = candidate
                    break
                except OSError as exc:
                    candidate.close()
                    last_error = exc
                    if exc.errno not in {98, 10048}:
                        break
                    time.sleep(0.05)
            if listener is None:
                self.error = str(last_error)
                return False
            try:
                config = uvicorn.Config(
                    self._application(),
                    host=self.host,
                    port=self.port,
                    log_config=None,
                    log_level="warning",
                    access_log=False,
                    lifespan="off",
                    loop="asyncio",
                    http="h11",
                    ws="none",
                    server_header=False,
                    timeout_keep_alive=15,
                    timeout_graceful_shutdown=3,
                )
                config.load()
            except Exception as exc:
                listener.close()
                self.error = str(exc)
                return False
            server = uvicorn.Server(config)
            thread = threading.Thread(
                target=server.run,
                kwargs={"sockets": [listener]},
                name="multitagger-http",
                daemon=True,
            )
            self._socket = listener
            self._server = server
            self._thread = thread
            thread.start()
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline and not server.started and thread.is_alive():
                time.sleep(0.02)
            if not server.started:
                server.should_exit = True
                thread.join(timeout=2)
                try:
                    listener.close()
                except OSError:
                    pass
                self._server = None
                self._thread = None
                self._socket = None
                self.error = self.error or "The server did not start."
                return False
            return True

    def stop(self, wait: bool = True) -> None:
        with self._lock:
            server, self._server = self._server, None
            thread, self._thread = self._thread, None
            listener, self._socket = self._socket, None
        if server is not None:
            server.should_exit = True
        if wait and thread is not None:
            thread.join(timeout=4)
            if thread.is_alive() and server is not None:
                server.force_exit = True
                thread.join(timeout=1.5)
        if wait and listener is not None:
            try:
                listener.close()
            except OSError:
                pass

    def info(self) -> dict:
        running = bool(self._thread is not None and self._thread.is_alive())
        urls = []
        if running:
            urls = [f"http://localhost:{self.port}", f"http://{lan_ip()}:{self.port}"]
        return {
            "running": running,
            "port": self.port,
            "host": self.host,
            "urls": urls,
            "error": self.error,
        }
