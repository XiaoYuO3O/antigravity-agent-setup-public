#!/usr/bin/env python3
"""Deterministic rubric checker for One-Desk Three-Cabinets knowledge vaults.

Checks K1-K5 in templates/kb-vault/rubric.md without modifying any files (read-only).

Usage:
    python check_kb.py --root /path/to/sensebar-ai-agent-vault
    python check_kb.py --root /path/to/vault --json

Exit code:
    0 = PASS (zero defects)
    1 = FAIL (one or more defects found)
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("OpenAI/Stripe Secret Key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("GitHub Token", re.compile(r"\bghp_[A-Za-z0-9]{20,}")),
    ("Private Key Block", re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY")),
]


def _resolve_wikilink(root: Path, target: str) -> bool:
    cleaned = target.strip().replace("\\", "/")
    candidates = [
        root / cleaned,
        root / f"{cleaned}.md",
    ]
    return any(c.is_file() for c in candidates)


def check_kb_vault(root: Path) -> list[str]:
    """Return human-readable defect list for a Three-Layer KB vault. Empty = PASS."""
    defects: list[str] = []
    vault = root.resolve()

    clipping_dir = vault / "Clipping"
    creation_dir = vault / "創作庫"
    kb_dir = vault / "知識庫"

    # K1: Read-only directories exist & no tracked modifications/deletions in git
    if not clipping_dir.is_dir():
        defects.append("K1: 缺少原始素材櫃資料夾 Clipping/。")
    if not creation_dir.is_dir():
        defects.append("K1: 缺少個人創作櫃資料夾 創作庫/。")

    if (vault / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "-C", str(vault), "status", "--porcelain", "-z", "--", "Clipping", "創作庫"],
                capture_output=True,
                timeout=30,
            )
            if proc.returncode == 0 and proc.stdout:
                entries = [e for e in proc.stdout.decode("utf-8", errors="replace").split("\x00") if e]
                for entry in entries:
                    xy = entry[:2]
                    rel_path = entry[3:] if len(entry) > 3 else entry
                    # Untracked new files ('??') are allowed during incremental fetch; M/D/R are forbidden!
                    if any(flag in xy for flag in ("M", "D", "R")):
                        defects.append(
                            f"K1: 唯讀目錄檔案遭修改或刪除（git status='{xy}'）：{rel_path}"
                        )
        except (OSError, subprocess.TimeoutExpired) as exc:
            defects.append(f"K1: 無法執行 git status 檢查唯讀目錄：{exc}")

    # K2: Index.md & Log.md
    index_path = kb_dir / "Index.md"
    log_path = kb_dir / "Log.md"
    if not kb_dir.is_dir():
        defects.append("K2: 缺少結構化知識庫資料夾 知識庫/。")
        return defects
    if not index_path.is_file() or not index_path.read_text(encoding="utf-8").strip():
        defects.append("K2: 缺少或空白之 知識庫/Index.md。")
        return defects
    if not log_path.is_file() or not log_path.read_text(encoding="utf-8").strip():
        defects.append("K2: 缺少或空白之 知識庫/Log.md。")

    # K3: All [[...]] links in Index.md must resolve
    index_text = index_path.read_text(encoding="utf-8")
    linked_targets: set[str] = set()
    for match in WIKILINK_RE.finditer(index_text):
        raw_target = match.group(1).strip()
        norm_target = raw_target.replace("\\", "/")
        if norm_target.endswith(".md"):
            norm_no_ext = norm_target[:-3]
        else:
            norm_no_ext = norm_target
        linked_targets.add(norm_no_ext)

        if not _resolve_wikilink(vault, raw_target):
            defects.append(f"K3: 知識庫/Index.md 存在斷鏈：[[{raw_target}]]")

    # K4: No orphan structured notes inside 知識庫/
    for md_file in sorted(kb_dir.rglob("*.md")):
        if md_file.name in ("Index.md", "Log.md"):
            continue
        rel_no_ext = md_file.relative_to(vault).as_posix()[:-3]
        if rel_no_ext not in linked_targets:
            defects.append(
                f"K4: 知識庫筆記未掛載於 Index.md（孤兒檔案）：{md_file.relative_to(vault).as_posix()}"
            )

    # K5: Secret scan inside 知識庫/ and root markdowns + Git-tracked .env check
    if (vault / ".git").exists():
        try:
            proc_ls = subprocess.run(
                ["git", "-C", str(vault), "ls-files"],
                capture_output=True,
                timeout=30,
            )
            if proc_ls.returncode == 0:
                env_pat = re.compile(r"(^|/)\.env($|\.(?!example$).*)", re.IGNORECASE)
                for tracked in proc_ls.stdout.decode("utf-8", errors="replace").splitlines():
                    norm_t = tracked.strip().replace("\\", "/")
                    if norm_t and env_pat.search(norm_t):
                        defects.append(f"K5: 敏感環境檔遭 Git 追蹤：{norm_t}")
        except (OSError, subprocess.TimeoutExpired) as exc:
            defects.append(f"K5: 無法執行 git ls-files 檢查 .env 追蹤狀態：{exc}")

    scan_files = list(kb_dir.rglob("*.md")) + [
        p for p in vault.glob("*.md") if p.is_file()
    ]
    for fpath in scan_files:
        try:
            content = fpath.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for label, pat in SECRET_PATTERNS:
            if pat.search(content):
                defects.append(
                    f"K5: 檔案疑含敏感機密（{label}）：{fpath.relative_to(vault).as_posix()}"
                )

    return defects


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Read-only deterministic checker for Three-Layer KB vaults")
    parser.add_argument("--root", required=True, type=Path, help="Path to KB vault repository root")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    defects = check_kb_vault(args.root)
    passed = len(defects) == 0

    if args.json:
        print(json.dumps({"root": str(args.root), "passed": passed, "defects": defects}, ensure_ascii=False, indent=2))
    else:
        if passed:
            print(f"[PASS] {args.root} 通過三層知識庫全部硬檢核（0 項缺陷）。")
        else:
            print(f"[FAIL] {args.root} 檢出 {len(defects)} 項缺陷：")
            for i, d in enumerate(defects, start=1):
                print(f"  {i}. {d}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
