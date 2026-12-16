from __future__ import annotations

import base64
import ctypes
import hashlib
import json
import logging
import os
import platform
import re
import shutil
import sys
import threading
import traceback
import uuid
import webbrowser
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
	sys.path.insert(0, str(ROOT))
VENDOR = ROOT / "vendor"
if str(VENDOR) not in sys.path:
	sys.path.insert(0, str(VENDOR))

from modules.gallery import (
	MAX_ITEMS,
	clipboard_text,
	expand_paths,
	image_info,
	paste_clipboard,
	preview_url,
	safe_name,
	thumbnail,
)
from modules.links import download_urls_with_sources, extract_urls
from modules.paths import (
	app_dir,
	fonts_dir,
	imports_dir,
	legacy_settings_dir,
	logs_dir,
	migrate_legacy_settings,
	models_dir,
	outputs_dir,
	preferences_file,
	resource_dir,
	settings_dir,
	wallpapers_dir,
)
from modules.caption_prompts import CAPTION_PROMPTS, DEFAULT_CAPTION_PROMPT
from modules.prompts import STYLES
from modules.runtime import cancel, probe, provider_status, quick_info, reset_cancel
from modules.server import ApiServer, lan_ip
from modules import captioner, comfy, grounding, history, pixai_engine, prompts, segmentation, upscale, wd

APP_NAME = "MultiTagger"
SINGLETON = "Local\\MultiTagger.Singleton"
SHOW_EVENT = "Local\\MultiTagger.Show"
PAGE_IDS = ("pixai", "tag", "caption", "ground", "clothes", "upscale", "meta", "history", "settings")
COLORS = (
	"violet-red",
	"gold",
	"brick-red",
	"plum",
	"orchid",
	"mint-dark",
	"purple",
	"indigo",
	"crimson",
	"blue",
	"teal",
	"pink",
	"amber",
	"slate",
	"emerald",
	"cyan",
	"coral",
	"rose",
	"coffee",
	"graphite",
	"custom",
)
THEMES = ("light", "dark", "system")
MOTIONS = (
	"full",
	"reduced",
	"system",
	"rise",
	"slide",
	"pop",
	"blur",
	"zoom",
	"flip",
	"swing",
	"fade",
	"drift",
)
TAB_LAYOUTS = ("vertical", "horizontal")
WALLPAPER_FITS = ("cover", "contain", "stretch", "tile", "center")
WALLPAPER_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".avif"}
WALLPAPER_TYPES = (
	"Images (*.jpg;*.jpeg;*.png;*.webp;*.bmp;*.gif;*.avif)",
	"All files (*.*)",
)
WALLPAPER_MIME = {
	".jpg": "image/jpeg",
	".jpeg": "image/jpeg",
	".png": "image/png",
	".webp": "image/webp",
	".bmp": "image/bmp",
	".gif": "image/gif",
	".avif": "image/avif",
}
MAX_WALLPAPER_BYTES = 60 * 1024 * 1024
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
CANVAS = {
	"violet-red": ("#fbf3f8", "#1d1219"),
	"gold": ("#fbf8ef", "#1d1911"),
	"brick-red": ("#fbf4f3", "#1e1413"),
	"plum": ("#f9f4f9", "#1b141b"),
	"orchid": ("#faf4fa", "#1c131c"),
	"mint-dark": ("#f2f7f4", "#111c17"),
	"purple": ("#f7f4fb", "#16121f"),
	"indigo": ("#f4f5fb", "#141622"),
	"crimson": ("#fbf4f6", "#1c1216"),
	"blue": ("#f3f6fb", "#121820"),
	"teal": ("#f5f6f3", "#19201d"),
	"pink": ("#fbf4f8", "#1c1218"),
	"amber": ("#fbf7f1", "#1c1712"),
	"slate": ("#f4f5f6", "#15181c"),
	"emerald": ("#f2f8f5", "#0f1c17"),
	"cyan": ("#f1f7f9", "#0f1a1e"),
	"coral": ("#fcf5f3", "#1e1513"),
	"rose": ("#fcf3f6", "#1e1217"),
	"coffee": ("#faf6f2", "#1c1612"),
	"graphite": ("#f5f6f7", "#15181b"),
	"custom": ("#f7f4fb", "#16121f"),
}
MEDIA_TYPES = (
	"Images and video (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.gif;*.tif;*.tiff;*.avif;*.mp4;*.webm;*.mov;*.mkv;*.avi)",
	"All files (*.*)",
)
ACCOUNT_LINKS = {
	"huggingface": "https://huggingface.co/Werli",
	"github": "https://github.com/Werlidev",
}
WINDOW_MIN_WIDTH = 960
WINDOW_MIN_HEIGHT = 680
FONT_TYPES = ("Font files (*.ttf;*.otf;*.woff;*.woff2)", "All files (*.*)")
FONT_EXTS = {".ttf", ".otf", ".woff", ".woff2"}
FONT_MIME = {".ttf": "font/ttf", ".otf": "font/otf", ".woff": "font/woff", ".woff2": "font/woff2"}
MAX_FONT_BYTES = 32 * 1024 * 1024
log = logging.getLogger("multitagger")
	

def configure_logging() -> None:
	migrate_legacy_settings()
	base = logs_dir()
	handlers = [logging.FileHandler(base / "app.log", encoding="utf-8")]
	if sys.stderr is not None:
		handlers.append(logging.StreamHandler())
	logging.basicConfig(
		level=logging.INFO,
		format="%(asctime)s %(levelname)s %(name)s: %(message)s",
		handlers=handlers,
	)


def attach_console() -> bool:
	"""A windowed exe has no stdout. Borrow the parent console for --check."""
	if sys.stdout is not None:
		return True
	if not getattr(sys, "frozen", False):
		return False
	try:
		if not ctypes.windll.kernel32.AttachConsole(-1):
			return False
		sys.stdout = open("CONOUT$", "w", encoding="utf-8", buffering=1)  # noqa: SIM115
		sys.stderr = open("CONOUT$", "w", encoding="utf-8", buffering=1)  # noqa: SIM115
		return True
	except OSError:
		return False


BANNER_LINES = (
	" __  __ _    _ _   _______ _____ _______       _____  _____ ______ _____",
	"|  \\/  | |  | | | |__   __|_   _|__   __|/\\   / ____|/ ____|  ____|  __ \\",
	"| \\  / | |  | | |    | |    | |    | |  /  \\ | |  __| |  __| |__  | |__) |",
	"| |\\/| | |  | | |    | |    | |    | | / /\\ \\| | |_ | | |_ |  __| |  _  /",
	"| |  | | |__| | |____| |   _| |_   | |/ ____ \\ |__| | |__| | |____| | \\ \\",
	"|_|  |_|\\____/|______|_|  |_____|  |_/_/    \\_\\_____|\\_____|______|_|  \\_\\",
)

ANSI_RESET = "\x1b[0m"
ANSI_BANNER = "\x1b[1;96m"
ANSI_SUBTITLE = "\x1b[1;95m"
ANSI_DIM = "\x1b[2m"
ANSI_KEY = "\x1b[36m"
ANSI_HEADING = "\x1b[1;36m"


def _ansi_console(stream) -> bool:
	"""Turn on ANSI colors for this console, and skip them when redirected."""
	if not hasattr(stream, "isatty") or not stream.isatty():
		return False
	if os.name != "nt":
		return True
	try:
		kernel32 = ctypes.windll.kernel32
		handle = kernel32.GetStdHandle(-11)
		mode = ctypes.c_uint32()
		if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
			return False
		return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))
	except Exception:
		return False


def _arg_value(args, name: str) -> str:
	"""Read --name value or --name=value from the command line."""
	for index, item in enumerate(args):
		if item == name and index + 1 < len(args):
			return args[index + 1]
		if item.startswith(name + "="):
			return item.split("=", 1)[1]
	return ""


def wants_browser(args, api) -> bool:
	"""Browser mode: explicit flag, or the saved preference, unless --window wins."""
	if "--window" in args or "--app" in args:
		return False
	if any(flag in args for flag in ("--browser", "--web", "--no-window", "--serve", "--headless", "--no-browser")):
		return True
	return bool(api._preferences.get("browser_only"))


def _say(message: str = "") -> None:
	if sys.stdout is not None:
		print(message, flush=True)


def _run_browser(api: "DesktopApi", args) -> int:
	"""Serve the UI on localhost for a browser, opening one unless told not to. No WebView2."""
	attach_console()
	port = 0
	raw_port = _arg_value(args, "--port")
	if raw_port:
		try:
			port = int(raw_port)
		except ValueError:
			port = 0
	if not 1024 <= port <= 65535:
		port = int(api._preferences.get("server_port") or 8765)
	api.set_preference("server", True)
	api.set_preference("server_port", port)
	info = api._apply_server()
	if not info.get("running"):
		message = f"Could not start the local server on port {port}."
		if info.get("error"):
			message += f" {info['error']}"
		_say(message)
		log.error(message)
		return 1
	url = f"http://localhost:{port}"
	quiet = any(flag in args for flag in ("--serve", "--headless", "--no-browser"))
	open_browser = bool(api._preferences.get("open_browser", True)) and not quiet
	_say("")
	_say(f"  MultiTagger is running in the browser at {url}" if open_browser else f"  MultiTagger is serving at {url}")
	if info.get("host") == "0.0.0.0":
		_say(f"  Local network: http://{lan_ip()}:{port}")
	_say("  Close this window or press Ctrl+C to stop it." if open_browser else "  Open that address in your browser. Press Ctrl+C to stop the server.")
	if open_browser:
		try:
			webbrowser.open(url)
		except Exception:
			log.debug("Could not open the browser", exc_info=True)
	api._start_probe()
	stop = threading.Event()
	try:
		stop.wait()
	except KeyboardInterrupt:
		_say("\n  Stopping the server.")
	finally:
		if api._server is not None:
			api._server.stop()
			api._server = None
	return 0


