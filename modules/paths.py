"""Folders that stay next to the app, including inside a frozen build."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Writable directory beside the source tree or the executable."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_dir() -> Path:
    """Bundled files (UI, icon). Not a place for downloaded models."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def settings_dir() -> Path:
    """Preferences, logs, fonts, and wallpapers live beside the app."""
    path = app_dir() / ".settings"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir() -> Path:
    path = settings_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def wallpapers_dir() -> Path:
    path = settings_dir() / "wallpapers"
    path.mkdir(parents=True, exist_ok=True)
    return path


def preferences_file() -> Path:
    return settings_dir() / "preferences.json"


def legacy_settings_dir() -> Path:
    """The old per-user folder, used only to migrate existing settings once."""
    return Path(os.environ.get("LOCALAPPDATA") or str(Path.home())) / "MultiTagger"


def migrate_legacy_settings() -> None:
    """Copy the old LOCALAPPDATA settings into .settings beside the app."""
    legacy = legacy_settings_dir()
    target = settings_dir()
    if not legacy.is_dir():
        return
    try:
        if legacy.resolve() == target.resolve():
            return
    except OSError:
        return
    source_file = legacy / "preferences.json"
    target_file = target / "preferences.json"
    if source_file.is_file() and not target_file.exists():
        try:
            shutil.copy2(source_file, target_file)
        except OSError:
            pass
    for name in ("wallpapers", "fonts", "logs"):
        source = legacy / name
        destination = target / name
        if not source.is_dir():
            continue
        try:
            destination.mkdir(parents=True, exist_ok=True)
            for item in source.iterdir():
                if item.is_file() and not (destination / item.name).exists():
                    shutil.copy2(item, destination / item.name)
        except OSError:
            pass


def models_dir() -> Path:
    path = app_dir() / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def outputs_dir() -> Path:
    path = app_dir() / "outputs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def imports_dir() -> Path:
    path = app_dir() / "imports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def fonts_dir() -> Path:
    """Custom UI fonts live with the preferences so moving the app keeps them."""
    path = settings_dir() / "fonts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def repo_folder(kind: str, repo_id: str) -> Path:
    safe = repo_id.replace("/", "--").replace("\\", "--")
    path = models_dir() / kind / safe
    path.mkdir(parents=True, exist_ok=True)
    return path
