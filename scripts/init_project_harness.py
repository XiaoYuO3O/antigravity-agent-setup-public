#!/usr/bin/env python3
"""Initialize or backfill mandatory cross-platform Harness gates for a project (stdlib only).

Ensures new or existing projects do not rely solely on Markdown rules by installing
non-overwriting deterministic checks and dual-platform Harness hooks:
  - scripts/workspace_doctor.py
  - .claude/settings.json + .claude/hooks/stop_check.py (Claude Code)
  - .agents/hooks.json + .agents/hooks/pre_tool_guard.py + .agents/hooks/stop_check.py (AntiGravity)

Supports lightweight/full project scales, --harness-only backfill, --with-kb / --with-loop /
--with-mcp flags, --dry-run preview, and --verify-only health checks.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

CORE_DOC_FILES = (
    "ANTIGRAVITY.md",
    "CLAUDE.md",
    "AGENTS.md",
    "handoff.md",
    "rubric.md",
    "specs/需求.md",
)

MANDATORY_HARNESS_FILES = (
    "scripts/workspace_doctor.py",
    ".claude/settings.json",
    ".claude/hooks/stop_check.py",
    ".agents/hooks.json",
    ".agents/hooks/pre_tool_guard.py",
    ".agents/hooks/stop_check.py",
)

FULL_EXTRA_FILES = (
    "specs/規格.md",
    ".claude/agents/rubric-reviewer.md",
)

KB_EXTRA_FILES = (".claude/rules/readonly-assets.md",)
KB_DIRS = ("Clipping", "創作庫", "知識庫")
LOOP_EXTRA_FILES = ("scripts/run_loop.py",)
MCP_EXTRA_FILES = (".mcp.example.json",)

PYTHON_CMD_PREFIX_RE = re.compile(r"^python3?\s+")


def default_python_cmd() -> str:
    """Return platform-appropriate Python launcher command for hook definitions."""
    return "python" if sys.platform == "win32" else "python3"


def _rewrite_hook_command(handler: Dict[str, Any], python_cmd: str) -> None:
    cmd = handler.get("command")
    if isinstance(cmd, str) and PYTHON_CMD_PREFIX_RE.match(cmd.strip()):
        handler["command"] = PYTHON_CMD_PREFIX_RE.sub(f"{python_cmd} ", cmd.strip(), count=1)


def adapt_hook_json(rel_posix: str, raw_text: str, python_cmd: str) -> str:
    """Adapt Python launcher commands inside .claude/settings.json or .agents/hooks.json."""
    if rel_posix not in {".claude/settings.json", ".agents/hooks.json"}:
        return raw_text

    data = json.loads(raw_text)
    if not isinstance(data, dict):
        return raw_text

    if rel_posix == ".claude/settings.json":
        hooks_map = data.get("hooks")
        if isinstance(hooks_map, dict):
            for event_groups in hooks_map.values():
                if not isinstance(event_groups, list):
                    continue
                for group in event_groups:
                    if not isinstance(group, dict):
                        continue
                    handlers = group.get("hooks")
                    if isinstance(handlers, list):
                        for h in handlers:
                            if isinstance(h, dict):
                                _rewrite_hook_command(h, python_cmd)
    elif rel_posix == ".agents/hooks.json":
        for group in data.values():
            if not isinstance(group, dict):
                continue
            for event_name, entries in group.items():
                if not isinstance(entries, list):
                    continue
                if event_name in {"PreToolUse", "PostToolUse"}:
                    for entry in entries:
                        if not isinstance(entry, dict):
                            continue
                        handlers = entry.get("hooks")
                        if isinstance(handlers, list):
                            for h in handlers:
                                if isinstance(h, dict):
                                    _rewrite_hook_command(h, python_cmd)
                else:
                    for h in entries:
                        if isinstance(h, dict):
                            _rewrite_hook_command(h, python_cmd)

    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def plan_target_files(
    scale: str = "lightweight",
    harness_only: bool = False,
    with_kb: bool = False,
    with_loop: bool = False,
    with_mcp: bool = False,
) -> List[str]:
    """Build ordered list of template-relative file paths to install."""
    if scale not in {"lightweight", "full"}:
        raise ValueError(f"Unsupported scale: {scale}")

    ordered: List[str] = []
    if not harness_only:
        ordered.extend(CORE_DOC_FILES)
    ordered.extend(MANDATORY_HARNESS_FILES)
    if scale == "full":
        ordered.extend(FULL_EXTRA_FILES)
    if with_kb:
        ordered.extend(KB_EXTRA_FILES)
    if with_loop:
        ordered.extend(LOOP_EXTRA_FILES)
    if with_mcp:
        ordered.extend(MCP_EXTRA_FILES)

    seen = set()
    result: List[str] = []
    for rel in ordered:
        if rel not in seen:
            seen.add(rel)
            result.append(rel)
    return result


def install_project_files(
    target_dir: Path,
    template_dir: Path,
    scale: str = "lightweight",
    harness_only: bool = False,
    with_kb: bool = False,
    with_loop: bool = False,
    with_mcp: bool = False,
    python_cmd: Optional[str] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Copy missing project starter & mandatory Harness files without overwriting existing files."""
    cmd = python_cmd or default_python_cmd()
    planned = plan_target_files(
        scale=scale,
        harness_only=harness_only,
        with_kb=with_kb,
        with_loop=with_loop,
        with_mcp=with_mcp,
    )

    created: List[str] = []
    would_create: List[str] = []
    skipped: List[str] = []
    created_dirs: List[str] = []
    would_create_dirs: List[str] = []
    skipped_dirs: List[str] = []

    if not dry_run:
        target_dir.mkdir(parents=True, exist_ok=True)

    for rel in planned:
        src = template_dir / rel
        if not src.is_file():
            raise FileNotFoundError(f"找不到範本檔案：{src}")
        dst = target_dir / rel
        if dst.exists():
            skipped.append(rel)
            continue
        if dry_run:
            would_create.append(rel)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        raw_text = src.read_text(encoding="utf-8")
        out_text = adapt_hook_json(rel, raw_text, cmd)
        dst.write_text(out_text, encoding="utf-8")
        created.append(rel)

    if with_kb:
        for dname in KB_DIRS:
            dpath = target_dir / dname
            if dpath.exists():
                skipped_dirs.append(dname)
            elif dry_run:
                would_create_dirs.append(dname)
            else:
                dpath.mkdir(parents=True, exist_ok=True)
                created_dirs.append(dname)

    return {
        "target_dir": str(target_dir),
        "template_dir": str(template_dir),
        "scale": scale,
        "harness_only": harness_only,
        "python_cmd": cmd,
        "dry_run": dry_run,
        "created": created,
        "would_create": would_create,
        "skipped": skipped,
        "created_dirs": created_dirs,
        "would_create_dirs": would_create_dirs,
        "skipped_dirs": skipped_dirs,
    }


