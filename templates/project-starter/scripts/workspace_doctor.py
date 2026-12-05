#!/usr/bin/env python3
"""Cross-platform workspace health doctor (Python stdlib only; Windows / macOS / WSL).

Checks:
  1. Project root must NOT sit inside a cloud-sync folder (Google Drive / OneDrive /
     Dropbox / iCloud) when tracked by Git.
  2. .git must have zero stale *.lock files and a resolvable HEAD.
  3. Sensitive files (.env, *.pem, *.key, credentials.json) must NOT be Git-tracked.
  4. Read-only remote inspection (git fetch) to report ahead/behind status WITHOUT
     ever running git pull / merge / rebase.

Exit codes:
  0 = All healthy
  1 = Warnings only (safe to proceed after reviewing)
  2 = Blocking issue(s) found (resolve before editing or committing)
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

CLOUD_SYNC_MARKERS = (
    "/library/cloudstorage/",
    "googledrive",
    "google drive",
    "我的雲端硬碟",
    "/my drive/",
    "onedrive",
    "dropbox",
    "icloud drive",
    "/mobile documents/",
)

FORBIDDEN_TRACKED_PATTERNS = (
    re.compile(r"(^|/)\.env($|\.(?!example$).*)", re.IGNORECASE),
    re.compile(r"\.(?:pem|key|p12|pfx)$", re.IGNORECASE),
    re.compile(r"(^|/)[^/]*service[-_]?account[^/]*\.json$", re.IGNORECASE),
    re.compile(r"(^|/)[^/]*firebase-adminsdk[^/]*\.json$", re.IGNORECASE),
    re.compile(r"(^|/)credentials\.[^/]+$", re.IGNORECASE),
)


def cloud_sync_marker(path: str | Path) -> str | None:
    norm = "/" + str(path).replace("\\", "/").strip("/").lower() + "/"
    for marker in CLOUD_SYNC_MARKERS:
        if marker in norm:
            return marker.strip("/")
    return None


def find_stale_locks(git_dir: Path, min_age_sec: float = 30.0, now: float | None = None) -> list[Path]:
    now = time.time() if now is None else now
    if not git_dir.is_dir():
        return []
    return sorted(
        p for p in git_dir.rglob("*.lock") if p.is_file() and (now - p.stat().st_mtime) >= min_age_sec
    )


@dataclass
class Report:
    ok: list[str] = field(default_factory=list)
    warn: list[str] = field(default_factory=list)
    block: list[str] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        if self.block:
            return 2
        if self.warn:
            return 1
        return 0


def _git(root: Path, *args: str, timeout: float = 60.0) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    out = (proc.stdout + proc.stderr).decode("utf-8", errors="replace").replace("\x00", "")
    return proc.returncode, out.strip()


def run_doctor(root: Path, offline: bool = False, min_lock_age: float = 30.0) -> Report:
    rep = Report()
    resolved = root.resolve()

    # 1. Local disk vs cloud-sync check
    marker = cloud_sync_marker(resolved)
    has_git = (resolved / ".git").exists()
    if marker and has_git:
        rep.block.append(
            f"專案含 .git 且位於雲端同步資料夾（偵測到「{marker}」）：{resolved}\n"
            "      → Git 倉庫必須放本機硬碟（Windows C:\\Users\\USER\\Projects\\<repo> 或 macOS ~/Projects/<repo>），"
            "只用 GitHub 跨機同步。"
        )
    elif marker:
        rep.warn.append(f"目錄位於雲端同步資料夾（{marker}），目前無 .git，請勿在此執行 git init。")
    else:
        rep.ok.append(f"專案位於本機硬碟：{resolved}")

    # 2. Git directory, lock files, HEAD
    code, git_dir_raw = _git(resolved, "rev-parse", "--absolute-git-dir")
    if code != 0:
        rep.block.append(f"此目錄不是可用的 Git 倉庫：{git_dir_raw}")
        return rep

    git_dir = Path(git_dir_raw)
    locks = find_stale_locks(git_dir, min_age_sec=min_lock_age)
    if locks:
        names = ", ".join(str(p.relative_to(git_dir)) for p in locks[:5])
        rep.block.append(
            f".git 內殘留 {len(locks)} 個鎖定檔（{names}）。請確認無其他 git 執行中後再移除，並檢查 refs 是否完整。"
        )
    else:
        rep.ok.append(".git 無殘留 *.lock 鎖定檔")

    code, head_short = _git(resolved, "rev-parse", "--verify", "--short", "HEAD")
    if code != 0:
        rep.block.append("HEAD 無法解析（尚無任何提交，或分支 ref 遭同步損毀）。")
        return rep
    rep.ok.append(f"HEAD 正常（{head_short}）")

    # 3. Tracked secrets check
    code, tracked_raw = _git(resolved, "ls-files")
    if code == 0:
        bad_tracked = [
            f for f in tracked_raw.splitlines()
            if any(pat.search(f.replace("\\", "/")) for pat in FORBIDDEN_TRACKED_PATTERNS)
        ]
        if bad_tracked:
            rep.block.append(
                f"偵測到敏感檔案被 Git 追蹤（{len(bad_tracked)} 檔）：{', '.join(bad_tracked[:5])}"
            )
        else:
            rep.ok.append("Git 追蹤清單未含 .env / 私鑰 / 憑證檔")

    # 4. Working tree & read-only remote check
    code, status_short = _git(resolved, "status", "-sb")
    if code == 0:
        lines = [ln for ln in status_short.splitlines() if ln.strip()]
        dirty = [ln for ln in lines[1:] if ln.strip()]
        if dirty:
            rep.warn.append(f"工作區有 {len(dirty)} 項未提交變更（請於收工時檢查與提交）。")
        else:
            rep.ok.append("工作區乾淨（無未提交變更）")

    if not offline:
        code, remotes = _git(resolved, "remote")
        if code == 0 and remotes.strip():
            f_code, f_out = _git(resolved, "fetch", "--quiet")
            if f_code != 0:
                rep.warn.append(f"唯讀 git fetch 失敗（可改用 --offline）：{f_out}")
            else:
                b_code, behind = _git(resolved, "rev-list", "--count", "HEAD..@{u}")
                a_code, ahead = _git(resolved, "rev-list", "--count", "@{u}..HEAD")
                if b_code == 0 and a_code == 0:
                    b_n, a_n = int(behind), int(ahead)
                    if b_n > 0:
                        rep.warn.append(
                            f"本機落後遠端 {b_n} 個 commit（尚未自動 pull；確認後請執行 git pull --ff-only）。"
                        )
                    if a_n > 0:
                        rep.warn.append(f"本機領先遠端 {a_n} 個 commit（尚未 push）。")
                    if b_n == 0 and a_n == 0:
                        rep.ok.append("本機與遠端分支完全同步")
                else:
                    rep.warn.append("目前分支尚未設定上游追蹤分支（upstream）。")
        else:
            rep.warn.append("尚未設定 Git 遠端倉庫（origin）。")

    return rep


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Cross-platform Git workspace health doctor")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Target project root directory",
    )
    parser.add_argument("--offline", action="store_true", help="Skip git fetch remote check")
    parser.add_argument(
        "--block-only",
        action="store_true",
        help="Return non-zero (2) only on blocking issues; treat warnings as exit 0 (for Stop Hooks / CI gates)",
    )
    parser.add_argument("--min-lock-age", type=float, default=30.0, help="Stale lock age threshold in seconds")
    args = parser.parse_args()

    rep = run_doctor(args.root, offline=args.offline, min_lock_age=args.min_lock_age)
    for item in rep.ok:
        print(f"[OK]   {item}")
    for item in rep.warn:
        print(f"[提醒] {item}")
    for item in rep.block:
        print(f"[阻擋] {item}")

    if args.block_only:
        return 2 if rep.block else 0
    return rep.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
