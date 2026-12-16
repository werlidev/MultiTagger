"""ONNX Runtime session setup. CUDA is tried first and CPU is the fallback."""

from __future__ import annotations

import logging
import os
import platform
import re
import subprocess
import sys
import threading
from pathlib import Path

log = logging.getLogger("multitagger.runtime")

INFERENCE_LOCK = threading.RLock()
CANCEL = threading.Event()

_DLL_DIRS: list[str] = []
_DLL_HANDLES: list = []
_PREPARED = False
_PROBE = {"providers": [], "cuda": False, "device": "", "note": "Checking the GPU…"}


def cancel():
    CANCEL.set()


def cancelled() -> bool:
    return CANCEL.is_set()


def reset_cancel() -> None:
    CANCEL.clear()


def _add_dll_dir(path: Path) -> None:
    if not path.is_dir():
        return
    text = str(path)
    if text in _DLL_DIRS:
        return
    _DLL_DIRS.append(text)
    if hasattr(os, "add_dll_directory"):
        try:
            # The handle keeps the directory registered; dropping it unregisters it again.
            _DLL_HANDLES.append(os.add_dll_directory(text))
        except OSError:
            log.debug("Could not add DLL directory %s", text, exc_info=True)
    os.environ["PATH"] = text + os.pathsep + os.environ.get("PATH", "")


def cuda_search_dirs() -> list[Path]:
    dirs: list[Path] = []
    if getattr(sys, "frozen", False):
        root = Path(sys.executable).resolve().parent
        bundled = Path(getattr(sys, "_MEIPASS", root))
        dirs.extend([root / "cuda", bundled / "cuda", root, bundled])
    else:
        dirs.append(Path(__file__).resolve().parent.parent / "cuda")
    try:
        import torch

        lib = Path(torch.__file__).resolve().parent / "lib"
        dirs.append(lib)
    except Exception:
        pass
    try:
        import site

        for base in site.getsitepackages() + [site.getusersitepackages()]:
            nvidia = Path(base) / "nvidia"
            if nvidia.is_dir():
                dirs.extend(path for path in nvidia.rglob("bin") if path.is_dir())
                dirs.extend(path.parent for path in nvidia.rglob("*.dll"))
    except Exception:
        log.debug("NVIDIA package scan failed", exc_info=True)
    unique = []
    seen = set()
    for path in dirs:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved in seen or not resolved.is_dir():
            continue
        seen.add(resolved)
        unique.append(resolved)
    return unique


def prepare_cuda() -> None:
    """Make CUDA/cuDNN DLLs visible before the CUDA provider is loaded."""
    global _PREPARED
    if _PREPARED:
        return
    _PREPARED = True
    for folder in cuda_search_dirs():
        _add_dll_dir(folder)
    try:
        import onnxruntime as ort

        if hasattr(ort, "preload_dlls"):
            for folder in cuda_search_dirs():
                if any(folder.glob("cudart64*.dll")) or any(folder.glob("cublas64*.dll")):
                    try:
                        ort.preload_dlls(directory=str(folder))
                        log.info("Preloaded CUDA DLLs from %s", folder)
                        break
                    except Exception:
                        log.debug("preload_dlls failed for %s", folder, exc_info=True)
            else:
                try:
                    ort.preload_dlls()
                except Exception:
                    log.debug("Default preload_dlls failed", exc_info=True)
    except Exception:
        log.debug("ONNX Runtime is not importable yet", exc_info=True)


def _run(command, timeout: float = 5.0):
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        return None


def _nvidia_rows() -> list[list[str]]:
    completed = _run(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.used,memory.free,driver_version",
            "--format=csv,noheader,nounits",
        ]
    )
    if not completed or completed.returncode != 0:
        return []
    rows = []
    for line in (completed.stdout or "").strip().splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) >= 5:
            rows.append(parts)
    return rows