def show_startup_banner() -> None:
	"""Print the MultiTagger wordmark and a small About this PC summary."""
	stream = sys.stdout
	if stream is None:
		return
	try:
		info = quick_info()
	except Exception:
		log.debug("Could not collect the startup summary", exc_info=True)
		info = {}
	color = _ansi_console(stream)
	reset = ANSI_RESET if color else ""
	dim = ANSI_DIM if color else ""
	key = ANSI_KEY if color else ""
	heading = ANSI_HEADING if color else ""
	banner = ANSI_BANNER if color else ""
	subtitle = ANSI_SUBTITLE if color else ""
	used = info.get("vram_used")
	total = info.get("vram_total")
	has_vram = isinstance(used, int) and isinstance(total, int) and total > 0
	ram = info.get("ram_gb")
	rows = [
		("OS", info.get("os") or f"{platform.system()} {platform.release()}".strip()),
		("Python", info.get("python") or sys.version.split()[0]),
		("CPU", info.get("cpu") or "n/a"),
		("RAM", f"{ram} GB" if ram else "n/a"),
		("GPU", info.get("name") or "Not detected"),
		("VRAM", f"{used} / {total} MB" if has_vram else "n/a"),
		("Driver", info.get("driver") or "n/a"),
		("CUDA", info.get("cuda_version") or "Not available"),
		("App", str(app_dir())),
		("Models", str(models_dir())),
		("Outputs", str(outputs_dir())),
	]
	width = max(len(line.rstrip()) for line in BANNER_LINES)
	rule = "-" * width
	lines = ["", f"{banner}" + "\n".join("  " + line.rstrip() for line in BANNER_LINES) + reset, ""]
	lines.append("")
	lines.append(f"  {dim}Tag it. Caption it. Keep it. Locally.{reset}")
	lines.append("")
	lines.append(f"  {heading}SYSTEM{reset}")
	lines.append(f"  {dim}{rule}{reset}")
	for label, value in rows:
		lines.append(f"    {key}{label:<8}{reset}  {value}")
	lines.append(f"  {dim}{rule}{reset}")
	lines.append("")
	try:
		stream.write("\n".join(lines) + "\n")
		stream.flush()
	except Exception:
		log.debug("Could not write the startup banner", exc_info=True)


def _kernel32():
	kernel = ctypes.WinDLL("kernel32", use_last_error=True)
	kernel.CreateMutexW.restype = ctypes.c_void_p
	kernel.CreateEventW.restype = ctypes.c_void_p
	kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
	kernel.SetEvent.argtypes = [ctypes.c_void_p]
	kernel.CloseHandle.argtypes = [ctypes.c_void_p]
	return kernel


def _window_api():
	from ctypes import wintypes

	user32 = ctypes.WinDLL("user32", use_last_error=True)
	user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
	user32.FindWindowW.restype = ctypes.c_void_p
	user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
	user32.GetWindowRect.restype = ctypes.c_bool
	user32.SetWindowPos.argtypes = [
		ctypes.c_void_p,
		ctypes.c_void_p,
		ctypes.c_int,
		ctypes.c_int,
		ctypes.c_int,
		ctypes.c_int,
		ctypes.c_uint,
	]
	user32.SetWindowPos.restype = ctypes.c_bool
	return user32, wintypes


def acquire_singleton():
	kernel = _kernel32()
	ctypes.set_last_error(0)
	handle = kernel.CreateMutexW(None, False, SINGLETON)
	return handle, ctypes.get_last_error() == 183


def signal_running_instance() -> None:
	kernel = _kernel32()
	event = kernel.CreateEventW(None, False, False, SHOW_EVENT)
	if event:
		kernel.SetEvent(event)
		kernel.CloseHandle(event)


