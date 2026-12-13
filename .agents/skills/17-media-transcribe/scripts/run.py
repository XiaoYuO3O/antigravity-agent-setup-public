#!/usr/bin/env python3
"""Launcher wrapper that runs transcribe_media.py inside the isolated uv venv (stdlib only)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from setup_env import resolve_venv_dir, venv_python_path  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    venv_dir = resolve_venv_dir()
    py_exe = venv_python_path(venv_dir)
    if not py_exe.is_file():
        setup_script = SCRIPTS_DIR / "setup_env.py"
        print(
            f"[錯誤] 尚未建置隔離環境：{venv_dir}\n"
            f"請先執行：python \"{setup_script}\"",
            file=sys.stderr,
        )
        return 2

    target = SCRIPTS_DIR / "transcribe_media.py"
    res = subprocess.run([str(py_exe), str(target), *args], check=False)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
