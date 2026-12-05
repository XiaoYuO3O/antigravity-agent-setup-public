#!/usr/bin/env python3
"""Cross-platform read-only NotebookLM CLI/MCP diagnostic helper.

Python 3.9+, stdlib only. Works on both macOS/Linux and Windows without
leaking cookies, tokens, account emails, or private notebook titles.
Exit codes:
  0 = CLI installed and auth valid
  1 = CLI missing or auth invalid / needs user login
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
from typing import Any, Dict, List, Optional


def run_cmd(cmd: List[str], timeout: int = 12) -> Dict[str, Any]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
            check=False,
        )
        return {
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "").strip(),
            "stderr": (proc.stderr or "").strip(),
        }
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stdout": "", "stderr": "timeout", "timeout": True}
    except Exception as exc:
        return {"returncode": -1, "stdout": "", "stderr": str(exc)}


def detect_mcp_configs() -> List[Dict[str, Any]]:
    home = Path.home()
    candidates = [
        home / ".gemini" / "antigravity" / "mcp_config.json",
        home / ".gemini" / "config" / "mcp_config.json",
        home / ".claude.json",
    ]
    results = []
    for fp in candidates:
        if not fp.exists():
            continue
        try:
            # utf-8-sig：Windows PowerShell 寫入的 JSON 常帶 BOM，不可誤判為未設定
            data = json.loads(fp.read_text(encoding="utf-8-sig", errors="replace"))
        except Exception:
            results.append({"file": str(fp), "configured": False, "error": "invalid_json"})
            continue
        servers = data.get("mcpServers", {})
        found_keys = []
        if isinstance(servers, dict):
            for k, cfg in servers.items():
                if not isinstance(cfg, dict):
                    continue
                cmd_str = " ".join([str(cfg.get("command", ""))] + [str(a) for a in cfg.get("args", [])])
                if "notebooklm-mcp" in cmd_str or "notebooklm" in k.lower():
                    found_keys.append(k)
        results.append({"file": str(fp), "configured": bool(found_keys), "servers": found_keys})
    return results


def diagnose() -> Dict[str, Any]:
    nlm_path = shutil.which("nlm")
    mcp_path = shutil.which("notebooklm-mcp")
    cli_version = None
    auth_valid = False
    auth_timeout = False

    if nlm_path:
        v = run_cmd(["nlm", "--version"])
        if v["returncode"] == 0 and v["stdout"]:
            cli_version = v["stdout"].splitlines()[0][:80]
        # login --check 會實際連線 NotebookLM（含儲存區協調），常超過 12 秒，需放寬並區分逾時
        chk = run_cmd(["nlm", "login", "--check"], timeout=60)
        auth_valid = (chk["returncode"] == 0)
        auth_timeout = bool(chk.get("timeout"))

    return {
        "os": platform.system(),
        "arch": platform.machine(),
        "nlm_installed": bool(nlm_path),
        "mcp_binary_installed": bool(mcp_path),
        "cli_version": cli_version,
        "auth_valid": auth_valid,
        "auth_timeout": auth_timeout,
        "mcp_configs": detect_mcp_configs(),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Cross-platform read-only NotebookLM diagnostic")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON")
    args = parser.parse_args(argv)

    rep = diagnose()
    if args.as_json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(f"=== NotebookLM Diagnostic ({rep['os']} / {rep['arch']}) ===")
        print(f"  nlm CLI      : {'OK (' + str(rep['cli_version']) + ')' if rep['nlm_installed'] else 'MISS'}")
        print(f"  mcp binary   : {'OK' if rep['mcp_binary_installed'] else 'MISS'}")
        auth_label = "PASS" if rep["auth_valid"] else ("TIMEOUT（網路或服務緩慢，非必然未登入）" if rep["auth_timeout"] else "NEEDS_LOGIN")
        print(f"  auth_valid   : {auth_label}")
        for cfg in rep["mcp_configs"]:
            if cfg.get("error"):
                status = f"ERROR ({cfg['error']})"
            elif cfg.get("configured"):
                status = f"OK ({', '.join(cfg.get('servers', []))})"
            else:
                status = "NOT_CONFIGURED"
            print(f"  MCP config   : {cfg['file']} -> {status}")

    return 0 if (rep["nlm_installed"] and rep["auth_valid"]) else 1


if __name__ == "__main__":
    sys.exit(main())