def _number(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _cuda_version() -> str:
    torch = sys.modules.get("torch")
    if torch is not None:
        version = getattr(getattr(torch, "version", None), "cuda", None)
        if version:
            return str(version)
    completed = _run(["nvidia-smi"])
    if completed and completed.returncode == 0:
        match = re.search(r"CUDA Version:\s*([\d.]+)", completed.stdout or "")
        if match:
            return match.group(1)
    return ""


def _torch_info() -> tuple[str, str]:
    torch = sys.modules.get("torch")
    if torch is None:
        try:
            import torch  # noqa: F401
        except Exception:
            return "", ""
    version = getattr(torch, "__version__", "") or ""
    cuda = str(getattr(getattr(torch, "version", None), "cuda", "") or "")
    return version, cuda


def _gpu_name() -> str:
    rows = _nvidia_rows()
    if rows:
        return rows[0][0]
    torch = sys.modules.get("torch")
    if torch is None:
        try:
            import torch
        except Exception:
            return ""
    try:
        if torch.cuda.is_available():
            return torch.cuda.get_device_name(0)
    except Exception:
        pass
    return ""


def _gpu_memory_from_torch() -> dict:
    torch = sys.modules.get("torch")
    if torch is None:
        return {}
    try:
        if not torch.cuda.is_available():
            return {}
        free, total = torch.cuda.mem_get_info(0)
        return {
            "total": int(total // (1024 * 1024)),
            "free": int(free // (1024 * 1024)),
            "used": int((total - free) // (1024 * 1024)),
        }
    except Exception:
        return {}


def _cpu_name() -> str:
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                value, _kind = winreg.QueryValueEx(key, "ProcessorNameString")
                if value:
                    return str(value).strip()
        except (OSError, ImportError, ValueError):
            pass
    return platform.processor() or platform.machine() or ""


def _ram_total_gb():
    if os.name == "nt":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return round(status.ullTotalPhys / (1024**3), 1)
        except Exception:
            pass
    try:
        import shutil

        return round(shutil.disk_usage("/").total / (1024**3), 1)
    except Exception:
        return None


def probe() -> dict:
    global _PROBE
    prepare_cuda()
    rows = _nvidia_rows()
    gpu = {"name": "", "total": None, "used": None, "free": None, "driver": ""}
    if rows:
        gpu = {
            "name": rows[0][0],
            "total": _number(rows[0][1]),
            "used": _number(rows[0][2]),
            "free": _number(rows[0][3]),
            "driver": rows[0][4],
        }
    else:
        memory = _gpu_memory_from_torch()
        gpu["name"] = _gpu_name()
        gpu.update(memory)
    torch_version, torch_cuda = _torch_info()
    cuda_version = torch_cuda or _cuda_version()
    device = gpu["name"]
    try:
        import onnxruntime as ort

        providers = list(ort.get_available_providers())
        ort_version = getattr(ort, "__version__", "")
        cuda = "CUDAExecutionProvider" in providers
        note = "CUDA provider is installed." if cuda else "CUDA provider is not in this build. Tagging will use the CPU."
        if device:
            note = f"{device}. {note}"
        _PROBE = {
            "providers": providers,
            "cuda": cuda,
            "device": device,
            "name": device,
            "vram_total": gpu["total"],
            "vram_used": gpu["used"],
            "vram_free": gpu["free"],
            "driver": gpu["driver"],
            "cuda_version": cuda_version,
            "ort_version": ort_version,
            "torch_version": torch_version,
            "torch_cuda": torch_cuda,
            "cpu": _cpu_name(),
            "ram_gb": _ram_total_gb(),
            "os": f"{platform.system()} {platform.release()}".strip(),
            "python": platform.python_version(),
            "note": note,
        }
    except Exception as exc:
        _PROBE = {
            "providers": [],
            "cuda": False,
            "device": device,
            "name": device,
            "vram_total": gpu["total"],
            "vram_used": gpu["used"],
            "vram_free": gpu["free"],
            "driver": gpu["driver"],
            "cuda_version": cuda_version,
            "ort_version": "",
            "torch_version": torch_version,
            "torch_cuda": torch_cuda,
            "cpu": _cpu_name(),
            "ram_gb": _ram_total_gb(),
            "os": f"{platform.system()} {platform.release()}".strip(),
            "python": platform.python_version(),
            "note": f"ONNX Runtime failed to load: {exc}",
        }
    return dict(_PROBE)


def provider_status() -> dict:
    return dict(_PROBE)


def quick_info() -> dict:
    """Fast startup summary that never imports torch or onnxruntime."""
    rows = _nvidia_rows()
    gpu = {"name": "", "total": None, "used": None, "free": None, "driver": ""}
    if rows:
        gpu = {
            "name": rows[0][0],
            "total": _number(rows[0][1]),
            "used": _number(rows[0][2]),
            "free": _number(rows[0][3]),
            "driver": rows[0][4],
        }
    return {
        "name": gpu["name"],
        "vram_total": gpu["total"],
        "vram_used": gpu["used"],
        "vram_free": gpu["free"],
        "driver": gpu["driver"],
        "cuda_version": _cuda_version(),
        "cpu": _cpu_name(),
        "ram_gb": _ram_total_gb(),
        "os": f"{platform.system()} {platform.release()}".strip(),
        "python": platform.python_version(),
    }


def create_session(model_path):
    prepare_cuda()
    import onnxruntime as ort

    options = ort.SessionOptions()
    cores = os.cpu_count() or 2
    options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    options.intra_op_num_threads = max(1, min(4, cores))
    options.inter_op_num_threads = 1
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    options.enable_mem_pattern = True
    options.enable_cpu_mem_arena = True

    available = ort.get_available_providers()
    cuda = (
        "CUDAExecutionProvider",
        {
            "device_id": 0,
            "arena_extend_strategy": "kNextPowerOfTwo",
            "gpu_mem_limit": 4 * 1024 * 1024 * 1024,
            "cudnn_conv_algo_search": "EXHAUSTIVE",
            "do_copy_in_default_stream": True,
        },
    )
    attempts = []
    if "CUDAExecutionProvider" in available:
        attempts.append([cuda, "CPUExecutionProvider"])
    attempts.append(["CPUExecutionProvider"])

    last_error = None
    for providers in attempts:
        try:
            session = ort.InferenceSession(str(model_path), options, providers=providers)
            log.info("Loaded %s with %s", Path(model_path).name, session.get_providers())
            return session
        except Exception as exc:
            last_error = exc
            log.warning("Session failed with %s: %s", providers, exc)
    raise RuntimeError(f"Could not load {model_path}: {last_error}")


def release_cuda_cache() -> None:
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
