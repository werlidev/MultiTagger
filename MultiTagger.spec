# -*- mode: python ; coding: utf-8 -*-
"""Windowed onedir build: ONNX taggers plus the Qwen captioner on torch/transformers."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

root = Path(SPECPATH)
site = root / ".venv" / "Lib" / "site-packages"
icon = root / "MultiTagger.ico"

binaries = []
binaries += collect_dynamic_libs("onnxruntime")
binaries += collect_dynamic_libs("cv2")

# onnxruntime_providers_cuda.dll imports exactly these: cublasLt64_11, cublas64_11,
# cudnn64_8 (plus its infer libraries), cufft64_10 and cudart64_110.
cuda_dlls = {
    "cublas64_11.dll": site / "torch" / "lib",
    "cublasLt64_11.dll": site / "torch" / "lib",
    "cudart64_110.dll": site / "torch" / "lib",
    "cufft64_10.dll": site / "torch" / "lib",
    "zlibwapi.dll": site / "torch" / "lib",
    "cudnn64_8.dll": site / "nvidia" / "cudnn" / "bin",
    "cudnn_ops_infer64_8.dll": site / "nvidia" / "cudnn" / "bin",
    "cudnn_cnn_infer64_8.dll": site / "nvidia" / "cudnn" / "bin",
    "cudnn_adv_infer64_8.dll": site / "nvidia" / "cudnn" / "bin",
}
for name, folder in cuda_dlls.items():
    source = folder / name
    if source.is_file():
        binaries.append((str(source), "cuda"))

datas = [
    (str(root / "desktop_ui"), "desktop_ui"),
    (str(root / "vendor"), "vendor"),
    (str(icon), "."),
]
datas += collect_data_files("onnxruntime")
datas += collect_data_files("transformers")

hidden = []
hidden += collect_submodules(
    "onnxruntime",
    filter=lambda name: not name.startswith(("onnxruntime.quantization", "onnxruntime.tools", "onnxruntime.transformers")),
)
hidden += collect_submodules("onnx")
hidden += collect_submodules("huggingface_hub")
hidden += collect_submodules("safetensors")
hidden += collect_submodules("accelerate")
hidden += collect_submodules("diffusers")
hidden += collect_submodules("gguf")
hidden += collect_submodules("kandinsky_image_sr")
hidden += collect_submodules("google.protobuf")
hidden += collect_submodules("transformers.models.segformer")
hidden += [
    "PIL",
    "PIL.ImageGrab",
    "cv2",
    "pandas",
    "numpy",
    "tokenizers",
    "httpx",
    "httpcore",
    "h11",
    "anyio",
    "sniffio",
    "certifi",
    "fastapi",
    "starlette",
    "uvicorn",
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.lifespan",
    "uvicorn.lifespan.off",
    "webview.platforms.winforms",
    "webview.platforms.win32",
    "modules.video_processor",
    "modules.classifyTags",
    "modules.wd",
    "modules.pixai_engine",
    "modules.captioner",
    "modules.caption_prompts",
    "modules.grounding",
    "modules.prompts",
    "modules.segmentation",
    "modules.upscale",
    "modules.comfy",
    "modules.download",
    "modules.gallery",
    "modules.links",
    "modules.paths",
    "modules.runtime",
    "modules.server",
]

a = Analysis(
    ["app.py"],
    pathex=[str(root), str(root / "vendor")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    hookspath=[str(root / "hooks")],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tensorflow", "gradio", "matplotlib", "scipy"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=None)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MultiTagger",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(icon) if icon.exists() else None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="MultiTagger",
)
