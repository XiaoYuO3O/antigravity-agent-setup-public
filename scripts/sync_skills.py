#!/usr/bin/env python3
"""Safe cross-platform synchronizer for global AI Agent skills (Python stdlib only).

Syncs <repo>/.agents/skills/ to all 5 global skill locations:
  1. ~/.agents/skills/
  2. ~/.gemini/config/skills/
  3. ~/.claude/skills/            (strictly preserves existing synced/ and .trash/)
  4. ~/.config/opencode/skills/
  5. Google Drive Ai agent/.agents/skills/ (auto-detected on Windows & macOS)

Defaults to --dry-run (read-only preview). Pass --apply to write changes.
Never deletes ~/.claude/skills/synced or ~/.claude/skills/.trash.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

PRESERVED_DIR_NAMES = {"synced", ".trash", "__pycache__"}
IGNORE_FILE_NAMES = {".DS_Store", "Thumbs.db"}


def _file_hash(path: Path) -> str:
    raw = path.read_bytes()
    if path.suffix.lower() in {".md", ".py", ".json", ".yaml", ".yml", ".ps1", ".sh", ".txt"}:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def detect_google_drive_skills_dir(home: Path) -> Path | None:
    """Auto-detect Google Drive Ai agent/.agents/skills without hardcoding user emails."""
    if sys.platform == "win32":
        candidates = [
            Path(r"g:\我的雲端硬碟\Ai agent\.agents\skills"),
            Path(r"g:\My Drive\Ai agent\.agents\skills"),
        ]
        for cand in candidates:
            if cand.parent.exists():
                return cand
        return None

    cloud_root = home / "Library" / "CloudStorage"
    if cloud_root.is_dir():
        for gd_dir in sorted(cloud_root.glob("GoogleDrive-*")):
            for drive_name in ("My Drive", "我的雲端硬碟"):
                cand = gd_dir / drive_name / "Ai agent" / ".agents" / "skills"
                if cand.parent.exists():
                    return cand
    return None


def default_targets(local_only: bool = False) -> list[Path]:
    home = Path.home()
    targets = [
        home / ".agents" / "skills",
        home / ".gemini" / "config" / "skills",
        home / ".claude" / "skills",
        home / ".config" / "opencode" / "skills",
    ]
    if local_only:
        return targets

    gd = detect_google_drive_skills_dir(home)
    if gd is not None:
        targets.append(gd)
    else:
        print(
            "[提醒] 未偵測到 Google Drive 同步目錄（Ai agent/.agents），本次僅同步 4 處本機全域技能目錄。",
            file=sys.stderr,
        )
    return targets


def sync_to_target(source: Path, target: Path, apply: bool = False) -> dict[str, int]:
    """Mirror skill directories from source into target while preserving PRESERVED_DIR_NAMES."""
    stats = {"added": 0, "updated": 0, "removed": 0, "unchanged": 0}
    src_skills = {
        p.name: p for p in source.iterdir() if p.is_dir() and p.name not in PRESERVED_DIR_NAMES
    }

    if apply:
        target.mkdir(parents=True, exist_ok=True)

    # Remove stale files inside mirrored skills or stale skill dirs not in source (excluding preserved)
    if target.is_dir():
        for existing in list(target.iterdir()):
            if existing.name in PRESERVED_DIR_NAMES:
                continue
            if existing.is_dir() and existing.name not in src_skills:
                stats["removed"] += 1
                if apply:
                    shutil.rmtree(existing)

    for skill_name, src_skill_dir in sorted(src_skills.items()):
        dst_skill_dir = target / skill_name
        src_files: dict[str, Path] = {}
        for fpath in src_skill_dir.rglob("*"):
            if not fpath.is_file():
                continue
            if any(part in PRESERVED_DIR_NAMES for part in fpath.relative_to(src_skill_dir).parts):
                continue
            if fpath.name in IGNORE_FILE_NAMES:
                continue
            src_files[fpath.relative_to(src_skill_dir).as_posix()] = fpath

        # Remove stale files inside destination skill folder
        if dst_skill_dir.is_dir():
            for dst_file in list(dst_skill_dir.rglob("*")):
                if not dst_file.is_file():
                    continue
                if any(part in PRESERVED_DIR_NAMES for part in dst_file.relative_to(dst_skill_dir).parts):
                    continue
                rel = dst_file.relative_to(dst_skill_dir).as_posix()
                if rel not in src_files:
                    stats["removed"] += 1
                    if apply:
                        dst_file.unlink()

        for rel, src_file in sorted(src_files.items()):
            dst_file = dst_skill_dir / rel
            if not dst_file.is_file():
                stats["added"] += 1
                if apply:
                    dst_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dst_file)
            elif _file_hash(src_file) != _file_hash(dst_file):
                stats["updated"] += 1
                if apply:
                    dst_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dst_file)
            else:
                stats["unchanged"] += 1

    return stats


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Safe 5-location skill synchronizer (defaults to dry-run)")
    parser.add_argument(
        "--source",
        type=Path,
        default=Path(__file__).resolve().parents[1] / ".agents" / "skills",
        help="Source .agents/skills directory",
    )
    parser.add_argument("--apply", action="store_true", help="Apply changes (omit for read-only dry-run)")
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Sync only the 4 local Agent skill directories and skip Google Drive",
    )
    args = parser.parse_args()

    src = args.source.resolve()
    if not src.is_dir():
        print(f"[ERROR] 來源目錄不存在：{src}", file=sys.stderr)
        return 1

    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"=== Skill Sync ({mode})｜來源：{src} ===")
    for tgt in default_targets(local_only=args.local_only):
        s = sync_to_target(src, tgt, apply=args.apply)
        print(
            f"  -> {tgt}\n"
            f"     新增={s['added']} 更新={s['updated']} 移除={s['removed']} 未變={s['unchanged']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
