#!/usr/bin/env python3
"""Cross-platform Stop Hook template with stop_hook_active anti-deadlock protection.

Designed for Claude Code Stop hooks (and callable standalone in CI / end-work checks):
- Reads JSON hook event from stdin.
- If event["stop_hook_active"] is True, immediately exits 0 to prevent infinite loops.
- Runs project deterministic checks (custom --cmd commands, or auto-discovered
  scripts/workspace_doctor.py --offline --block-only and scripts/check_*.py).
- Exits 0 when all checks pass.
- Prints actionable failure reasons to stderr and exits 2 to block premature stop
  when any check fails.

macOS note: In .claude/settings.json, use `python3 .claude/hooks/stop_check.py`.
Windows note: Use `python .claude/hooks/stop_check.py`.
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any


def _read_stdin_event() -> dict[str, Any]:
    """Read optional JSON payload from stdin without failing on empty or non-JSON input."""
    if sys.stdin is None or sys.stdin.isatty():
        return {}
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


def _discover_default_commands(project_root: Path) -> list[list[str]]:
    """Auto-discover deterministic verification scripts under project_root/scripts/."""
    commands: list[list[str]] = []
    scripts_dir = project_root / "scripts"
    if not scripts_dir.is_dir():
        return commands

    doctor = scripts_dir / "workspace_doctor.py"
    if doctor.is_file():
        # Use --block-only so normal uncommitted edits (exit 1 warning) do NOT false-block stopping;
        # genuine blocking issues (cloud-drive .git, stale .lock, tracked secrets) still return exit 2.
        commands.append([sys.executable, str(doctor), "--offline", "--block-only"])

    for checker in sorted(scripts_dir.glob("check_*.py")):
        if checker.is_file():
            commands.append([sys.executable, str(checker)])

    return commands


def run_stop_checks(
    project_root: Path,
    event: dict[str, Any],
    custom_commands: list[list[str]] | None = None,
    timeout: float = 120.0,
) -> tuple[int, str]:
    """Evaluate Stop Hook checks.

    Returns:
        (exit_code, stderr_message)
        exit_code == 0 -> allow stop
        exit_code == 2 -> block stop with actionable defect list on stderr
    """
    # Anti-deadlock guard (Five-Layer Engineering Ch.3 p. 43):
    # If this Stop Hook already blocked once in the current stop cycle, allow through.
    if bool(event.get("stop_hook_active")):
        return 0, ""

    commands = custom_commands if custom_commands is not None else _discover_default_commands(project_root)
    if not commands:
        return 0, ""

    failures: list[str] = []
    for cmd in commands:
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(project_root),
                capture_output=True,
                timeout=timeout,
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
        msg = (
            "[STOP HOOK 攔截] 專案檢核尚未通過，請先修復以下缺陷後再收工：\n"
            + "\n".join(failures)
            + "\n（若屬外部受阻無法立即修復，請將原因寫入 handoff.md「受阻／等外部條件」區後再結束。）"
        )
        return 2, msg

    return 0, ""


def main() -> int:
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Stop Hook deterministic checker with anti-deadlock guard")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Project root directory (default: two levels above .claude/hooks/)",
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
    custom_cmds: list[list[str]] | None = None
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

    code, err_msg = run_stop_checks(
        project_root=args.root.resolve(),
        event=event,
        custom_commands=custom_cmds,
        timeout=args.timeout,
    )
    if err_msg:
        print(err_msg, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