class DesktopApi:
	def __init__(self) -> None:
		self._window = None
		self._maximized = False
		self._lock = threading.RLock()
		self._busy = False
		self._probing = False
		self._quitting = False
		self._items = {"tag": {}, "pixai": {}, "caption": {}, "ground": {}, "clothes": {}, "upscale": {}, "comfy": {}, "meta": {}}
		self._order = {"tag": [], "pixai": [], "caption": [], "ground": [], "clothes": [], "upscale": [], "comfy": [], "meta": []}
		self._meta = {}
		self._last_zip = {"tag": "", "pixai": "", "caption": "", "ground": "", "clothes": "", "upscale": ""}
		self._last_output = {"tag": "", "pixai": "", "caption": "", "ground": "", "clothes": "", "upscale": ""}
		self._events = deque(maxlen=400)
		self._event_id = 0
		self._event_lock = threading.Lock()
		self._server: ApiServer | None = None
		self._save_timer = None
		self._save_timer_lock = threading.Lock()
		self._window_rect = {}
		migrate_legacy_settings()
		base = settings_dir()
		self._base_dir = base
		self._preferences_path = preferences_file()
		self._preferences = {
			"theme": "dark",
			"motion": "system",
			"color": "violet-red",
			"custom_color": "#c71585",
			"font": "",
			"font_name": "",
			"wd_model": wd.DEFAULT_WD,
			"wd_model2": "None",
			"wd_general": 0.35,
			"wd_character": 0.85,
			"wd_general_mcut": False,
			"wd_character_mcut": False,
			"wd_merge": False,
			"wd_prepend": "",
			"wd_append": "",
			"wd_style": "Creative",
			"wd_auto": False,
			"pixai_model": pixai_engine.DEFAULT_PIXAI,
			"pixai_general": 0.17,
			"pixai_character": 0.27,
			"pixai_style": "Creative",
			"pixai_auto": False,
			"caption_model": captioner.DEFAULT_MODEL,
			"caption_prompt": DEFAULT_CAPTION_PROMPT,
			"caption_request": "",
			"caption_temperature": 0.6,
			"caption_tokens": 768,
			"ground_quantize": "auto",
			"ground_edge": 1024,
			"ground_tokens": 1024,
			"ground_recaption": False,
			"ground_boxes": True,
			"ground_labels": True,
			"clothes_model": segmentation.DEFAULT_MODEL,
			"clothes_selection": {},
			"clothes_background": "transparent",
			"clothes_edge": segmentation.DEFAULT_EDGE,
			"upscale_model": "kandinsky-imagesr-2.0-q8",
			"upscale_scale": 2,
			"upscale_creativity": 4,
			"upscale_overlap": upscale.DEFAULT_OVERLAP,
			"upscale_tile_batch": 1,
			"upscale_polish": upscale.DEFAULT_POLISH,
			"upscale_quality": upscale.DEFAULT_QUALITY,
			"upscale_max_side": upscale.DEFAULT_MAX_SIDE,
			"upscale_format": upscale.DEFAULT_FORMAT,
			"upscale_compare": True,
			"upscale_view": "studio",
			"tab_layout": "vertical",
			"tab_order": list(PAGE_IDS),
			"tab_order_version": 1,
			"default_tab": "pixai",
			"right_tabs": [],
			"left_hidden": False,
			"right_hidden": False,
			"tabbar_hidden": False,
			"sidebars_hidden": False,
			"layout_editing": True,
			"panel_layout": {},
			"panel_defaults_version": 4,
			"tips": True,
			"server": False,
			"server_port": 8765,
			"browser_only": False,
			"open_browser": True,
			"window_width": 1180,
			"window_height": 820,
			"window_x": None,
			"window_y": None,
			"window_maximized": False,
			"wallpaper": "",
			"wallpaper_name": "",
			"wallpaper_fit": "cover",
			"wallpaper_blur": 0,
			"wallpaper_dim": 20,
			"wallpaper_auto_color": False,
			"transparency": 0,
			"tab_transparency": 0,
		}
		self._load_preferences()

	def attach(self, window) -> None:
		self._window = window

	def _load_preferences(self) -> None:
		try:
			data = json.loads(self._preferences_path.read_text(encoding="utf-8"))
		except (OSError, json.JSONDecodeError, ValueError):
			return
		if not isinstance(data, dict):
			return
		legacy = legacy_settings_dir()

		def relocate(value):
			if not isinstance(value, str) or not value:
				return value
			try:
				relative = Path(value).resolve().relative_to(legacy.resolve())
			except (OSError, ValueError):
				return value
			candidate = self._base_dir / relative
			return str(candidate) if candidate.exists() else value

		if data.get("theme") in THEMES:
			self._preferences["theme"] = data["theme"]
		if data.get("motion") in MOTIONS:
			self._preferences["motion"] = data["motion"]
		if data.get("color") in COLORS:
			self._preferences["color"] = data["color"]
		font = relocate(data.get("font"))
		if isinstance(font, str) and font and not Path(font).is_file():
			candidate = fonts_dir() / Path(font).name
			if candidate.is_file():
				font = str(candidate)
		if isinstance(font, str) and Path(font).suffix.lower() in FONT_EXTS and Path(font).is_file():
			self._preferences["font"] = font
			saved_name = data.get("font_name")
			self._preferences["font_name"] = saved_name if isinstance(saved_name, str) and saved_name else Path(font).stem
		if data.get("wd_model") in wd.WD_IDS:
			self._preferences["wd_model"] = data["wd_model"]
		if data.get("wd_model2") in {"None", *wd.WD_IDS}:
			self._preferences["wd_model2"] = data["wd_model2"]
		if data.get("wd_style") in STYLES:
			self._preferences["wd_style"] = data["wd_style"]
		if data.get("pixai_style") in STYLES:
			self._preferences["pixai_style"] = data["pixai_style"]
		if data.get("pixai_model") in pixai_engine.PIXAI_IDS:
			self._preferences["pixai_model"] = data["pixai_model"]
		if data.get("caption_model") in captioner.MODEL_IDS:
			self._preferences["caption_model"] = data["caption_model"]
		if data.get("caption_prompt") in CAPTION_PROMPTS:
			self._preferences["caption_prompt"] = data["caption_prompt"]
		if isinstance(data.get("caption_request"), str):
			self._preferences["caption_request"] = data["caption_request"][:4000]
		try:
			temperature = float(data.get("caption_temperature"))
			if 0 <= temperature <= 2:
				self._preferences["caption_temperature"] = temperature
		except (TypeError, ValueError):
			pass
		try:
			tokens = int(float(data.get("caption_tokens")))
			if 64 <= tokens <= 4096:
				self._preferences["caption_tokens"] = tokens
		except (TypeError, ValueError):
			pass
		if data.get("ground_quantize") in grounding.MODES:
			self._preferences["ground_quantize"] = data["ground_quantize"]
		for key, low, high in (("ground_edge", 256, 1024), ("ground_tokens", 64, 2048)):
			try:
				number = int(float(data.get(key)))
			except (TypeError, ValueError):
				continue
			if low <= number <= high:
				self._preferences[key] = number
		for key in ("ground_recaption", "ground_boxes", "ground_labels"):
			if isinstance(data.get(key), bool):
				self._preferences[key] = data[key]
		if data.get("clothes_model") in segmentation.MODELS:
			self._preferences["clothes_model"] = data["clothes_model"]
		if data.get("clothes_background") in segmentation.BACKGROUNDS:
			self._preferences["clothes_background"] = data["clothes_background"]
		try:
			edge = int(float(data.get("clothes_edge")))
		except (TypeError, ValueError):
			edge = 0
		if segmentation.MIN_EDGE <= edge <= segmentation.MAX_EDGE:
			self._preferences["clothes_edge"] = edge
		selection = data.get("clothes_selection")
		if isinstance(selection, dict):
			clean_selection = {}
			for model_key, names in selection.items():
				spec = segmentation.MODELS.get(model_key) if isinstance(model_key, str) else None
				if spec is None or not isinstance(names, list):
					continue
				allowed = set(spec.categories)
				clean_selection[model_key] = [name for name in names if isinstance(name, str) and name in allowed]
			self._preferences["clothes_selection"] = clean_selection
		if data.get("upscale_model") in {"kandinsky-imagesr-2.0-q8"}:
			self._preferences["upscale_model"] = data["upscale_model"]
		if data.get("upscale_scale") in upscale.SCALES:
			self._preferences["upscale_scale"] = data["upscale_scale"]
		if data.get("upscale_creativity") in range(9):
			self._preferences["upscale_creativity"] = data["upscale_creativity"]
		for key, low, high in (
			("upscale_overlap", 0.0, 0.75),
			("upscale_polish", 0, 100),
			("upscale_quality", 50, 100),
			("upscale_max_side", 1024, upscale.MAX_OUTPUT_SIDE),
		):
			try:
				number = float(data.get(key))
			except (TypeError, ValueError):
				continue
			if low <= number <= high:
				self._preferences[key] = number
		if data.get("upscale_tile_batch") in {1}:
			self._preferences["upscale_tile_batch"] = data["upscale_tile_batch"]
		if data.get("upscale_format") in upscale.FORMATS:
			self._preferences["upscale_format"] = data["upscale_format"]
		if data.get("upscale_view") in {"studio", "workflow"}:
			self._preferences["upscale_view"] = data["upscale_view"]
		if isinstance(data.get("upscale_compare"), bool):
			self._preferences["upscale_compare"] = data["upscale_compare"]
		for key, default in (
			("wd_general", 0.35),
			("wd_character", 0.85),
			("pixai_general", 0.30),
			("pixai_character", 0.85),
		):
			try:
				number = float(data.get(key))
			except (TypeError, ValueError):
				continue
			if 0 <= number <= 1:
				self._preferences[key] = number
		for key in ("wd_general_mcut", "wd_character_mcut", "wd_merge", "wd_auto", "pixai_auto", "sidebars_hidden", "left_hidden", "right_hidden", "tabbar_hidden"):
			if isinstance(data.get(key), bool):
				self._preferences[key] = data[key]
		if data.get("sidebars_hidden") is True and not any(
			isinstance(data.get(key), bool) for key in ("left_hidden", "right_hidden", "tabbar_hidden")
		):
			# Older builds hid everything with one flag. Spread it across the new controls.
			self._preferences["left_hidden"] = True
			self._preferences["right_hidden"] = True
			self._preferences["tabbar_hidden"] = True
		for key in ("wd_prepend", "wd_append"):
			if isinstance(data.get(key), str):
				self._preferences[key] = data[key][:2000]
		custom = data.get("custom_color")
		if isinstance(custom, str) and HEX_COLOR.match(custom):
			self._preferences["custom_color"] = custom.lower()
		if data.get("tab_layout") in TAB_LAYOUTS:
			self._preferences["tab_layout"] = data["tab_layout"]
		elif data.get("tab_layout") == "both":
			# The old build offered a duplicated "both" mode. Keep the sidebar.
			self._preferences["tab_layout"] = "vertical"
		if data.get("default_tab") in {"first", *PAGE_IDS}:
			self._preferences["default_tab"] = data["default_tab"]
		order = data.get("tab_order")
		if isinstance(order, list):
			clean_order = [str(item) for item in order if isinstance(item, str) and item in PAGE_IDS]
			unique = []
			for item in clean_order:
				if item not in unique:
					unique.append(item)
			for index, item in enumerate(PAGE_IDS):
				if item in unique:
					continue
				insert_at = 0
				for previous in reversed(PAGE_IDS[:index]):
					if previous in unique:
						insert_at = unique.index(previous) + 1
						break
				unique.insert(insert_at, item)
			self._preferences["tab_order"] = unique
		right_tabs = data.get("right_tabs")
		if isinstance(right_tabs, list):
			unique_right = []
			for item in right_tabs:
				if isinstance(item, str) and item in PAGE_IDS and item not in unique_right:
					unique_right.append(item)
			self._preferences["right_tabs"] = unique_right
		if data.get("wallpaper_fit") in WALLPAPER_FITS:
			self._preferences["wallpaper_fit"] = data["wallpaper_fit"]
		wallpaper = relocate(data.get("wallpaper"))
		if isinstance(wallpaper, str) and wallpaper and not Path(wallpaper).is_file():
			candidate = wallpapers_dir() / Path(wallpaper).name
			if candidate.is_file():
				wallpaper = str(candidate)
		if isinstance(wallpaper, str) and Path(wallpaper).is_file() and Path(wallpaper).suffix.lower() in WALLPAPER_EXTS:
			self._preferences["wallpaper"] = wallpaper
			name = data.get("wallpaper_name")
			self._preferences["wallpaper_name"] = name[:160] if isinstance(name, str) and name else Path(wallpaper).stem
		for key, low, high in (
			("server_port", 1024, 65535),
			("window_width", 640, 8000),
			("window_height", 480, 8000),
			("wallpaper_blur", 0, 40),
			("wallpaper_dim", 0, 90),
			("transparency", 0, 100),
			("tab_transparency", 0, 100),
		):
			try:
				number = int(float(data.get(key)))
			except (TypeError, ValueError):
				continue
			if low <= number <= high:
				self._preferences[key] = number
		for key in ("window_x", "window_y"):
			try:
				number = int(float(data.get(key)))
			except (TypeError, ValueError):
				continue
			if -20000 <= number <= 20000:
				self._preferences[key] = number
		for key in (
			"layout_editing",
			"tips",
			"server",
			"window_maximized",
			"wallpaper_auto_color",
			"browser_only",
			"open_browser",
		):
			if isinstance(data.get(key), bool):
				self._preferences[key] = data[key]
		layout = data.get("panel_layout")
		if isinstance(layout, dict):
			self._preferences["panel_layout"] = self._clean_panel_layout(layout)
		try:
			layout_version = int(data.get("panel_defaults_version") or 0)
		except (TypeError, ValueError):
			layout_version = 0
		if layout_version < 3:
			for page_layout in self._preferences["panel_layout"].values():
				if isinstance(page_layout, dict):
					page_layout["order"] = []
					page_layout["pinned"] = []
			self._preferences["panel_defaults_version"] = 3
			self._save_preferences()
		if layout_version < 4:
			# The Metadata panels were rearranged: start their layout fresh.
			for page_id in ("meta",):
				page_layout = self._preferences["panel_layout"].get(page_id)
				if isinstance(page_layout, dict):
					page_layout["order"] = []
					page_layout["pinned"] = []
					page_layout["collapsed"] = []
			self._preferences["panel_defaults_version"] = 4
			self._save_preferences()
		if self._preferences.get("pixai_model") == pixai_engine.V10:
			if self._preferences.get("pixai_general") == 0.30 and self._preferences.get("pixai_character") == 0.85:
				self._preferences["pixai_general"] = 0.17
				self._preferences["pixai_character"] = 0.27
		try:
			tab_version = int(data.get("tab_order_version") or 0)
		except (TypeError, ValueError):
			tab_version = 0
		if tab_version < 1:
			order = self._preferences.get("tab_order") or []
			if "clothes" in order and "ground" in order:
				order.remove("clothes")
				order.insert(order.index("ground") + 1, "clothes")
				self._preferences["tab_order"] = order
			self._preferences["tab_order_version"] = 1
			self._save_preferences()

	@staticmethod
	def _clean_panel_layout(layout) -> dict:
		clean = {}
		if not isinstance(layout, dict):
			return clean
		for page_id, entry in layout.items():
			if page_id not in PAGE_IDS or not isinstance(entry, dict):
				continue
			order_value = entry.get("order")
			order = [str(item)[:64] for item in order_value if isinstance(item, str)][:40] if isinstance(order_value, list) else []
			span = {}
			span_value = entry.get("span")
			if isinstance(span_value, dict):
				for key, value in span_value.items():
					if isinstance(key, str) and value in (1, 2, "1", "2"):
						span[key[:64]] = int(value)
			height = {}
			height_value = entry.get("height")
			if isinstance(height_value, dict):
				for key, value in height_value.items():
					try:
						number = int(float(value))
					except (TypeError, ValueError):
						continue
					if 80 <= number <= 2400:
						height[key[:64]] = number
			pinned_value = entry.get("pinned")
			pinned = [str(item)[:64] for item in pinned_value if isinstance(item, str)][:40] if isinstance(pinned_value, list) else []
			collapsed_value = entry.get("collapsed")
			collapsed = [str(item)[:64] for item in collapsed_value if isinstance(item, str)][:40] if isinstance(collapsed_value, list) else []
			clean[page_id] = {"order": order, "span": span, "height": height, "pinned": pinned, "collapsed": collapsed}
		return clean

	def _save_preferences(self) -> None:
		temporary = self._preferences_path.with_suffix(".tmp")
		with self._lock:
			data = json.dumps(self._preferences, indent=2)
		try:
			self._preferences_path.parent.mkdir(parents=True, exist_ok=True)
			temporary.write_text(data, encoding="utf-8")
			temporary.replace(self._preferences_path)
		except OSError:
			log.warning("Could not save preferences", exc_info=True)

	def _schedule_save(self) -> None:
		with self._save_timer_lock:
			if self._save_timer is not None:
				self._save_timer.cancel()
			timer = threading.Timer(0.8, self._save_preferences)
			timer.daemon = True
			self._save_timer = timer
			timer.start()

	def window_preferences(self) -> dict:
		with self._lock:
			return {
				"width": max(WINDOW_MIN_WIDTH, int(self._preferences.get("window_width") or 1180)),
				"height": max(WINDOW_MIN_HEIGHT, int(self._preferences.get("window_height") or 820)),
				"x": self._preferences.get("window_x"),
				"y": self._preferences.get("window_y"),
				"maximized": bool(self._preferences.get("window_maximized")),
			}

	def _window_is_maximized(self) -> bool:
		try:
			user32 = ctypes.WinDLL("user32", use_last_error=True)
			user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
			user32.FindWindowW.restype = ctypes.c_void_p
			user32.IsZoomed.argtypes = [ctypes.c_void_p]
			user32.IsZoomed.restype = ctypes.c_bool
			handle = user32.FindWindowW(None, APP_NAME)
			if handle:
				return bool(user32.IsZoomed(handle))
		except Exception:
			pass
		return self._maximized

	def on_resized(self, width=None, height=None) -> None:
		if self._window_is_maximized() or not width or not height:
			return
		with self._lock:
			self._preferences["window_width"] = max(WINDOW_MIN_WIDTH, int(width))
			self._preferences["window_height"] = max(WINDOW_MIN_HEIGHT, int(height))
			self._window_rect.update({"width": int(width), "height": int(height)})
		self._schedule_save()

	def on_moved(self, x=None, y=None) -> None:
		if x is None or y is None:
			return
		with self._lock:
			self._preferences["window_x"] = int(x)
			self._preferences["window_y"] = int(y)
			self._window_rect.update({"x": int(x), "y": int(y)})
		self._schedule_save()

	def on_maximized(self) -> None:
		self._maximized = True
		with self._lock:
			self._preferences["window_maximized"] = True
		self._schedule_save()

	def on_restored(self) -> None:
		self._maximized = False
		with self._lock:
			self._preferences["window_maximized"] = False
		self._schedule_save()

	def _dark(self) -> bool:
		theme = self._preferences.get("theme")
		if theme == "dark":
			return True
		if theme == "light":
			return False
		try:
			import winreg

			with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
				value, _kind = winreg.QueryValueEx(key, "AppsUseLightTheme")
				return int(value) == 0
		except (OSError, ImportError, ValueError):
			return True

	def canvas(self) -> str:
		pair = CANVAS.get(self._preferences.get("color"), CANVAS["violet-red"])
		return pair[1] if self._dark() else pair[0]

	def _font_payload(self) -> dict:
		path = Path(self._preferences.get("font") or "")
		if not path.is_file() or path.suffix.lower() not in FONT_EXTS:
			return {"name": "", "family": "", "url": ""}
		try:
			if path.stat().st_size > MAX_FONT_BYTES:
				return {"name": "", "family": "", "url": "", "error": "That font is larger than 32 MB."}
			data = path.read_bytes()
			stamp = path.stat().st_mtime_ns
		except OSError:
			return {"name": "", "family": "", "url": ""}
		extension = path.suffix.lower()
		family = "MTFont" + hashlib.sha1(f"{path}:{stamp}".encode("utf-8")).hexdigest()[:10]
		encoded = base64.b64encode(data).decode("ascii")
		name = self._preferences.get("font_name") or path.stem
		return {"name": name, "family": family, "url": f"data:{FONT_MIME[extension]};base64,{encoded}"}

	def get_font(self):
		return self._font_payload()

	def pick_font(self):
		if not self._window:
			return {"ok": False, "error": "The window is still starting."}
		import webview

		chosen = self._window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=False, file_types=FONT_TYPES)
		if not chosen:
			return {"ok": False, "cancelled": True}
		path = chosen[0] if isinstance(chosen, (list, tuple)) else chosen
		return self._install_font(path)

	def _install_font(self, path):
		source = Path(str(path))
		if not source.is_file():
			return {"ok": False, "error": "That font file is missing."}
		if source.suffix.lower() not in FONT_EXTS:
			return {"ok": False, "error": "Pick a .ttf, .otf, .woff, or .woff2 file."}
		try:
			size = source.stat().st_size
			with source.open("rb") as handle:
				header = handle.read(4)
		except OSError:
			return {"ok": False, "error": "Could not read that font."}
		if size > MAX_FONT_BYTES:
			return {"ok": False, "error": "That font is larger than 32 MB."}
		extension = source.suffix.lower()
		valid = (
			(extension in {".ttf", ".otf"} and header in {b"\x00\x01\x00\x00", b"OTTO", b"true", b"typ1"})
			or (extension == ".woff" and header == b"wOFF")
			or (extension == ".woff2" and header == b"wOF2")
		)
		if not valid:
			return {"ok": False, "error": "That file is not a valid TTF, OTF, WOFF, or WOFF2 font."}
		folder = fonts_dir()
		try:
			for old in folder.iterdir():
				if old.is_file() and old.suffix.lower() in FONT_EXTS and old.resolve() != source.resolve():
					old.unlink()
			destination = folder / ("custom" + source.suffix.lower())
			if source.resolve() != destination.resolve():
				shutil.copy2(source, destination)
		except OSError as exc:
			return {"ok": False, "error": f"Could not copy the font: {exc}"}
		with self._lock:
			self._preferences["font"] = str(destination)
			self._preferences["font_name"] = source.stem
			self._save_preferences()
		return {"ok": True, "preferences": dict(self._preferences), "font": self._font_payload()}

	def clear_font(self):
		with self._lock:
			self._preferences["font"] = ""
			self._preferences["font_name"] = ""
			self._save_preferences()
		folder = fonts_dir()
		for old in folder.iterdir():
			if old.is_file() and old.suffix.lower() in FONT_EXTS:
				try:
					old.unlink()
				except OSError:
					pass
		return {"ok": True, "preferences": dict(self._preferences), "font": self._font_payload()}

	# -- wallpaper -------------------------------------------------------
	def _wallpaper_folder(self) -> Path:
		folder = wallpapers_dir()
		folder.mkdir(parents=True, exist_ok=True)
		return folder

	def pick_wallpaper(self):
		if not self._window:
			return {"ok": False, "error": "The window is still starting."}
		import webview

		chosen = self._window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=False, file_types=WALLPAPER_TYPES)
		if not chosen:
			return {"ok": False, "cancelled": True}
		path = chosen[0] if isinstance(chosen, (list, tuple)) else chosen
		return self._install_wallpaper(path)

	def _install_wallpaper(self, path):
		from PIL import Image, ImageOps

		source = Path(str(path))
		if not source.is_file():
			return {"ok": False, "error": "That wallpaper file is missing."}
		if source.suffix.lower() not in WALLPAPER_EXTS:
			return {"ok": False, "error": "Pick a JPG, PNG, WebP, BMP, GIF, or AVIF image."}
		try:
			if source.stat().st_size > MAX_WALLPAPER_BYTES:
				return {"ok": False, "error": "That wallpaper is larger than 60 MB."}
		except OSError:
			return {"ok": False, "error": "Could not read that wallpaper."}
		try:
			with Image.open(source) as raw:
				image = ImageOps.exif_transpose(raw)
				if max(image.size) > 2560:
					image.thumbnail((2560, 2560), Image.Resampling.LANCZOS)
				alpha = image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info)
				folder = self._wallpaper_folder()
				for old in folder.glob("custom.*"):
					try:
						old.unlink()
					except OSError:
						pass
				if alpha:
					destination = folder / "custom.png"
					image.save(destination, format="PNG", optimize=True)
				else:
					destination = folder / "custom.jpg"
					image.convert("RGB").save(destination, format="JPEG", quality=88, optimize=True)
		except Exception as exc:
			log.warning("Wallpaper failed\n%s", traceback.format_exc())
			return {"ok": False, "error": f"Could not use that image: {exc}"}
		with self._lock:
			self._preferences["wallpaper"] = str(destination)
			self._preferences["wallpaper_name"] = source.stem[:160]
			self._save_preferences()
		return {"ok": True, "preferences": dict(self._preferences), "wallpaper": self.get_wallpaper()}

	def get_wallpaper(self):
		with self._lock:
			path = Path(self._preferences.get("wallpaper") or "")
			name = self._preferences.get("wallpaper_name") or path.stem
			fit = self._preferences.get("wallpaper_fit") or "cover"
			blur = int(self._preferences.get("wallpaper_blur") or 0)
			dim = int(self._preferences.get("wallpaper_dim") or 0)
			auto_color = bool(self._preferences.get("wallpaper_auto_color"))
		if not path.is_file() or path.suffix.lower() not in WALLPAPER_EXTS:
			return {
				"url": "",
				"name": "",
				"enabled": False,
				"fit": fit,
				"blur": blur,
				"dim": dim,
				"auto_color": auto_color,
			}
		try:
			if path.stat().st_size > 40 * 1024 * 1024:
				return {"url": "", "name": name, "enabled": False, "fit": fit, "blur": blur, "dim": dim, "auto_color": auto_color}
			data = path.read_bytes()
		except OSError:
			return {"url": "", "name": name, "enabled": False, "fit": fit, "blur": blur, "dim": dim, "auto_color": auto_color}
		mime = WALLPAPER_MIME.get(path.suffix.lower(), "image/jpeg")
		encoded = base64.b64encode(data).decode("ascii")
		return {
			"url": f"data:{mime};base64,{encoded}",
			"name": name,
			"enabled": True,
			"fit": fit,
			"blur": blur,
			"dim": dim,
			"auto_color": auto_color,
		}

	def clear_wallpaper(self):
		with self._lock:
			self._preferences["wallpaper"] = ""
			self._preferences["wallpaper_name"] = ""
			self._save_preferences()
		try:
			for old in self._wallpaper_folder().glob("custom.*"):
				old.unlink()
		except OSError:
			pass
		return {"ok": True, "preferences": dict(self._preferences), "wallpaper": self.get_wallpaper()}

	# -- local server ----------------------------------------------------
	def start_server_if_enabled(self):
		return self._apply_server()

	def _apply_server(self):
		with self._lock:
			enabled = bool(self._preferences.get("server"))
			port = int(self._preferences.get("server_port") or 8765)
		if not enabled:
			if self._server is not None:
				self._server.stop(wait=False)
				self._server = None
			return self.server_info()
		if self._server is not None and self._server.port == port and self._server.info().get("running"):
			return self.server_info()
		if self._server is not None:
			self._server.stop(wait=False)
			self._server = None
		server = ApiServer(self, port=port)
		server.start()
		self._server = server
		return self.server_info()

	def server_info(self):
		with self._lock:
			enabled = bool(self._preferences.get("server"))
			port = int(self._preferences.get("server_port") or 8765)
		if self._server is not None:
			info = self._server.info()
			info["enabled"] = enabled
			return info
		return {
			"running": False,
			"enabled": enabled,
			"port": port,
			"host": "0.0.0.0",
			"urls": [],
			"error": "",
		}

	# -- progress queue for browser clients ------------------------------
	def drain_events(self, since=0):
		try:
			since = int(since)
		except (TypeError, ValueError):
			since = 0
		with self._event_lock:
			events = [dict(event) for event in self._events if int(event.get("id") or 0) > since]
			last = self._event_id
		return {"events": events, "last": last}

	def zip_path(self, page):
		if page == "clothes":
			folder = self._last_output.get("clothes") or ""
			if folder:
				rebuilt = segmentation.rebuild_zip(folder)
				if rebuilt:
					self._last_zip["clothes"] = rebuilt
		return self._last_zip.get(page) or ""

	def get_state(self):
		with self._lock:
			status = provider_status()
			if not status.get("providers"):
				self._start_probe()
			font_path = Path(self._preferences.get("font") or "")
			font_ready = font_path.is_file() and font_path.suffix.lower() in FONT_EXTS
			wallpaper_path = Path(self._preferences.get("wallpaper") or "")
			return {
				"preferences": dict(self._preferences),
				"styles": STYLES,
				"colors": list(COLORS),
				"pages": list(PAGE_IDS),
				"tab_layouts": list(TAB_LAYOUTS),
				"wallpaper_fits": list(WALLPAPER_FITS),
				"font_name": (self._preferences.get("font_name") or font_path.stem) if font_ready else "",
				"wd_models": wd.catalog(),
				"pixai_models": pixai_engine.catalog(),
				"caption_models": captioner.catalog(),
				"caption_prompts": list(CAPTION_PROMPTS),
				"ground_models": grounding.catalog(),
				"ground_modes": [{"id": key, "label": label} for key, label in grounding.MODE_LABELS.items()],
				"ground_edges": list(grounding.EDGES),
				"clothes_models": segmentation.catalog(),
				"clothes_backgrounds": list(segmentation.BACKGROUNDS),
				"upscale_models": upscale.catalog(),
				"upscale_scales": list(upscale.SCALES),
				"upscale_presets": list(upscale.PRESETS),
				"upscale_formats": list(upscale.FORMATS),
				"gpu": status,
				"models_dir": str(models_dir()),
				"outputs_dir": str(outputs_dir()),
				"server": self.server_info(),
				"wallpaper_enabled": wallpaper_path.is_file(),
				"wallpaper_name": self._preferences.get("wallpaper_name") or "",
				"app_name": APP_NAME,
				"event_id": self._event_id,
				"busy": self._busy,
			}

	def _start_probe(self) -> None:
		with self._lock:
			if self._probing:
				return
			self._probing = True
		threading.Thread(target=self._probe_worker, name="gpu-probe", daemon=True).start()

	def _probe_worker(self) -> None:
		try:
			result = probe()
		except Exception:
			log.error("GPU probe failed\n%s", traceback.format_exc())
			return
		self._emit({"page": "settings", "phase": "gpu", **result})

	def set_preference(self, key, value):
		if not isinstance(key, str):
			return {"ok": False}
		restart_server = False
		with self._lock:
			if key in {
				"theme",
				"motion",
				"color",
				"tab_layout",
				"wallpaper_fit",
				"wd_model",
				"wd_model2",
				"wd_style",
				"pixai_style",
				"pixai_model",
				"caption_model",
				"caption_prompt",
				"ground_quantize",
				"clothes_model",
				"clothes_background",
				"upscale_model",
				"upscale_format",
				"upscale_view",
			}:
				allowed = {
					"theme": THEMES,
					"motion": MOTIONS,
					"color": COLORS,
					"tab_layout": TAB_LAYOUTS,
					"wallpaper_fit": WALLPAPER_FITS,
					"wd_model": wd.WD_IDS,
					"wd_model2": {"None", *wd.WD_IDS},
					"wd_style": STYLES,
					"pixai_style": STYLES,
					"pixai_model": pixai_engine.PIXAI_IDS,
					"caption_model": captioner.MODEL_IDS,
					"caption_prompt": CAPTION_PROMPTS,
					"ground_quantize": grounding.MODES,
					"clothes_model": segmentation.MODELS,
					"clothes_background": segmentation.BACKGROUNDS,
					"upscale_model": {"kandinsky-imagesr-2.0-q8"},
					"upscale_format": upscale.FORMATS,
					"upscale_view": {"studio", "workflow"},
				}[key]
				if value not in allowed:
					return {"ok": False}
				self._preferences[key] = value
			elif key == "upscale_scale":
				if value not in upscale.SCALES:
					return {"ok": False}
				self._preferences["upscale_scale"] = value
			elif key == "upscale_tile_batch":
				if value not in {1}:
					return {"ok": False}
				self._preferences["upscale_tile_batch"] = value
			elif key in {
				"wd_general",
				"wd_character",
				"pixai_general",
				"pixai_character",
				"caption_temperature",
				"caption_tokens",
				"ground_edge",
				"ground_tokens",
				"clothes_edge",
				"server_port",
				"wallpaper_blur",
				"wallpaper_dim",
				"transparency",
				"tab_transparency",
				"upscale_creativity",
				"upscale_overlap",
				"upscale_polish",
				"upscale_quality",
				"upscale_max_side",
			}:
				ranges = {
					"wd_general": (0.0, 1.0, float),
					"wd_character": (0.0, 1.0, float),
					"pixai_general": (0.0, 1.0, float),
					"pixai_character": (0.0, 1.0, float),
					"caption_temperature": (0.0, 2.0, float),
					"caption_tokens": (64, 4096, int),
					"ground_edge": (256, 1024, int),
					"ground_tokens": (64, 2048, int),
					"clothes_edge": (segmentation.MIN_EDGE, segmentation.MAX_EDGE, int),
					"server_port": (1024, 65535, int),
					"wallpaper_blur": (0, 40, int),
					"wallpaper_dim": (0, 90, int),
					"transparency": (0, 100, int),
					"tab_transparency": (0, 100, int),
					"upscale_creativity": (0, 8, int),
					"upscale_overlap": (0.0, 0.75, float),
					"upscale_polish": (0, 100, int),
					"upscale_quality": (50, 100, int),
					"upscale_max_side": (1024, upscale.MAX_OUTPUT_SIDE, int),
				}[key]
				try:
					number = ranges[2](float(value))
				except (TypeError, ValueError):
					return {"ok": False}
				if not ranges[0] <= number <= ranges[1]:
					return {"ok": False}
				self._preferences[key] = number
			elif key in {
				"wd_general_mcut",
				"wd_character_mcut",
				"wd_merge",
				"wd_auto",
				"pixai_auto",
				"layout_editing",
				"tips",
				"server",
				"sidebars_hidden",
				"left_hidden",
				"right_hidden",
				"tabbar_hidden",
				"wallpaper_auto_color",
				"browser_only",
				"ground_recaption",
				"ground_boxes",
				"ground_labels",
				"upscale_compare",
			}:
				self._preferences[key] = bool(value)
			elif key in {"wd_prepend", "wd_append"} and isinstance(value, str):
				self._preferences[key] = value[:2000]
			elif key == "caption_request" and isinstance(value, str):
				self._preferences[key] = value[:4000]
			elif key == "clothes_selection":
				if not isinstance(value, dict):
					return {"ok": False}
				clean = {}
				for model_key, names in value.items():
					spec = segmentation.MODELS.get(model_key) if isinstance(model_key, str) else None
					if spec is None or not isinstance(names, list):
						continue
					allowed = set(spec.categories)
					clean[model_key] = [name for name in names if isinstance(name, str) and name in allowed]
				self._preferences[key] = clean
			elif key == "custom_color":
				if not isinstance(value, str) or not HEX_COLOR.match(value):
					return {"ok": False}
				self._preferences["custom_color"] = value.lower()
			elif key == "default_tab":
				if not isinstance(value, str) or value not in {"first", *PAGE_IDS}:
					return {"ok": False}
				self._preferences[key] = value
			elif key == "open_browser":
				if not isinstance(value, bool):
					return {"ok": False}
				self._preferences[key] = value
			elif key == "tab_order":
				if not isinstance(value, list):
					return {"ok": False}
				unique = []
				for item in value:
					if isinstance(item, str) and item in PAGE_IDS and item not in unique:
						unique.append(item)
				for item in PAGE_IDS:
					if item not in unique:
						unique.append(item)
				self._preferences["tab_order"] = unique
			elif key == "right_tabs":
				if not isinstance(value, list):
					return {"ok": False}
				unique = []
				for item in value:
					if isinstance(item, str) and item in PAGE_IDS and item not in unique:
						unique.append(item)
				self._preferences["right_tabs"] = unique
			elif key == "panel_layout":
				if not isinstance(value, dict):
					return {"ok": False}
				self._preferences["panel_layout"] = self._clean_panel_layout(value)
			else:
				return {"ok": False}
			self._save_preferences()
			result = {"ok": True, "preferences": dict(self._preferences)}
			restart_server = key in {"server", "server_port"}
		if restart_server:
			result["server"] = self._apply_server()
		return result

	def window_action(self, action):
		if not self._window:
			return
		if action == "minimize":
			self._window.minimize()
		elif action == "maximize":
			if self._maximized:
				self._window.restore()
			else:
				self._window.maximize()
			self._maximized = not self._maximized
		elif action == "close":
			self.quit()

	def _capture_window(self) -> None:
		if not self._window:
			return
		# The pywebview resize/move events are in logical pixels, which is what
		# create_window expects. GetWindowRect is a physical-pixel fallback.
		if self._window_rect.get("width") and self._window_rect.get("height"):
			width, height = self._window_rect["width"], self._window_rect["height"]
			x = self._window_rect.get("x")
			y = self._window_rect.get("y")
		else:
			rect = self.window_rect()
			if rect.get("ok"):
				width, height = rect["width"], rect["height"]
				x, y = rect["x"], rect["y"]
			else:
				try:
					width = int(self._window.width or 0)
					height = int(self._window.height or 0)
					x = self._window.x
					y = self._window.y
				except Exception:
					return
		with self._lock:
			if not self._window_is_maximized() and width >= WINDOW_MIN_WIDTH and height >= WINDOW_MIN_HEIGHT:
				self._preferences["window_width"] = width
				self._preferences["window_height"] = height
			if x is not None and y is not None:
				self._preferences["window_x"] = int(x)
				self._preferences["window_y"] = int(y)

	def _finish_shutdown(self) -> None:
		if self._server is not None:
			self._server.stop()
			self._server = None
		# The process is about to exit, so there is no need to unload the
		# captioner here; that only delays closing the window.

	def _shutdown(self) -> None:
		self._capture_window()
		self._save_preferences()
		cancel()
		self._finish_shutdown()

	def quit(self) -> None:
		if self._quitting:
			return
		self._quitting = True
		# Save and close the window first so the X button feels immediate;
		# stopping the server and unloading the captioner can take a moment.
		self._capture_window()
		self._save_preferences()
		cancel()
		if self._window:
			try:
				self._window.destroy()
			except Exception:
				log.debug("Window was already closed", exc_info=True)
		self._finish_shutdown()

	def on_closed(self) -> None:
		if self._quitting:
			return
		self._quitting = True
		self._shutdown()

	def pick_media(self, page):
		if page not in self._items or not self._window:
			return {"items": [], "warnings": ["That page is not available."]}
		import webview

		chosen = self._window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True, file_types=MEDIA_TYPES)
		return self._ingest(page, list(chosen or []))

	def paste_media(self, page):
		if page not in self._items:
			return {"items": [], "warnings": ["That page is not available."]}
		paths, warnings = paste_clipboard()
		sources = {}
		if not paths:
			urls = extract_urls(clipboard_text())
			if urls:
				links, warnings = download_urls_with_sources(urls)
				paths = [item["path"] for item in links]
				sources = {item["path"]: item["source"] for item in links}
		payload = self._ingest(page, paths, sources)
		payload["warnings"] = warnings + payload["warnings"]
		return payload

	def add_urls(self, page, text):
		if page not in self._items:
			return {"items": [], "warnings": ["That page is not available."]}
		urls = extract_urls(text)
		if not urls:
			return {"items": [], "warnings": ["Paste one or more http or https image links."]}
		with self._lock:
			room = MAX_ITEMS - len(self._order[page])
		if room <= 0:
			return {"items": [], "warnings": [f"The gallery already has {MAX_ITEMS} images."]}
		warnings = []
		if len(urls) > room:
			urls = urls[:room]
			warnings.append(f"Only the first {room} links fit in the gallery.")
		paths, link_warnings = download_urls_with_sources(urls)
		links = [item["path"] for item in paths]
		sources = {item["path"]: item["source"] for item in paths}
		payload = self._ingest(page, links, sources)
		payload["warnings"] = warnings + link_warnings + payload["warnings"]
		return payload

	def history_list(self, offset=0, limit=80, query="", kind="all"):
		return history.list_history(offset, limit, query, kind)

	def history_save(self, item_id, what="image"):
		what = "zip" if str(what).lower() == "zip" else "image"
		payload = history.file_for(item_id, what)
		if not payload.get("ok"):
			return payload
		if not self._window:
			return {"ok": False, "error": "The save dialog is only available in the app window."}
		import webview

		source = payload["path"]
		name = payload.get("name") or os.path.basename(source)
		file_types = ("Zip archive (*.zip)",) if what == "zip" else ("All files (*.*)",)
		target = self._window.create_file_dialog(
			webview.FileDialog.SAVE,
			save_filename=name,
			file_types=file_types,
		)
		if not target:
			return {"ok": False, "error": ""}
		dest = target[0] if isinstance(target, (list, tuple)) else target
		if what == "zip" and not str(dest).lower().endswith(".zip"):
			dest = str(dest) + ".zip"
		elif what == "image" and not os.path.splitext(str(dest))[1]:
			dest = str(dest) + os.path.splitext(name)[1]
		try:
			shutil.copy2(source, dest)
		except OSError as exc:
			return {"ok": False, "error": str(exc)}
		return {"ok": True, "path": str(dest)}

	def history_open_folder(self, key):
		folder = history.folder_path(key)
		if folder is None:
			entry = history.find(key)
			if entry:
				folder = Path(entry["folder_path"])
		if folder is None or not folder.is_dir():
			return {"ok": False, "error": "That run is no longer on disk."}
		os.startfile(folder)  # noqa: S606 - user asked to open their own output folder
		return {"ok": True}

	def history_file(self, item_id, what="image"):
		return history.file_for(item_id, what)

	def history_rate(self, item_id):
		entry = history.find(item_id)
		if not entry:
			return {"ok": False, "error": "That history image is gone."}
		kind = entry.get("kind")
		if kind not in {"pixai", "wd"}:
			return {"ok": False, "error": "Ratings are only available for PixAI and WD runs."}
		if self._busy:
			return {"ok": False, "error": "Wait for the current run to finish."}
		try:
			captioner.unload()
		except Exception:
			log.debug("Could not unload the captioner", exc_info=True)
		folder = Path(entry["folder_path"])
		stem = Path(entry["name"]).stem
		detail_path = folder / f"detailed_json-{stem}.json"
		detail = {}
		repo = ""
		if detail_path.is_file():
			try:
				detail = json.loads(detail_path.read_text(encoding="utf-8"))
				if isinstance(detail, dict):
					repo = str(detail.get("model") or "")
			except (OSError, ValueError):
				detail = {}
		from modules.download import WD_FILES, model_ready

		if kind == "pixai":
			if repo not in pixai_engine.MODELS:
				repo = pixai_engine.DEFAULT_PIXAI
			info = pixai_engine.MODELS[repo]
			if not model_ready("pixai", repo, info["files"]):
				ready = [item["id"] for item in pixai_engine.catalog() if item.get("ready")]
				if not ready:
					return {"ok": False, "error": "No PixAI model is downloaded. Tag one image first."}
				repo = ready[0]
				info = pixai_engine.MODELS[repo]
		else:
			if repo not in wd.WD_IDS:
				repo = ""
			if not repo or not model_ready("wd", repo, WD_FILES):
				ready = [item["id"] for item in wd.catalog() if item.get("ready")]
				if not ready:
					return {"ok": False, "error": "No WD model is downloaded. Tag one image first."}
				repo = ready[0]
		if not self._claim():
			return {"ok": False, "error": "Wait for the current run to finish."}
		try:
			from modules.runtime import INFERENCE_LOCK

			with INFERENCE_LOCK:
				scores = pixai_engine.rate(entry["path"], repo) if kind == "pixai" else wd.rate(entry["path"], repo)
		except Exception as exc:
			log.warning("Could not rate history image %s", entry["path"], exc_info=True)
			return {"ok": False, "error": str(exc)}
		finally:
			self._release()
		try:
			if detail_path.is_file():
				detail = json.loads(detail_path.read_text(encoding="utf-8"))
			if not isinstance(detail, dict):
				detail = {}
			detail["model"] = repo
			detail["rating"] = scores
			detail_path.write_text(json.dumps(detail, indent=2, ensure_ascii=False), encoding="utf-8")
		except (OSError, ValueError):
			log.debug("Could not save the backfilled rating", exc_info=True)
		return {"ok": True, "rating": scores}

	def preview(self, page, item_id):
		if page == "history":
			return history.preview(item_id)
		with self._lock:
			item = dict(self._items.get(page, {}).get(item_id) or {})
		path = item.get("path") or ""
		if not path or not os.path.isfile(path):
			return {"ok": False, "error": "That image is gone."}
		try:
			url = preview_url(path)
		except Exception:
			log.warning("Preview failed for %s\n%s", path, traceback.format_exc())
			return {"ok": False, "error": "Could not open that image."}
		info = image_info(path)
		if info:
			item.update(info)
		item.update({"id": item_id, "path": None})
		return {"ok": True, "url": url, **item}

	def _page_path(self, page, item_id) -> str:
		with self._lock:
			item = self._items.get(page, {}).get(item_id) or {}
		return item.get("path") or ""

	def comfy_detail(self, page, item_id):
		path = self._page_path(page, item_id)
		if not path:
			return {"ok": False, "error": "That image is gone.", "format": "none"}
		return comfy.detail(path)

	def comfy_json(self, page, item_id, which="workflow"):
		path = self._page_path(page, item_id)
		if not path:
			return {"ok": False, "error": "That image is gone."}
		return comfy.json_text(path, which)

	def comfy_save(self, page, item_id, which="workflow"):
		result = self.comfy_json(page, item_id, which)
		if not result.get("ok"):
			return result
		if not self._window:
			return {"ok": False, "error": "Use the download button in the browser."}
		import webview

		target = self._window.create_file_dialog(
			webview.FileDialog.SAVE,
			save_filename=result.get("name") or "workflow.json",
			file_types=("JSON file (*.json)",),
		)
		if not target:
			return {"ok": False, "error": ""}
		dest = target[0] if isinstance(target, (list, tuple)) else target
		if not str(dest).lower().endswith(".json"):
			dest = str(dest) + ".json"
		try:
			Path(dest).write_text(result["text"], encoding="utf-8")
		except OSError as exc:
			return {"ok": False, "error": str(exc)}
		return {"ok": True, "path": str(dest)}

	def remove_item(self, page, item_id):
		with self._lock:
			self._items.get(page, {}).pop(item_id, None)
			self._order[page] = [item for item in self._order.get(page, []) if item != item_id]
			self._meta.pop(item_id, None)
			if page == "clothes" and not self._order.get(page):
				self._last_zip["clothes"] = ""
				self._last_output["clothes"] = ""
		if page == "clothes":
			segmentation.forget(item_id)
		if page == "upscale":
			upscale.forget(item_id)
		return {"ok": True}

	def clear_gallery(self, page):
		with self._lock:
			if page in self._items:
				self._items[page].clear()
				self._order[page] = []
			if page in {"meta", "comfy"}:
				self._meta.clear()
			if page == "clothes":
				self._last_zip["clothes"] = ""
				self._last_output["clothes"] = ""
		if page == "clothes":
			segmentation.clear()
		if page == "upscale":
			upscale.clear()
		return {"ok": True}

	def start_tag(self, settings=None):
		return self._start("tag", settings if isinstance(settings, dict) else {})

	def start_pixai(self, settings=None):
		return self._start("pixai", settings if isinstance(settings, dict) else {})

	def start_caption(self, settings=None):
		return self._start("caption", settings if isinstance(settings, dict) else {})

	def start_ground(self, settings=None):
		return self._start("ground", settings if isinstance(settings, dict) else {})

	def start_clothes(self, settings=None):
		return self._start("clothes", settings if isinstance(settings, dict) else {})

	def start_upscale(self, settings=None):
		return self._start("upscale", settings if isinstance(settings, dict) else {})

	def resend_upscale(self, item_id):
		path = upscale.last_path(item_id)
		if not path or not os.path.isfile(path):
			return {"items": [], "warnings": ["That result is gone."]}
		return self._ingest("upscale", [path])

	def upscale_preview(self, item_id):
		return upscale.preview(item_id)

	def clothes_render(self, item_id, categories=None, background="transparent", view="cutout"):
		with self._lock:
			item = self._items.get("clothes", {}).get(str(item_id or ""))
		if not item:
			return {"ok": False, "error": "That image is gone."}
		try:
			return segmentation.render_saved(item_id, categories, background, view)
		except Exception as exc:
			log.warning("Could not render the cut-out for %s", item_id, exc_info=True)
			return {"ok": False, "error": str(exc) or "Could not render the cut-out."}

	def ground_caption(self, item_id):
		with self._lock:
			item = dict(self._items.get("ground", {}).get(item_id) or {})
		path = item.get("path") or ""
		if not path or not os.path.isfile(path):
			return {"ok": False, "error": "That image is gone."}
		if not self._claim():
			return {"ok": False, "error": "Wait for the current run to finish."}
		threading.Thread(target=self._ground_caption_worker, args=(item_id, path), name="ground-caption", daemon=True).start()
		return {"ok": True}

	def _ground_caption_worker(self, item_id, path) -> None:
		try:
			self._emit({"page": "ground", "phase": "caption", "message": "Writing a caption…"})
			grounding.unload()
			text, _seconds = captioner.describe(
				path,
				progress=lambda message, fraction=None: self._emit({
					"page": "ground",
					"phase": "caption",
					"message": message,
				}),
			)
			text = (text or "").strip()
			self._emit({
				"page": "ground",
				"phase": "caption-done",
				"item": item_id,
				"text": text,
				"message": "Caption ready.",
			})
		except Exception as exc:
			log.error("Grounding caption failed\n%s", traceback.format_exc())
			self._emit({"page": "ground", "phase": "error", "message": str(exc)})
		finally:
			self._release()

	def stop(self):
		cancel()
		return {"ok": True}

	def create_prompt(self, payload=None):
		payload = payload if isinstance(payload, dict) else {}
		text = str(payload.get("text") or "")
		style = payload.get("style") if payload.get("style") in STYLES else "Creative"
		if not text.strip():
			return {"ok": False, "error": "There are no tags to turn into a prompt yet."}
		if not self._claim():
			return {"ok": False, "error": "Wait for the current run to finish."}
		try:
			grounding.unload()
		except Exception:
			log.debug("Could not unload the grounding model", exc_info=True)
		threading.Thread(target=self._prompt_worker, args=(text, style), name="prompt", daemon=True).start()
		return {"ok": True}

	def save_zip(self, page):
		path = self.zip_path(page)
		if not path or not os.path.isfile(path) or not self._window:
			return {"ok": False, "error": "Run START first. The zip is created with the tags."}
		import webview

		target = self._window.create_file_dialog(
			webview.FileDialog.SAVE,
			save_filename=os.path.basename(path),
			file_types=("Zip archive (*.zip)",),
		)
		if not target:
			return {"ok": False, "error": ""}
		dest = target[0] if isinstance(target, (list, tuple)) else target
		if not str(dest).lower().endswith(".zip"):
			dest = str(dest) + ".zip"
		try:
			shutil.copy2(path, dest)
		except OSError as exc:
			return {"ok": False, "error": str(exc)}
		return {"ok": True, "path": str(dest)}

	def open_folder(self, which):
		folder = models_dir() if which == "models" else (self._last_output.get("tag") or self._last_output.get("pixai") or outputs_dir())
		if which in {"tag", "pixai", "caption", "ground", "clothes", "upscale"}:
			folder = self._last_output.get(which) or outputs_dir()
		path = Path(folder)
		path.mkdir(parents=True, exist_ok=True)
		os.startfile(path)  # noqa: S606 - user asked to open their own output folder
		return {"ok": True}

	def open_url(self, key):
		url = ACCOUNT_LINKS.get(key)
		if not url:
			return {"ok": False}
		import webbrowser

		webbrowser.open(url)
		return {"ok": True}

	def open_source(self, url):
		url = str(url or "").strip()
		if not re.match(r"^https?://", url, re.IGNORECASE):
			return {"ok": False, "error": "That source link is not a web address."}
		import webbrowser

		webbrowser.open(url)
		return {"ok": True}

	def window_rect(self):
		user32, wintypes = _window_api()
		handle = user32.FindWindowW(None, APP_NAME)
		if not handle:
			return {"ok": False}
		rect = wintypes.RECT()
		if not user32.GetWindowRect(handle, ctypes.byref(rect)):
			return {"ok": False}
		return {
			"ok": True,
			"x": rect.left,
			"y": rect.top,
			"width": rect.right - rect.left,
			"height": rect.bottom - rect.top,
		}

	def set_window_rect(self, x, y, width, height):
		user32, _wintypes = _window_api()
		handle = user32.FindWindowW(None, APP_NAME)
		if not handle:
			return {"ok": False}
		try:
			left = int(x)
			top = int(y)
			right = max(WINDOW_MIN_WIDTH, int(width))
			bottom = max(WINDOW_MIN_HEIGHT, int(height))
		except (TypeError, ValueError):
			return {"ok": False}
		swp_nozorder = 0x0004
		swp_noactivate = 0x0010
		user32.SetWindowPos(handle, None, left, top, right, bottom, swp_nozorder | swp_noactivate)
		return {"ok": True}

	def refresh_gpu(self):
		return probe()

	def _claim(self) -> bool:
		with self._lock:
			if self._busy:
				return False
			self._busy = True
			reset_cancel()
			return True

	def _release(self) -> None:
		with self._lock:
			self._busy = False

	def _start(self, page, settings):
		ids = settings.get("items") if isinstance(settings, dict) else None
		items = self._snapshot(page, ids)
		if not items:
			label = "Upscale all" if page == "upscale" else "Start"
			return {"ok": False, "error": f"Add at least one image, then press {label}."}
		if not self._claim():
			return {"ok": False, "error": "Wait for the current run to finish."}
		if page in {"tag", "pixai"}:
			try:
				captioner.unload()
			except Exception:
				log.debug("Could not unload the captioner", exc_info=True)
		if page in {"tag", "pixai", "caption"}:
			try:
				grounding.unload()
			except Exception:
				log.debug("Could not unload the grounding model", exc_info=True)
		if page == "ground":
			try:
				captioner.unload()
				wd.unload()
				pixai_engine.unload()
			except Exception:
				log.debug("Could not unload the taggers", exc_info=True)
		if page == "upscale":
			try:
				captioner.unload()
				grounding.unload()
				wd.unload()
				pixai_engine.unload()
			except Exception:
				log.debug("Could not unload the taggers", exc_info=True)
		else:
			try:
				upscale.unload()
			except Exception:
				log.debug("Could not unload the upscaler", exc_info=True)
		if page != "clothes":
			try:
				segmentation.unload()
			except Exception:
				log.debug("Could not unload the clothing parser", exc_info=True)
		else:
			try:
				captioner.unload()
				grounding.unload()
				wd.unload()
				pixai_engine.unload()
			except Exception:
				log.debug("Could not unload the other models", exc_info=True)
		self._remember(page, settings)
		threading.Thread(target=self._run_worker, args=(page, items, settings), name=f"tag-{page}", daemon=True).start()
		return {"ok": True}

	def _remember(self, page, settings) -> None:
		if page == "tag":
			mapping = {
				"model": "wd_model",
				"model2": "wd_model2",
				"general": "wd_general",
				"character": "wd_character",
				"general_mcut": "wd_general_mcut",
				"character_mcut": "wd_character_mcut",
				"merge": "wd_merge",
				"prepend": "wd_prepend",
				"append": "wd_append",
				"style": "wd_style",
				"auto": "wd_auto",
			}
		elif page == "caption":
			mapping = {
				"model": "caption_model",
				"prompt": "caption_prompt",
				"request": "caption_request",
				"temperature": "caption_temperature",
				"max_tokens": "caption_tokens",
			}
		elif page == "ground":
			mapping = {
				"quantize": "ground_quantize",
				"edge": "ground_edge",
				"max_tokens": "ground_tokens",
				"recaption": "ground_recaption",
			}
		elif page == "clothes":
			mapping = {
				"model": "clothes_model",
				"background": "clothes_background",
				"edge": "clothes_edge",
				"selection": "clothes_selection",
			}
		elif page == "upscale":
			mapping = {
				"model": "upscale_model",
				"scale": "upscale_scale",
				"creativity": "upscale_creativity",
				"overlap": "upscale_overlap",
				"tile_batch": "upscale_tile_batch",
				"polish": "upscale_polish",
				"quality": "upscale_quality",
				"max_side": "upscale_max_side",
				"format": "upscale_format",
			}
		else:
			mapping = {
				"model": "pixai_model",
				"general": "pixai_general",
				"character": "pixai_character",
				"style": "pixai_style",
				"auto": "pixai_auto",
			}
		for source, key in mapping.items():
			if source in settings:
				self.set_preference(key, settings[source])

	def _snapshot(self, page, ids=None):
		with self._lock:
			order = self._order[page]
			if isinstance(ids, list):
				wanted = {str(item_id) for item_id in ids}
				order = [item_id for item_id in order if item_id in wanted]
			return [{"id": item_id, "path": self._items[page][item_id]["path"], "source": self._items[page][item_id].get("source", "")} for item_id in order if item_id in self._items[page]]

	def _ingest(self, page, paths, sources=None):
		sources = sources or {}
		with self._lock:
			room = MAX_ITEMS - len(self._order[page])
		if room <= 0:
			return {"items": [], "warnings": [f"The gallery already has {MAX_ITEMS} images."]}
		expanded, warnings = expand_paths(paths, room)
		prepared = []
		for path in expanded:
			try:
				thumb = thumbnail(path)
			except Exception:
				warnings.append(f"Could not preview {safe_name(path)}.")
				continue
			info = image_info(path)
			source = sources.get(path) or sources.get(os.path.normpath(path)) or ""
			extra = None
			if page in {"meta", "comfy"}:
				try:
					extra = comfy.quick(path)
				except Exception as exc:
					extra = {"format": "none", "format_label": "Could not read", "error": str(exc)}
			if page == "ground":
				extra = {"caption": grounding.read_caption(path)}
			prepared.append((path, thumb, info, source, extra))
		added = []
		meta = {}
		with self._lock:
			for path, thumb, info, source, extra in prepared:
				if len(self._order[page]) >= MAX_ITEMS:
					warnings.append(f"Only {MAX_ITEMS} images fit in the gallery.")
					break
				item_id = uuid.uuid4().hex[:12]
				caption = (extra or {}).get("caption", "") if page == "ground" else ""
				self._items[page][item_id] = {"path": path, "name": safe_name(path), "source": source, "caption": caption, **info}
				self._order[page].append(item_id)
				added.append({"id": item_id, "name": safe_name(path), "thumb": thumb, "source": source, "caption": caption, **info})
				if extra is not None and page != "ground":
					meta[item_id] = extra
		return {"items": added, "warnings": warnings, "meta": meta}

	def _emit(self, payload) -> None:
		payload = dict(payload)
		with self._event_lock:
			self._event_id += 1
			payload["id"] = self._event_id
			self._events.append(payload)
		if not self._window:
			return
		script = "window.multiTagger&&window.multiTagger.onProgress(" + json.dumps(payload) + ")"
		try:
			self._window.evaluate_js(script)
		except Exception:
			log.debug("Could not push progress", exc_info=True)

	def _run_worker(self, page, items, settings) -> None:
		try:
			if page == "caption":
				engine = captioner
			elif page == "ground":
				engine = grounding
			elif page == "clothes":
				engine = segmentation
			elif page == "upscale":
				engine = upscale
			else:
				engine = wd if page == "tag" else pixai_engine

			def progress(message, fraction=None, extra=None):
				payload = {"page": page, "phase": "run", "message": message, "fraction": fraction}
				if isinstance(extra, dict):
					payload.update(extra)
					payload["phase"] = "item"
				self._emit(payload)

			from modules.runtime import INFERENCE_LOCK

			with INFERENCE_LOCK:
				outcome = engine.run(items, settings, progress)
			prompt = ""
			if page in {"tag", "pixai"} and settings.get("auto") and outcome.get("results") and not cancel_requested():
				selected = settings.get("selected")
				result = outcome["results"].get(selected) or next(iter(outcome["results"].values()))
				source = result.get("prompt_source") or ""
				if source.strip():
					self._emit({"page": page, "phase": "prompt", "message": "Writing a prompt…", "fraction": 0.92})
					prompt = prompts.generate(
						source,
						settings.get("style") or "Creative",
						progress=lambda message, fraction=None: self._emit({
							"page": page,
							"phase": "prompt",
							"message": message,
							"fraction": fraction if fraction is not None else 0.94,
						}),
					)
					result["prompt"] = prompt
			self._last_zip[page] = outcome.get("zip") or ""
			self._last_output[page] = outcome.get("output_dir") or ""
			self._emit({
				"page": page,
				"phase": "done",
				"message": "Finished.",
				"fraction": 1,
				"results": outcome.get("results") or {},
				"warnings": outcome.get("warnings") or [],
				"zip": bool(outcome.get("zip")),
				"output_dir": outcome.get("output_dir") or "",
				"prompt": prompt,
			})
		except Exception as exc:
			log.error("Tagging failed\n%s", traceback.format_exc())
			self._emit({"page": page, "phase": "error", "message": str(exc), "fraction": 0})
		finally:
			self._release()

	def _prompt_worker(self, text, style) -> None:
		try:
			self._emit({"page": "prompt", "phase": "prompt", "message": "Loading the prompt model…", "fraction": 0.05})

			def on_token(value):
				self._emit({"page": "prompt", "phase": "token", "text": value})

			result = prompts.generate(
				text,
				style,
				progress=lambda message, fraction=None: self._emit({
					"page": "prompt",
					"phase": "prompt",
					"message": message,
					"fraction": fraction if fraction is not None else 0.2,
				}),
				on_token=on_token,
			)
			self._emit({"page": "prompt", "phase": "prompt-done", "message": "Prompt ready.", "text": result, "fraction": 1})
		except Exception as exc:
			log.error("Prompt failed\n%s", traceback.format_exc())
			self._emit({"page": "prompt", "phase": "error", "message": str(exc)})
		finally:
			self._release()


