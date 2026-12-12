#!/usr/bin/env python3
"""Cross-platform AntiGravity Stop Hook with continuationActive anti-deadlock protection.

Designed for AntiGravity Stop hooks (.agents/hooks.json):
- Reads JSON hook event from stdin.
- If continuationActive or stop_hook_active is True, immediately allows stop to prevent loops.
- If terminationReason is present and not NO_TOOL_CALL (e.g., USER_CANCELED, ERROR,
  MAX_INVOCATIONS), immediately allows stop.
- Runs project deterministic checks (custom --cmd commands, or auto-discovered
  scripts/workspace_doctor.py --offline --block-only and scripts/check_*.py).
- Outputs JSON to stdout:
  - {"decision": "allow"} when checks pass or safe-bypass applies
  - {"decision": "continue", "reason": "..."} to keep the agent in the loop and fix defects

macOS note: In .agents/hooks.json, use `python3 hooks/stop_check.py`.
Windows note: Use `python hooks/stop_check.py`.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


def _read_stdin_event() -> Dict[str, Any]:
    """Read optional JSON payload from stdin without failing on empty or non-JSON input."""
    if sys.stdin is None or sys.stdin.isatty():
        return {}
    if hasattr(sys.stdin, "reconfigure"):
        try:
            sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        except OSError:
            pass
    try:
        raw = sys.stdin.read().strip()
    except OSError:
        return {}
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _discover_default_commands(project_root: Path) -> List[List[str]]:
    """Auto-discover deterministic verification scripts under project_root/scripts/."""
    commands: List[List[str]] = []
    scripts_dir = project_root / "scripts"
    if not scripts_dir.is_dir():
        return commands

    doctor = scripts_dir / "workspace_doctor.py"
    if doctor.is_file():
        commands.append([sys.executable, str(doctor), "--offline", "--block-only"])

    for checker in sorted(scripts_dir.glob("check_*.py")):
        if checker.is_file():
            commands.append([sys.executable, str(checker)])

    return commands


def run_ag_stop_checks(
    project_root: Path,
    event: Dict[str, Any],
    custom_commands: Optional[List[List[str]]] = None,
    timeout: float = 120.0,
) -> Dict[str, Any]:
    """Evaluate AntiGravity Stop Hook checks and return stdout JSON contract."""
    if bool(event.get("continuationActive")) or bool(event.get("stop_hook_active")):
        return {"decision": "allow"}

    term_reason = str(event.get("terminationReason") or "").strip()
    if term_reason and term_reason != "NO_TOOL_CALL":
        return {"decision": "allow"}

    commands = (
        custom_commands
        if custom_commands is not None
        else _discover_default_commands(project_root)
    )
    if not commands:
        return {"decision": "allow"}

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"

    failures: List[str] = []
    for cmd in commands:
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(project_root),
                capture_output=True,
                timeout=timeout,
                env=env,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            failures.append(f"- 指令無法執行（{' '.join(cmd)}）：{exc}")
            continue

        if proc.returncode != 0:
            stdout_txt = proc.stdout.decode("utf-8", errors="replace").strip()
            stderr_txt = proc.stderr.decode("utf-8", errors="replace").strip()
            combined = "\n".join(part for part in (stdout_txt, stderr_txt) if part)
            snippet = combined[:1200] if combined else "(無輸出)"
            failures.append(
                f"- 檢核未通過（exit={proc.returncode}）：{' '.join(cmd)}\n  詳細輸出：\n  "
                + snippet.replace("\n", "\n  ")
            )

    if failures:
        reason = (
            "[STOP HOOK 攔截] 專案檢核尚未通過，請先修復以下缺陷後再收工：\n"
            + "\n".join(failures)
            + "\n（若屬外部受阻無法立即修復，請將原因寫入 handoff.md「受阻／等外部條件」區後再結束。）"
        )
        return {"decision": "continue", "reason": reason}

    return {"decision": "allow"}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AntiGravity Stop Hook deterministic checker with anti-deadlock guard"
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Project root directory (default: two levels above .agents/hooks/)",
    )
    parser.add_argument(
        "--cmd",
        action="append",
        default=None,
        help="Explicit check command string (repeatable). Overrides auto-discovery.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Per-command timeout in seconds (default: 120)",
    )
    args = parser.parse_args()

    event = _read_stdin_event()
    custom_cmds: Optional[List[List[str]]] = None
    if args.cmd:
        is_win = sys.platform == "win32"
        custom_cmds = []
        for c in args.cmd:
            parts = shlex.split(c, posix=not is_win)
            if is_win:
                parts = [
                    p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in ("'", '"') else p
                    for p in parts
                ]
            custom_cmds.append(parts)

    result = run_ag_stop_checks(
        project_root=args.root.resolve(),
        event=event,
        custom_commands=custom_cmds,
        timeout=args.timeout,
    )
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
