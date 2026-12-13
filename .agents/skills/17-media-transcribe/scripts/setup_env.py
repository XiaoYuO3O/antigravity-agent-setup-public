#!/usr/bin/env python3
"""Provision an isolated uv virtual environment for 17-media-transcribe (stdlib only)."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def resolve_venv_dir(override: str | None = None) -> Path:
    """Return the isolated venv path outside any Git repo or cloud-sync folder."""
    raw = override or os.environ.get("MEDIA_TRANSCRIBE_VENV", "").strip()
    if raw:
        return Path(raw).expanduser().resolve()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        return base / "media-transcribe-venv"
    return Path.home() / ".local" / "share" / "media-transcribe-venv"


def venv_python_path(venv_dir: Path) -> Path:
    """Return the Python executable inside the given virtual environment."""
    if sys.platform == "win32":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def has_nvidia_gpu() -> bool:
    """Detect whether an NVIDIA GPU is accessible via nvidia-smi."""
    if sys.platform == "darwin":
        return False
    smi = shutil.which("nvidia-smi")
    if not smi:
        return False
    try:
        res = subprocess.run(
            [smi, "--query-gpu=name", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
        return res.returncode == 0 and bool(res.stdout.strip())
    except OSError:
        return False


def _run(cmd: list[str]) -> int:
    print(f"[CMD] {' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, check=False).returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install isolated uv venv for 17-media-transcribe."
    )
    parser.add_argument(
        "--mode",
        choices=("auto", "cuda", "cpu"),
        default="auto",
        help="Target acceleration mode (default: auto-detect NVIDIA GPU).",
    )
    parser.add_argument(
        "--venv-dir",
        type=str,
        default=None,
        help="Custom venv path (defaults to LOCALAPPDATA/media-transcribe-venv or ~/.local/share/media-transcribe-venv).",
    )
    parser.add_argument(
        "--python",
        type=str,
        default=None,
        help="Optional Python version passed to `uv venv --python` (e.g., 3.12).",
    )
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="Remove existing venv and recreate from scratch.",
    )
    args = parser.parse_args(argv)

    uv_bin = shutil.which("uv")
    if not uv_bin:
        print("[錯誤] 找不到 `uv`，請先安裝 uv 後再執行。", file=sys.stderr)
        return 2

    mode = args.mode
    if mode == "auto":
        mode = "cuda" if has_nvidia_gpu() else "cpu"
        print(f"[INFO] 自動偵測加速模式：{mode}")
    elif mode == "cuda" and sys.platform == "darwin":
        print("[警告] macOS 不支援 NVIDIA CUDA，自動改用 cpu 模式。", file=sys.stderr)
        mode = "cpu"

    venv_dir = resolve_venv_dir(args.venv_dir)
    if args.recreate and venv_dir.exists():
        print(f"[INFO] 移除既有隔離環境：{venv_dir}")
        shutil.rmtree(venv_dir)

    py_exe = venv_python_path(venv_dir)
    if not py_exe.is_file():
        venv_dir.parent.mkdir(parents=True, exist_ok=True)
        cmd = [uv_bin, "venv", str(venv_dir)]
        if args.python:
            cmd.extend(["--python", args.python])
        if _run(cmd) != 0 or not py_exe.is_file():
            print("[錯誤] 建立 uv 虛擬環境失敗。", file=sys.stderr)
            return 1

    packages = ["faster-whisper", "opencc-python-reimplemented"]
    if mode == "cuda":
        packages.extend(["nvidia-cublas-cu12", "nvidia-cudnn-cu12"])

    install_cmd = [uv_bin, "pip", "install", "--python", str(py_exe), *packages]
    if _run(install_cmd) != 0:
        print("[錯誤] 安裝 Python 套件失敗。", file=sys.stderr)
        return 1

    verify_code = (
        "import os, sys, site\n"
        "from pathlib import Path\n"
        "if sys.platform == 'win32':\n"
        "    roots = [Path(sys.prefix), *(Path(p) for p in site.getsitepackages())]\n"
        "    for r in roots:\n"
        "        for d in sorted(r.glob('nvidia/*/bin')):\n"
        "            if d.is_dir():\n"
        "                os.add_dll_directory(str(d))\n"
        "                os.environ['PATH'] = str(d) + os.pathsep + os.environ.get('PATH', '')\n"
        "import ctranslate2, faster_whisper, opencc\n"
        "print('faster_whisper OK; cuda_devices =', ctranslate2.get_cuda_device_count())\n"
    )
    if _run([str(py_exe), "-c", verify_code]) != 0:
        print("[錯誤] 套件安裝後匯入驗證失敗。", file=sys.stderr)
        return 1

    print(f"[OK] 隔離環境建置完成：{venv_dir}（mode={mode}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