def cancel_requested() -> bool:
	from modules.runtime import cancelled

	return cancelled()


def _listen_for_show(api: DesktopApi, stop: threading.Event) -> None:
	kernel = _kernel32()
	event = kernel.CreateEventW(None, False, False, SHOW_EVENT)
	if not event:
		return
	try:
		while not stop.is_set():
			if kernel.WaitForSingleObject(event, 400) == 0 and not stop.is_set():
				try:
					api._window.show()
					api._window.restore()
				except Exception:
					pass
	finally:
		kernel.CloseHandle(event)


def _fit_window(saved: dict) -> tuple[int, int, int | None, int | None]:
	"""Keep a remembered window inside the primary screen's work area."""
	try:
		from ctypes import wintypes

		rect = wintypes.RECT()
		if not ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
			return saved["width"], saved["height"], saved["x"], saved["y"]
		work_width = max(WINDOW_MIN_WIDTH, rect.right - rect.left)
		work_height = max(WINDOW_MIN_HEIGHT, rect.bottom - rect.top)
		x, y = saved["x"], saved["y"]
		if x is not None and not (rect.left <= x < rect.right):
			# The saved window belongs to another monitor. Do not pull it here.
			return saved["width"], saved["height"], x, y
		width = min(saved["width"], work_width - 20)
		height = min(saved["height"], work_height - 20)
		width = max(WINDOW_MIN_WIDTH, width)
		height = max(WINDOW_MIN_HEIGHT, height)
		if x is None or y is None:
			x = rect.left + max(0, (work_width - width) // 2)
			y = rect.top + max(0, (work_height - height) // 2)
		else:
			x = min(max(rect.left, x), max(rect.left, rect.right - width))
			y = min(max(rect.top, y), max(rect.top, rect.bottom - height))
		return width, height, x, y
	except Exception:
		return saved["width"], saved["height"], saved["x"], saved["y"]


def main() -> int:
	if "--check" in sys.argv:
		attach_console()
	configure_logging()
	if "--check" in sys.argv:
		payload = json.dumps({"app": str(app_dir()), "models": str(models_dir()), "gpu": probe()}, indent=2)
		if sys.stdout is not None:
			print(payload)
		else:
			try:
				ctypes.windll.user32.MessageBoxW(None, payload, "MultiTagger check", 0x40)
			except Exception:
				log.info("Check result\n%s", payload)
		return 0

	_mutex, already = acquire_singleton()
	if already and "--check" not in sys.argv:
		signal_running_instance()
		return 0

	show_startup_banner()

	api = DesktopApi()
	if wants_browser(sys.argv[1:], api):
		return _run_browser(api, sys.argv[1:])

	import webview

	saved = api.window_preferences()
	saved_width, saved_height, saved_x, saved_y = _fit_window(saved)
	icon = resource_dir() / "MultiTagger.ico"
	window = webview.create_window(
		APP_NAME,
		str(resource_dir() / "desktop_ui" / "index.html"),
		js_api=api,
		width=saved_width,
		height=saved_height,
		x=saved_x,
		y=saved_y,
		min_size=(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT),
		frameless=True,
		easy_drag=False,
		shadow=True,
		background_color=api.canvas(),
		text_select=True,
		maximized=saved["maximized"],
	)
	api.attach(window)
	api._maximized = bool(saved["maximized"])
	window.events.closed += api.on_closed
	window.events.resized += api.on_resized
	window.events.moved += api.on_moved
	window.events.maximized += api.on_maximized
	window.events.restored += api.on_restored
	stop_listen = threading.Event()
	threading.Thread(target=_listen_for_show, args=(api, stop_listen), name="singleton-show", daemon=True).start()

	def warm_gpu():
		if not saved["maximized"]:
			try:
				window.resize(saved_width, saved_height)
			except Exception:
				log.debug("Could not restore the saved window size", exc_info=True)
		api._start_probe()

	window.events.loaded += warm_gpu
	api.start_server_if_enabled()
	webview.start(gui="edgechromium", debug="--debug-ui" in sys.argv, icon=str(icon) if icon.exists() else None)
	stop_listen.set()
	if api._server is not None:
		api._server.stop()
		api._server = None
	return 0


if __name__ == "__main__":
	raise SystemExit(main())

