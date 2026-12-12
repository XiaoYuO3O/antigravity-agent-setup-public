#!/usr/bin/env python3
"""Cross-platform AntiGravity PreToolUse hook guard (Python 3.9+, stdlib only).

Implements deny -> force_ask -> allow evaluation for file tools and run_command:
- Hard-denies reading/writing .env (except .env.example), *.pem, *.key,
  *firebase-adminsdk*.json, and *service*account*.json.
- Hard-denies writing into read-only asset folders (Clipping/, 創作庫/).
- Hard-denies destructive commands (git push --force/-f, rm -rf /).
- Forces confirmation (force_ask) on high-impact commands (git push, git reset --hard,
  gh repo create, firebase deploy).
- Auto-allows only workspace-scoped safe read/write (non-sensitive, non-readonly) and
  non-chained deterministic verification commands; falls back to `ask` otherwise.

macOS note: In .agents/hooks.json, use `python3 hooks/pre_tool_guard.py`.
Windows note: Use `python hooks/pre_tool_guard.py`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

READ_TOOLS = frozenset({"read_file", "view_file"})
WRITE_TOOLS = frozenset({"edit_file", "write_file", "replace_file_content", "write_to_file"})
READONLY_DIR_NAMES = frozenset({"clipping", "創作庫"})

SERVICE_ACCOUNT_RE = re.compile(r"service[-_]?account.*\.json$", re.IGNORECASE)

DENY_CMD_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"\bgit\s+push\b.*(?:\s--force\b|\s-f\b)", re.IGNORECASE),
        "禁止執行強制推送（git push --force / -f）。",
    ),
    (
        re.compile(
            r"\brm\s+-[a-zA-Z]*(?:r[a-zA-Z]*f|f[a-zA-Z]*r)[a-zA-Z]*\s+/(?:\s|$|\*)",
            re.IGNORECASE,
        ),
        "禁止執行根目錄遞迴刪除指令（rm -rf /）。",
    ),
)

FORCE_ASK_CMD_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bgit\s+push\b", re.IGNORECASE), "推送至遠端倉庫前須人工確認。"),
    (re.compile(r"\bgit\s+reset\s+--hard\b", re.IGNORECASE), "硬重設 Git 狀態具破壞性，須人工確認。"),
    (re.compile(r"\bgh\s+repo\s+create\b", re.IGNORECASE), "建立遠端 GitHub 倉庫須人工確認名稱與權限。"),
    (re.compile(r"\bfirebase\s+deploy\b", re.IGNORECASE), "部署至 Firebase 雲端須人工確認。"),
)

SHELL_META_CHARS = (";", "&", "|", "`", "$(", ">", "<", "\n", "\r")

SAFE_VERIFY_CMD_RE = re.compile(
    r"^(?:"
    r"python3?\s+scripts/workspace_doctor\.py(?:\s|$)"
    r"|python3?\s+scripts/check_[A-Za-z0-9_.\-/]*(?:\s|$)"
    r"|python3?\s+-m\s+unittest(?:\s|$)"
    r"|pytest(?:\s|$)"
    r")"
)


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


def _extract_target_path(args: Dict[str, Any]) -> str:
    for key in ("Path", "TargetFile", "AbsolutePath", "path"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _extract_command_line(args: Dict[str, Any]) -> str:
    for key in ("CommandLine", "command_line", "command"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _is_sensitive_filename(file_path: Path) -> Optional[str]:
    name_lower = file_path.name.lower()
    env_prefix = ".env"
    if name_lower == env_prefix or (
        name_lower.startswith(env_prefix + ".") and name_lower != env_prefix + ".example"
    ):
        return f"禁止存取敏感環境變數檔：{file_path.name}"
    if file_path.suffix.lower() in {".pem", ".key"}:
        return f"禁止存取私鑰憑證檔：{file_path.name}"
    if "firebase-adminsdk" in name_lower and name_lower.endswith(".json"):
        return f"禁止存取 Firebase Admin SDK 私鑰：{file_path.name}"
    if SERVICE_ACCOUNT_RE.search(name_lower):
        return f"禁止存取 Service Account 憑證檔：{file_path.name}"
    return None


def _resolve_under_root(raw_path: str, project_root: Path) -> Tuple[Path, bool]:
    p = Path(raw_path)
    if not p.is_absolute():
        p = project_root / p
    resolved = p.resolve()
    root_resolved = project_root.resolve()
    try:
        resolved.relative_to(root_resolved)
        return resolved, True
    except ValueError:
        return resolved, False


def _is_readonly_asset_path(raw_path: str, resolved_path: Path, project_root: Path) -> bool:
    root_resolved = project_root.resolve()
    parts_to_check = list(Path(raw_path).parts)
    try:
        rel = resolved_path.relative_to(root_resolved)
        parts_to_check.extend(rel.parts)
    except ValueError:
        parts_to_check.extend(resolved_path.parts)
    for part in parts_to_check:
        if part.lower() in READONLY_DIR_NAMES or part in READONLY_DIR_NAMES:
            return True
    return False


def _evaluate_file_tool(
    tool_name: str, args: Dict[str, Any], project_root: Path
) -> Dict[str, Any]:
    raw_path = _extract_target_path(args)
    if not raw_path:
        return {"decision": "ask", "reason": "未提供明確檔案路徑，交由權限策略確認。"}

    resolved_path, in_workspace = _resolve_under_root(raw_path, project_root)
    sensitive_reason = _is_sensitive_filename(resolved_path)
    if sensitive_reason:
        return {"decision": "deny", "reason": sensitive_reason}

    if tool_name in WRITE_TOOLS and _is_readonly_asset_path(
        raw_path, resolved_path, project_root
    ):
        return {
            "decision": "deny",
            "reason": "禁止修改唯讀資產目錄（Clipping/、創作庫/）。",
        }

    if not in_workspace:
        return {
            "decision": "ask",
            "reason": "目標檔案位於工作區外，請確認是否允許存取。",
        }

    return {"decision": "allow"}


def _evaluate_command_tool(args: Dict[str, Any]) -> Dict[str, Any]:
    cmd = _extract_command_line(args)
    if not cmd:
        return {"decision": "ask", "reason": "空指令或未識別參數，交由權限策略確認。"}

    for pat, reason in DENY_CMD_PATTERNS:
        if pat.search(cmd):
            return {"decision": "deny", "reason": reason}

    for pat, reason in FORCE_ASK_CMD_PATTERNS:
        if pat.search(cmd):
            return {"decision": "force_ask", "reason": reason}

    if not any(meta in cmd for meta in SHELL_META_CHARS) and SAFE_VERIFY_CMD_RE.match(cmd):
        return {"decision": "allow"}

    return {
        "decision": "ask",
        "reason": "非白名單終端指令，依使用者權限策略確認後執行。",
    }


def evaluate_pre_tool(event: Dict[str, Any], project_root: Path) -> Dict[str, Any]:
    """Evaluate an AntiGravity PreToolUse hook payload."""
    tool_call = event.get("toolCall")
    if not isinstance(tool_call, dict):
        return {"decision": "ask", "reason": "無效的 toolCall 結構，交由權限策略確認。"}

    tool_name = str(tool_call.get("name", "")).strip().lower()
    args = tool_call.get("args")
    if not isinstance(args, dict):
        args = {}

    if tool_name in READ_TOOLS or tool_name in WRITE_TOOLS:
        return _evaluate_file_tool(tool_name, args, project_root)

    if tool_name == "run_command":
        return _evaluate_command_tool(args)

    return {"decision": "ask", "reason": "未納管工具，交由權限策略確認。"}


def main() -> int:
    parser = argparse.ArgumentParser(description="AntiGravity PreToolUse guard")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Project root directory (default: two levels above .agents/hooks/)",
    )
    args = parser.parse_args()

    event = _read_stdin_event()
    result = evaluate_pre_tool(event, args.root.resolve())
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
