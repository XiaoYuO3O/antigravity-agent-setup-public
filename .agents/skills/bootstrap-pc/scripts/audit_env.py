#!/usr/bin/env python3
"""Cross-platform read-only environment auditor for bootstrap-pc.

Python 3.9+, stdlib only. Checks core required tools and optional per-skill tools
in a single read-only pass without exposing secrets, tokens, or personal emails.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MIN_PYTHON: Tuple[int, int] = (3, 10)  # 對齊 SKILL.md「python 3.10+」基礎必裝條件

CORE_TOOLS: Tuple[Tuple[str, List[str]], ...] = (
    ("git", ["git", "--version"]),
    ("python3", [sys.executable, "--version"]),
    ("uv", ["uv", "--version"]),
    ("node", ["node", "--version"]),
    ("npm", ["npm", "--version"]),
    ("gh", ["gh", "--version"]),
)

OPTIONAL_TOOLS: Tuple[Tuple[int, str, str, List[str]], ...] = (
    (1, "13-chezmoi", "chezmoi", ["chezmoi", "--version"]),
    (2, "05-obsidian", "obsidian", []),  # 桌面 App，無 CLI：改由 probe_obsidian() 依安裝路徑偵測
    (3, "01-notebooklm", "nlm", ["nlm", "--version"]),
    (4, "08-firebase", "firebase", ["firebase", "--version"]),
    (5, "07-supabase", "supabase", ["supabase", "--version"]),
    (6, "15-slides", "soffice", ["soffice", "--version"]),
    (7, "09-ollama", "ollama", ["ollama", "--version"]),
)


def probe_tool(cmd: List[str]) -> Dict[str, Any]:
    exe = cmd[0]
    found = exe if (exe == sys.executable) else shutil.which(exe)
    if not found:
        return {"installed": False, "version": None}
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        ver = out[0].strip()[:80] if out else "installed"
        return {"installed": True, "version": ver}
    except Exception:
        return {"installed": True, "version": "installed"}


def obsidian_app_candidates() -> List[Path]:
    home = Path.home()
    system = platform.system()
    if system == "Darwin":
        return [Path("/Applications/Obsidian.app"), home / "Applications" / "Obsidian.app"]
    if system == "Windows":
        local = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")))
        return [
            local / "Obsidian" / "Obsidian.exe",
            local / "Programs" / "Obsidian" / "Obsidian.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Obsidian" / "Obsidian.exe",
        ]
    return [Path("/usr/bin/obsidian"), Path("/opt/Obsidian/obsidian"),
            Path("/var/lib/flatpak/exports/bin/md.obsidian.Obsidian"),
            home / ".local" / "share" / "flatpak" / "exports" / "bin" / "md.obsidian.Obsidian"]


def probe_obsidian() -> Dict[str, Any]:
    """Obsidian 是桌面 App（無 `--version` CLI），改以常見安裝路徑偵測。"""
    for cand in obsidian_app_candidates():
        if cand.exists():
            return {"installed": True, "version": f"app: {cand}"}
    found = shutil.which("obsidian")
    if found:
        return {"installed": True, "version": f"app: {found}"}
    return {"installed": False, "version": None}


def check_python_package(mod_name: str) -> bool:
    try:
        __import__(mod_name)
        return True
    except Exception:
        return False


def collect_audit() -> Dict[str, Any]:
    os_name = platform.system()
    arch = platform.machine()
    core = {name: probe_tool(cmd) for name, cmd in CORE_TOOLS}
    py_ok = sys.version_info[:2] >= MIN_PYTHON
    core["python3"]["meets_min"] = py_ok
    core["python3"]["min_required"] = ".".join(map(str, MIN_PYTHON))
    optional = []
    for num, skill, tool, cmd in OPTIONAL_TOOLS:
        res = probe_obsidian() if tool == "obsidian" else probe_tool(cmd)
        optional.append({
            "id": num,
            "skill": skill,
            "tool": tool,
            "installed": res["installed"],
            "version": res["version"],
        })
    slides_py = {
        "python-pptx": check_python_package("pptx"),
        "Pillow": check_python_package("PIL"),
    }
    missing_core = [k for k, v in core.items() if not v["installed"] or v.get("meets_min") is False]
    return {
        "os": os_name,
        "arch": arch,
        "intel_mac_nlm_hint": (os_name == "Darwin" and arch == "x86_64"),
        "core": core,
        "missing_core": missing_core,
        "optional": optional,
        "slides_python_packages": slides_py,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only environment audit for bootstrap-pc")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON")
    args = parser.parse_args(argv)

    report = collect_audit()
    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print(f"=== Environment Audit ({report['os']} / {report['arch']}) ===")
    if report["intel_mac_nlm_hint"]:
        print("[HINT] Intel Mac (x86_64) 安裝 notebooklm-mcp-cli 須加 --with \"cryptography<45\"")
    print("\n[A. 基礎必裝套件]")
    for name, info in report["core"].items():
        mark = "OK  " if info["installed"] else "MISS"
        ver = info["version"] or "未安裝"
        if info.get("meets_min") is False:
            mark = "OLD "
            ver = f"{ver}（低於 {info['min_required']}+，可用 `uv python install 3.12` 安裝新版）"
        print(f"  [{mark}] {name:<10} {ver}")

    print("\n[B. 選配套件菜單]")
    for item in report["optional"]:
        mark = "OK  " if item["installed"] else "MISS"
        ver = item["version"] or "未安裝"
        print(f"  [{mark}] ({item['id']}) {item['tool']:<10} ({item['skill']}) -> {ver}")

    pptx_ok = report["slides_python_packages"]["python-pptx"]
    pil_ok = report["slides_python_packages"]["Pillow"]
    print(f"\n[15-slides Python 套件] python-pptx={'OK' if pptx_ok else 'MISS'}, Pillow={'OK' if pil_ok else 'MISS'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
