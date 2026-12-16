"""Download model files into models/ only when a run actually needs them."""

from __future__ import annotations

import logging
from pathlib import Path

from modules.paths import repo_folder

log = logging.getLogger("multitagger.download")

WD_FILES = ("model.onnx", "selected_tags.csv")


def _existing(folder: Path, name: str) -> Path | None:
    direct = folder / name
    if direct.is_file() and direct.stat().st_size > 0:
        return direct
    matches = [path for path in folder.rglob(name) if path.is_file() and path.stat().st_size > 0 and ".cache" not in path.parts]
    return matches[0] if matches else None


def model_ready(kind: str, repo_id: str, filenames: tuple[str, ...]) -> bool:
    folder = repo_folder(kind, repo_id)
    required = tuple(name for name in filenames if name != "thresholds.csv")
    return all(_existing(folder, name) for name in required)


def ensure_files(kind: str, repo_id: str, filenames: tuple[str, ...], progress=None) -> dict[str, Path]:
    """Download any missing files. Already-present files are not fetched again."""
    folder = repo_folder(kind, repo_id)
    found = {name: _existing(folder, name) for name in filenames}
    missing = [name for name, path in found.items() if path is None and name != "thresholds.csv"]
    optional = [name for name, path in found.items() if path is None and name == "thresholds.csv"]
    if not missing and not optional:
        return {name: path for name, path in found.items() if path is not None}

    from huggingface_hub import hf_hub_download

    label = repo_id.split("/")[-1]

    def _fetch(name: str, required: bool) -> Path | None:
        if progress:
            progress(f"Downloading {label} / {name}")
        kwargs = {"repo_id": repo_id, "filename": name, "local_dir": str(folder)}
        try:
            try:
                hf_hub_download(**kwargs, local_dir_use_symlinks=False)
            except TypeError:
                hf_hub_download(**kwargs)
        except Exception:
            if not required:
                log.info("Optional file %s was not in %s", name, repo_id)
                return None
            raise
        path = _existing(folder, name)
        if path is None and required:
            raise FileNotFoundError(f"Downloaded {name} but could not find it in {folder}")
        return path

    for name in missing:
        found[name] = _fetch(name, True)
    for name in optional:
        found[name] = _fetch(name, False)
    return {name: path for name, path in found.items() if path is not None}