def _extract_ag_hook_script_refs(hooks_data: Dict[str, Any]) -> List[str]:
    refs: List[str] = []
    for group in hooks_data.values():
        if not isinstance(group, dict):
            continue
        for event_name, entries in group.items():
            if not isinstance(entries, list):
                continue
            handlers: List[Dict[str, Any]] = []
            if event_name in {"PreToolUse", "PostToolUse"}:
                for entry in entries:
                    if isinstance(entry, dict) and isinstance(entry.get("hooks"), list):
                        handlers.extend(h for h in entry["hooks"] if isinstance(h, dict))
            else:
                handlers.extend(h for h in entries if isinstance(h, dict))
            for h in handlers:
                cmd = h.get("command")
                if not isinstance(cmd, str):
                    continue
                for token in cmd.split():
                    if token.startswith("hooks/") and token.endswith(".py"):
                        refs.append(token)
    return refs


def verify_project_harness(
    target_dir: Path,
    scale: str = "lightweight",
    with_kb: bool = False,
) -> List[str]:
    """Verify all mandatory Harness files, JSON syntax, script paths, and anti-deadlock guards."""
    if scale not in {"lightweight", "full"}:
        raise ValueError(f"Unsupported scale: {scale}")

    defects: List[str] = []
    required: List[str] = list(MANDATORY_HARNESS_FILES)
    if scale == "full":
        required.extend(FULL_EXTRA_FILES)
    if with_kb:
        required.extend(KB_EXTRA_FILES)

    for rel in required:
        if not (target_dir / rel).is_file():
            defects.append(f"缺少必備檔案：{rel}")

    claude_settings = target_dir / ".claude" / "settings.json"
    if claude_settings.is_file():
        try:
            cs_data = json.loads(claude_settings.read_text(encoding="utf-8"))
            if not isinstance(cs_data, dict):
                defects.append(".claude/settings.json 根節點必須為 JSON 物件。")
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            defects.append(f".claude/settings.json 語法或讀取失敗：{exc}")

    claude_stop = target_dir / ".claude" / "hooks" / "stop_check.py"
    if claude_stop.is_file():
        cs_code = claude_stop.read_text(encoding="utf-8", errors="replace")
        if "stop_hook_active" not in cs_code:
            defects.append(".claude/hooks/stop_check.py 缺少 stop_hook_active 防死鎖保護。")

    ag_hooks = target_dir / ".agents" / "hooks.json"
    if ag_hooks.is_file():
        try:
            ag_data = json.loads(ag_hooks.read_text(encoding="utf-8"))
            if not isinstance(ag_data, dict):
                defects.append(".agents/hooks.json 根節點必須為 JSON 物件。")
            else:
                for ref in _extract_ag_hook_script_refs(ag_data):
                    if not (target_dir / ".agents" / ref).is_file():
                        defects.append(f".agents/hooks.json 引用的腳本不存在：.agents/{ref}")
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            defects.append(f".agents/hooks.json 語法或讀取失敗：{exc}")

    ag_stop = target_dir / ".agents" / "hooks" / "stop_check.py"
    if ag_stop.is_file():
        ag_code = ag_stop.read_text(encoding="utf-8", errors="replace")
        if "continuationActive" not in ag_code:
            defects.append(".agents/hooks/stop_check.py 缺少 continuationActive 防死鎖保護。")
        if '"continue"' not in ag_code and "'continue'" not in ag_code:
            defects.append(".agents/hooks/stop_check.py 缺少 \"continue\" 攔截決策。")

    return defects


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    default_tpl = Path(__file__).resolve().parents[1] / "templates" / "project-starter"
    parser = argparse.ArgumentParser(
        description="Initialize or backfill mandatory project Harness gates without overwriting existing files."
    )
    parser.add_argument("--target", type=Path, required=True, help="Target project root directory")
    parser.add_argument(
        "--template-dir",
        type=Path,
        default=default_tpl,
        help="Path to templates/project-starter",
    )
    parser.add_argument(
        "--scale",
        choices=("lightweight", "full"),
        default="lightweight",
        help="Project scale (default: lightweight)",
    )
    parser.add_argument(
        "--harness-only",
        action="store_true",
        help="Only install Harness gates/scripts without creating .md starter docs",
    )
    parser.add_argument("--with-kb", action="store_true", help="Include KB readonly rules and folders")
    parser.add_argument("--with-loop", action="store_true", help="Include scripts/run_loop.py")
    parser.add_argument("--with-mcp", action="store_true", help="Include .mcp.example.json")
    parser.add_argument(
        "--python-cmd",
        default=None,
        help="Override Python launcher command inside hook configs (default: auto by OS)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview files to create without writing")
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify mandatory Harness gates on --target without modifying files",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report")
    args = parser.parse_args(argv)

    target_dir = args.target.resolve()
    template_dir = args.template_dir.resolve()

    if args.verify_only:
        defects = verify_project_harness(target_dir, scale=args.scale, with_kb=args.with_kb)
        passed = len(defects) == 0
        if args.as_json:
            print(
                json.dumps(
                    {
                        "mode": "verify-only",
                        "target_dir": str(target_dir),
                        "scale": args.scale,
                        "passed": passed,
                        "defects": defects,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            if passed:
                print(f"[PASS] {target_dir} 通過專案 Harness 必要門禁檢核（0 項缺陷）。")
            else:
                print(f"[FAIL] {target_dir} 檢出 {len(defects)} 項 Harness 缺漏或異常：")
                for i, d in enumerate(defects, start=1):
                    print(f"  {i}. {d}")
        return 0 if passed else 1

    report = install_project_files(
        target_dir=target_dir,
        template_dir=template_dir,
        scale=args.scale,
        harness_only=args.harness_only,
        with_kb=args.with_kb,
        with_loop=args.with_loop,
        with_mcp=args.with_mcp,
        python_cmd=args.python_cmd,
        dry_run=args.dry_run,
    )

    if args.dry_run:
        if args.as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"[DRY-RUN] 目標：{target_dir}（scale={args.scale}, python_cmd={report['python_cmd']}）")
            print(f"  預計新增檔案：{len(report['would_create'])} -> {report['would_create']}")
            if report["would_create_dirs"]:
                print(f"  預計新增目錄：{report['would_create_dirs']}")
            print(f"  已存在將跳過：{len(report['skipped'])} -> {report['skipped']}")
        return 0

    defects = verify_project_harness(target_dir, scale=args.scale, with_kb=args.with_kb)
    passed = len(defects) == 0
    report["verify_passed"] = passed
    report["defects"] = defects

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"[INIT] 目標：{target_dir}（scale={args.scale}, python_cmd={report['python_cmd']}）")
        print(f"  已建立檔案（{len(report['created'])}）：{report['created']}")
        if report["created_dirs"]:
            print(f"  已建立目錄：{report['created_dirs']}")
        print(f"  已存在跳過（{len(report['skipped'])}）：{report['skipped']}")
        if passed:
            print("[PASS] 專案 Harness 必要門禁檢核通過（0 項缺陷）。")
        else:
            print(f"[FAIL] 專案 Harness 檢核發現 {len(defects)} 項異常：")
            for i, d in enumerate(defects, start=1):
                print(f"  {i}. {d}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
