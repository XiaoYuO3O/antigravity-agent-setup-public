#!/usr/bin/env python3
"""Build and publish a sanitized, history-free public mirror snapshot (Python stdlib only).

Why not `git push --mirror`?
Private repos often contain personal emails, local user paths, or private notes in older
git history. This script builds a clean snapshot from the current working tree, excludes
private files (such as root `handoff.md`), strips personal paths/emails via regex, runs a
strict leak guard + `check_skills.py` + `unittest` against the staged snapshot, and only
pushes to the public mirror when `--apply` is explicitly passed and all guards exit 0.

Defaults to `--dry-run` (read-only preview + full leak verification).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_PUBLIC_REPO = "https://github.com/XiaoYuO3O/antigravity-agent-setup-public.git"
DEFAULT_BRANCH = "main"

# Paths relative to repo root that must never enter the public mirror
EXCLUDED_REL_PATHS = {
    "handoff.md",
    ".git",
    ".claude",
    ".DS_Store",
}
EXCLUDED_DIR_NAMES = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", "node_modules"}
EXCLUDED_FILE_NAMES = {".DS_Store", "Thumbs.db"}

TEXT_EXTENSIONS = {
    ".md",
    ".py",
    ".json",
    ".yaml",
    ".yml",
    ".txt",
    ".sh",
    ".ps1",
    ".gitignore",
    ".toml",
    ".cfg",
    ".ini",
}

# Patterns that must NEVER remain in the sanitized public snapshot
LEAK_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    (
        "GoogleDrive personal account folder",
        re.compile(r"GoogleDrive-(?!\*|<email>|x\b)[A-Za-z0-9._%+-@]+"),
    ),
    (
        "macOS personal home path",
        re.compile(r"/Users/(?!<user>|demo\b|USER\b)[A-Za-z0-9._-]+/"),
    ),
    (
        "Personal email address",
        re.compile(
            r"\b(?!<email>)[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com\b|example\.com\b|placeholder\.local\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
        ),
    ),
    (
        "Private dotfiles repo reference",
        re.compile(r"<your-github>/dotfiles", re.IGNORECASE),
    ),
    (
        "Private Firebase project ID",
        re.compile(r"xiaoyu-ai-apps-[0-9a-z-]+", re.IGNORECASE),
    ),
    (
        "Secret / private key material",
        re.compile(
            r"(-----BEGIN [A-Z ]*PRIVATE KEY-----|AIza[0-9A-Za-z\-_]{30,}|ghp_[0-9A-Za-z]{20,}|gho_[0-9A-Za-z]{20,}|sk-[0-9A-Za-z]{20,}|xoxb-[0-9A-Za-z-]{20,})"
        ),
    ),
]


def is_text_file(path: Path) -> bool:
    if path.name in {".gitignore", "LICENSE"}:
        return True
    return path.suffix.lower() in TEXT_EXTENSIONS


def copy_clean_tree(src_root: Path, dst_root: Path) -> Tuple[int, List[str]]:
    """Copy repo files into dst_root while excluding private files and caches."""
    copied = 0
    excluded: List[str] = []

    for item in sorted(src_root.iterdir()):
        rel = item.name
        if rel in EXCLUDED_REL_PATHS or rel in EXCLUDED_DIR_NAMES or rel in EXCLUDED_FILE_NAMES:
            excluded.append(rel)
            continue

        target = dst_root / rel
        if item.is_dir():
            shutil.copytree(
                item,
                target,
                ignore=shutil.ignore_patterns(
                    "__pycache__",
                    "*.pyc",
                    ".DS_Store",
                    "Thumbs.db",
                    ".env",
                    ".env.*",
                ),
            )
            for sub in target.rglob("*"):
                if sub.is_file():
                    copied += 1
        elif item.is_file():
            if item.name.startswith(".env"):
                excluded.append(rel)
                continue
            shutil.copy2(item, target)
            copied += 1

    return copied, excluded


def sanitize_text(rel_posix: str, content: str, public_repo_url: str) -> str:
    """Apply deterministic de-personalization rules to a text file."""
    updated = content

    # 1. Replace specific GoogleDrive-<email> folders with generic placeholder
    updated = re.sub(
        r"GoogleDrive-(?!\*|<email>|x\b)[A-Za-z0-9._%+-@]+",
        "GoogleDrive-<email>",
        updated,
    )

    # 2. Replace macOS personal /Users/<name>/ paths
    replacement_user = "/Users/demo/" if rel_posix.startswith("tests/") else "/Users/<user>/"
    updated = re.sub(
        r"/Users/(?!<user>|demo\b|USER\b)[A-Za-z0-9._-]+/",
        replacement_user,
        updated,
    )

    # 3. Replace private dotfiles repo reference with generic placeholder
    updated = re.sub(r"<your-github>/dotfiles", "<your-github>/dotfiles", updated)

    # 4. In README.md, point clone URL to the public mirror repo
    if rel_posix == "README.md":
        updated = updated.replace(
            "https://github.com/XiaoYuO3O/antigravity-agent-setup.git",
            public_repo_url,
        )

    # 5. In ANTIGRAVITY.md, replace personal cockpit note name with generic placeholder
    if rel_posix == "ANTIGRAVITY.md":
        updated = updated.replace(
            "/Users/<user>/Library/CloudStorage/GoogleDrive-<email>/My Drive/Ai agent/AGENTS.md",
            "~/Library/CloudStorage/GoogleDrive-<email>/My Drive/Ai agent/AGENTS.md",
        )
        updated = updated.replace(
            "/Users/<user>/Library/CloudStorage/GoogleDrive-<email>/My Drive/Ai agent/Obsidian Vault/01-專案與主題 (Projects)/Ai-agent初始設定-駕駛艙.md",
            "~/Library/CloudStorage/GoogleDrive-<email>/My Drive/Ai agent/Obsidian Vault/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md",
        )
        updated = updated.replace(
            r"g:\我的雲端硬碟\Ai agent\Obsidian Vault\01-專案與主題 (Projects)\Ai-agent初始設定-駕駛艙.md",
            r"g:\我的雲端硬碟\Ai agent\Obsidian Vault\01-專案與主題 (Projects)\<專案名稱>-駕駛艙.md",
        )

    return updated


def sanitize_tree(dst_root: Path, public_repo_url: str) -> List[str]:
    """Sanitize all text files in dst_root and return relative paths modified."""
    modified: List[str] = []
    for path in sorted(dst_root.rglob("*")):
        if not path.is_file() or not is_text_file(path):
            continue
        rel_posix = path.relative_to(dst_root).as_posix()
        try:
            original = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        sanitized = sanitize_text(rel_posix, original, public_repo_url)
        if sanitized != original:
            path.write_text(sanitized, encoding="utf-8")
            modified.append(rel_posix)
    return modified


def run_leak_guard(dst_root: Path) -> List[str]:
    """Scan every file in the staged snapshot for forbidden PII or secrets."""
    findings: List[str] = []

    if (dst_root / "handoff.md").exists():
        findings.append("handoff.md: 根目錄私人交接檔不得出現在公開鏡像中")

    for path in sorted(dst_root.rglob("*")):
        if not path.is_file() or not is_text_file(path):
            continue
        rel_posix = path.relative_to(dst_root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for label, pattern in LEAK_PATTERNS:
                if pattern.search(line):
                    findings.append(f"{rel_posix}:{lineno}: [{label}] {line.strip()[:120]}")
    return findings


def run_cmd(
    cmd: List[str],
    cwd: Path,
    check: bool = True,
    capture: bool = True,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        check=check,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )


def verify_staged_snapshot(dst_root: Path) -> Tuple[bool, List[str]]:
    """Run check_skills.py and unittest inside the staged public snapshot."""
    errors: List[str] = []

    check_script = dst_root / "scripts" / "check_skills.py"
    if check_script.is_file():
        res = run_cmd(
            [
                sys.executable,
                str(check_script),
                "--root",
                str(dst_root),
                "--check-readme",
                "--check-templates",
                "--check-security",
            ],
            cwd=dst_root,
            check=False,
        )
        if res.returncode != 0:
            errors.append(
                f"check_skills.py failed (exit {res.returncode}):\n{res.stdout}\n{res.stderr}"
            )

    tests_dir = dst_root / "tests"
    if tests_dir.is_dir():
        res = run_cmd(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=dst_root,
            check=False,
        )
        if res.returncode != 0:
            errors.append(
                f"unittest failed (exit {res.returncode}):\n{res.stdout}\n{res.stderr}"
            )

    return len(errors) == 0, errors


def get_source_short_sha(src_root: Path) -> str:
    res = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=src_root, check=False)
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip()
    return "snapshot"


def publish_snapshot(
    staged_dir: Path,
    public_repo_url: str,
    branch: str,
    source_sha: str,
    author_name: str,
    author_email: str,
) -> Dict[str, str]:
    """Push the sanitized snapshot to public_repo_url without exposing private git history."""
    with tempfile.TemporaryDirectory(prefix="public-mirror-git-") as git_tmp:
        repo_dir = Path(git_tmp) / "repo"
        repo_dir.mkdir(parents=True, exist_ok=True)

        run_cmd(["git", "init", "-b", branch], cwd=repo_dir)
        run_cmd(["git", "config", "user.name", author_name], cwd=repo_dir)
        run_cmd(["git", "config", "user.email", author_email], cwd=repo_dir)
        run_cmd(["git", "remote", "add", "origin", public_repo_url], cwd=repo_dir)

        # Check if remote branch already exists; if so, fetch it as parent (no force-push needed)
        ls_remote = run_cmd(
            ["git", "ls-remote", "--heads", "origin", branch],
            cwd=repo_dir,
            check=False,
        )
        has_remote_branch = ls_remote.returncode == 0 and bool(ls_remote.stdout.strip())
        if has_remote_branch:
            run_cmd(["git", "fetch", "--depth=1", "origin", branch], cwd=repo_dir)
            run_cmd(["git", "checkout", "-B", branch, "FETCH_HEAD"], cwd=repo_dir)
            # Clear existing tracked files before copying the fresh snapshot
            for child in list(repo_dir.iterdir()):
                if child.name == ".git":
                    continue
                if child.is_dir():
                    shutil.rmtree(child)
                else:
                    child.unlink()

        # Copy sanitized snapshot into repo_dir
        for child in sorted(staged_dir.iterdir()):
            target = repo_dir / child.name
            if child.is_dir():
                shutil.copytree(child, target)
            else:
                shutil.copy2(child, target)

        run_cmd(["git", "add", "-A"], cwd=repo_dir)
        status = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir)
        if not status.stdout.strip():
            return {"status": "unchanged", "commit": "none"}

        msg = f"chore: publish sanitized public snapshot ({source_sha})"
        run_cmd(["git", "commit", "-m", msg], cwd=repo_dir)
        commit_sha = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=repo_dir).stdout.strip()
        run_cmd(["git", "push", "-u", "origin", branch], cwd=repo_dir)
        return {"status": "pushed", "commit": commit_sha}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and publish a sanitized public mirror snapshot (defaults to --dry-run)."
    )
    parser.add_argument(
        "--source",
        default=".",
        help="Path to the private source repository (default: current directory).",
    )
    parser.add_argument(
        "--target-url",
        default=DEFAULT_PUBLIC_REPO,
        help=f"Public mirror Git URL (default: {DEFAULT_PUBLIC_REPO}).",
    )
    parser.add_argument(
        "--branch",
        default=DEFAULT_BRANCH,
        help=f"Target branch on the public mirror (default: {DEFAULT_BRANCH}).",
    )
    parser.add_argument(
        "--author-name",
        default="XiaoYuO3O",
        help="Git commit author name for the public snapshot.",
    )
    parser.add_argument(
        "--author-email",
        default="XiaoYuO3O@users.noreply.github.com",
        help="Git commit author email for the public snapshot.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually push to the public mirror after all guards pass (default: dry-run).",
    )
    args = parser.parse_args(argv)

    src_root = Path(args.source).resolve()
    if not (src_root / ".agents" / "skills").is_dir():
        print(f"[阻擋] 找不到 .agents/skills 目錄：{src_root}", file=sys.stderr)
        return 2

    source_sha = get_source_short_sha(src_root)
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"=== Public Mirror Snapshot ({mode}) ===")
    print(f"Source : {src_root} ({source_sha})")
    print(f"Target : {args.target_url} [{args.branch}]")

    with tempfile.TemporaryDirectory(prefix="public-mirror-stage-") as stage_tmp:
        staged_dir = Path(stage_tmp) / "snapshot"
        staged_dir.mkdir(parents=True, exist_ok=True)

        copied, excluded = copy_clean_tree(src_root, staged_dir)
        modified = sanitize_tree(staged_dir, args.target_url)

        print(f"Copied : {copied} files")
        print(f"Excluded: {', '.join(excluded) if excluded else '(none)'}")
        print(f"Sanitized ({len(modified)} files):")
        for rel in modified:
            print(f"  - {rel}")

        # 1. Strict PII & secret leak guard
        leaks = run_leak_guard(staged_dir)
        if leaks:
            print("\n[阻擋] 公開鏡像防外洩掃描發現殘留項目，已中止發布：", file=sys.stderr)
            for item in leaks:
                print(f"  - {item}", file=sys.stderr)
            return 2
        print("[OK]   防外洩掃描通過（0 筆個人信箱、本機使用者路徑、私有庫或機密殘留）")

        # 2. Verify check_skills.py + unittest on the sanitized snapshot itself
        ok, verify_errors = verify_staged_snapshot(staged_dir)
        if not ok:
            print("\n[阻擋] 公開鏡像快照內部檢核未通過，已中止發布：", file=sys.stderr)
            for err in verify_errors:
                print(err, file=sys.stderr)
            return 2
        print("[OK]   公開鏡像快照通過 check_skills.py 與 unittest 全部檢核")

        if not args.apply:
            print("\n[DRY-RUN] 預演全部通過，未推送至遠端。確認無誤後可加上 --apply 正式發布。")
            return 0

        result = publish_snapshot(
            staged_dir=staged_dir,
            public_repo_url=args.target_url,
            branch=args.branch,
            source_sha=source_sha,
            author_name=args.author_name,
            author_email=args.author_email,
        )
        if result["status"] == "unchanged":
            print("\n[OK]   公開鏡像與最新乾淨快照完全一致，無需推送新 commit。")
        else:
            print(
                f"\n[PASS] 已推送乾淨快照（commit {result['commit']}）至 {args.target_url} [{args.branch}]"
            )
        return 0


if __name__ == "__main__":
    sys.exit(main())
