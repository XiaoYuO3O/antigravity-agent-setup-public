#!/usr/bin/env python3
"""Comprehensive positive & deliberate-failure verification tests (Python stdlib unittest).

Proves every deterministic checker and Harness gate catches real defects and
passes clean inputs without false positives:
  - scripts/check_skills.py
  - templates/project-starter/.claude/hooks/stop_check.py (including stop_hook_active anti-deadlock)
  - templates/project-starter/scripts/run_loop.py (all stopping conditions & 3 audit files)
  - .agents/skills/15-slides/scripts/check_deck.py
  - templates/kb-vault/check_kb.py
  - scripts/workspace_doctor.py
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_module(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


check_skills = _load_module("check_skills", REPO_ROOT / "scripts" / "check_skills.py")
sync_skills = _load_module("sync_skills", REPO_ROOT / "scripts" / "sync_skills.py")
workspace_doctor = _load_module("workspace_doctor", REPO_ROOT / "scripts" / "workspace_doctor.py")
stop_check = _load_module(
    "stop_check",
    REPO_ROOT / "templates" / "project-starter" / ".claude" / "hooks" / "stop_check.py",
)
run_loop = _load_module(
    "run_loop",
    REPO_ROOT / "templates" / "project-starter" / "scripts" / "run_loop.py",
)
check_deck = _load_module(
    "check_deck",
    REPO_ROOT / ".agents" / "skills" / "15-slides" / "scripts" / "check_deck.py",
)
check_kb = _load_module("check_kb", REPO_ROOT / "templates" / "kb-vault" / "check_kb.py")


def _init_temp_git_repo(repo_dir: Path) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "TestBot"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "testbot@example.com"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
    )


class TestCheckSkills(unittest.TestCase):
    def test_valid_skill_passes_and_deliberate_errors_are_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            s_dir = root / ".agents" / "skills"

            # Valid skill
            ok = s_dir / "demo-skill"
            (ok / "references").mkdir(parents=True)
            (ok / "references" / "guide.md").write_text("# guide\n", encoding="utf-8")
            (ok / "SKILL.md").write_text(
                "---\nname: demo-skill\ndescription: Demo valid skill.\n---\n\nSee `references/guide.md`.\n",
                encoding="utf-8",
            )
            self.assertEqual(check_skills.check_skills_dir(s_dir), [])

            # Deliberate error 1: missing frontmatter
            bad1 = s_dir / "no-fm"
            bad1.mkdir()
            (bad1 / "SKILL.md").write_text("# No frontmatter here\n", encoding="utf-8")
            defects = check_skills.check_skills_dir(s_dir)
            self.assertTrue(any("no-fm" in d and "frontmatter" in d for d in defects), defects)

            # Deliberate error 2: name mismatch + missing reference + >500 lines
            bad2 = s_dir / "mismatch-skill"
            bad2.mkdir()
            long_body = "\n".join(f"line {i}" for i in range(510))
            (bad2 / "SKILL.md").write_text(
                "---\nname: wrong-name\ndescription: Has errors.\n---\n\n"
                "Broken ref `references/missing.md`.\n" + long_body,
                encoding="utf-8",
            )
            defects = check_skills.check_skills_dir(s_dir)
            self.assertTrue(any("wrong-name" in d and "不一致" in d for d in defects), defects)
            self.assertTrue(any("references/missing.md" in d for d in defects), defects)
            self.assertTrue(any("超過 Progressive Disclosure 上限" in d for d in defects), defects)

    def test_sync_parity_and_preserved_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src_skills"
            dst = root / "dst_skills"
            (src / "alpha").mkdir(parents=True)
            (src / "alpha" / "SKILL.md").write_text(
                "---\nname: alpha\ndescription: alpha\n---\nhello\n", encoding="utf-8"
            )
            # Preserved dirs in destination (e.g. ~/.claude/skills/synced)
            (dst / "synced").mkdir(parents=True)
            (dst / "synced" / "keep.txt").write_text("do not delete", encoding="utf-8")

            # Before sync: drift MUST be caught
            defects = check_skills.check_sync_parity(src, [dst])
            self.assertTrue(any("缺少" in d for d in defects), defects)

            # Dry-run must NOT modify dst
            sync_skills.sync_to_target(src, dst, apply=False)
            self.assertFalse((dst / "alpha").exists())

            # Apply sync -> parity passes AND preserved synced/ stays intact
            sync_skills.sync_to_target(src, dst, apply=True)
            self.assertEqual(check_skills.check_sync_parity(src, [dst]), [])
            self.assertTrue((dst / "synced" / "keep.txt").is_file())

            # Deliberately tamper dst -> drift MUST be caught
            (dst / "alpha" / "SKILL.md").write_text("tampered", encoding="utf-8")
            defects = check_skills.check_sync_parity(src, [dst])
            self.assertTrue(any("內容與來源不一致" in d for d in defects), defects)

    def test_global_rules_readme_and_security_catches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Global rules drift & >200 lines
            r1 = root / "GEMINI.md"
            r2 = root / "CLAUDE.md"
            r1.write_text("# Rules\n" + ("- item\n" * 205), encoding="utf-8")
            r2.write_text("# Different\n", encoding="utf-8")
            defects = check_skills.check_global_rules([r1, r2])
            self.assertTrue(any("超過官方建議上限 200 行" in d for d in defects), defects)
            self.assertTrue(any("內容飄移不一致" in d for d in defects), defects)

            # README mismatch (missing skill & ghost skill)
            (root / ".agents" / "skills" / "real-skill").mkdir(parents=True)
            (root / "README.md").write_text(
                "| 編號 | 技能 | 用途 |\n|---|---|---|\n| 1 | `ghost-skill` | fake |\n",
                encoding="utf-8",
            )
            r_defects = check_skills.check_readme_skills(root)
            self.assertTrue(any("real-skill" in d and "遺漏" in d for d in r_defects), r_defects)
            self.assertTrue(any("ghost-skill" in d and "不存在" in d for d in r_defects), r_defects)

            # Security check: synthetic fake key + .env file MUST be caught
            fake_key = "AIza" + ("0123456789abcdefABCDEF" * 2)
            (root / "leak.md").write_text(f"token={fake_key}\n", encoding="utf-8")
            (root / ".env").write_text("SECRET=1\n", encoding="utf-8")
            s_defects = check_skills.check_security(root)
            self.assertTrue(any("Google API Key" in d for d in s_defects), s_defects)
            self.assertTrue(any(".env" in d for d in s_defects), s_defects)


class TestStopHook(unittest.TestCase):
    def test_stop_hook_pass_block_and_anti_deadlock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1. Passing command -> exit 0
            code, err = stop_check.run_stop_checks(
                project_root=root,
                event={"stop_hook_active": False},
                custom_commands=[[sys.executable, "-c", "print('ok')"]],
            )
            self.assertEqual(code, 0)
            self.assertEqual(err, "")

            # 2. Failing command with stop_hook_active=False -> exit 2 + stderr message
            code, err = stop_check.run_stop_checks(
                project_root=root,
                event={"stop_hook_active": False},
                custom_commands=[[sys.executable, "-c", "import sys; print('missing rubric'); sys.exit(1)"]],
            )
            self.assertEqual(code, 2)
            self.assertIn("[STOP HOOK 攔截]", err)
            self.assertIn("missing rubric", err)

            # 3. Failing command with stop_hook_active=True -> MUST exit 0 (anti-deadlock!)
            code, err = stop_check.run_stop_checks(
                project_root=root,
                event={"stop_hook_active": True},
                custom_commands=[[sys.executable, "-c", "import sys; sys.exit(1)"]],
            )
            self.assertEqual(code, 0)
            self.assertEqual(err, "")

    def test_stop_hook_cli_stdin_subprocess(self) -> None:
        hook_script = REPO_ROOT / "templates" / "project-starter" / ".claude" / "hooks" / "stop_check.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Create an intentionally failing check_dummy.py under scripts/
            scripts_dir = root / "scripts"
            scripts_dir.mkdir()
            (scripts_dir / "check_dummy.py").write_text(
                "import sys\nprint('DELIBERATE_DEFECT')\nsys.exit(1)\n", encoding="utf-8"
            )

            # First stop attempt -> blocked with exit code 2
            p_block = subprocess.run(
                [sys.executable, str(hook_script), "--root", str(root)],
                input=json.dumps({"stop_hook_active": False}),
                text=True,
                capture_output=True,
            )
            self.assertEqual(p_block.returncode, 2)
            self.assertIn("DELIBERATE_DEFECT", p_block.stderr)

            # Second stop attempt (stop_hook_active=True) -> allowed with exit code 0
            p_allow = subprocess.run(
                [sys.executable, str(hook_script), "--root", str(root)],
                input=json.dumps({"stop_hook_active": True}),
                text=True,
                capture_output=True,
            )
            self.assertEqual(p_allow.returncode, 0)

    def test_stop_hook_does_not_false_block_uncommitted_warning(self) -> None:
        hook_script = REPO_ROOT / "templates" / "project-starter" / ".claude" / "hooks" / "stop_check.py"
        doctor_src = REPO_ROOT / "templates" / "project-starter" / "scripts" / "workspace_doctor.py"
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "wip-repo"
            repo.mkdir()
            _init_temp_git_repo(repo)
            (repo / "scripts").mkdir()
            (repo / "scripts" / "workspace_doctor.py").write_text(
                doctor_src.read_text(encoding="utf-8"), encoding="utf-8"
            )
            (repo / "README.md").write_text("# v1\n", encoding="utf-8")
            subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

            # Create an uncommitted WIP edit (warning exit=1, NOT a blocker)
            (repo / "README.md").write_text("# v2 uncommitted\n", encoding="utf-8")
            p_wip = subprocess.run(
                [sys.executable, str(hook_script), "--root", str(repo)],
                input=json.dumps({"stop_hook_active": False}),
                text=True,
                capture_output=True,
            )
            self.assertEqual(p_wip.returncode, 0, p_wip.stderr)

            # Now stage credentials.json (true blocker exit=2) -> MUST block with exit 2
            (repo / "credentials.json").write_text("{}", encoding="utf-8")
            subprocess.run(["git", "add", "-f", "credentials.json"], cwd=repo, check=True, capture_output=True)
            p_sec = subprocess.run(
                [sys.executable, str(hook_script), "--root", str(repo)],
                input=json.dumps({"stop_hook_active": False}),
                text=True,
                capture_output=True,
            )
            self.assertEqual(p_sec.returncode, 2)
            self.assertIn("credentials.json", p_sec.stderr)


class TestRunLoop(unittest.TestCase):
    def test_selftest_and_blocked_handoff_separation(self) -> None:
        # Built-in 5-ending selftest
        self.assertEqual(run_loop.run_selftest(), 0)

        # Explicitly verify Blocked vs Failed separation in loop_handoff.md
        with tempfile.TemporaryDirectory() as tmp:
            cfg = run_loop.LoopConfig(
                max_iters=3,
                state_dir=Path(tmp) / "state",
                task_name="firebase-deploy",
            )
            res = run_loop.run_repair_loop(
                verifier=lambda: ["Firestore 尚未啟用"],
                worker=lambda defects, rnd: {"blocked": "需人類至 Firebase 網頁控制台點啟用 asia-east1"},
                config=cfg,
            )
            self.assertEqual(res.status, "HANDOFF_BLOCKED")
            assert res.handoff_file is not None
            assert res.checkpoint_file is not None
            assert res.runs_file is not None
            md = res.handoff_file.read_text(encoding="utf-8")
            self.assertIn("## ❌ 失敗／待修項目", md)
            self.assertIn("## ⏸️ 受阻／等外部條件", md)
            self.assertIn("## 🧪 未驗證項目", md)
            self.assertIn("需人類至 Firebase 網頁控制台點啟用 asia-east1", md)
            ckpt = json.loads(res.checkpoint_file.read_text(encoding="utf-8"))
            self.assertEqual(ckpt["status"], "HANDOFF_BLOCKED")
            self.assertIn("Firebase", ckpt["blocked_reason"])
            runs_lines = [json.loads(ln) for ln in res.runs_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(runs_lines[-1]["decision"], "HANDOFF_BLOCKED")


class TestCheckDeck(unittest.TestCase):
    def test_valid_and_deliberate_bad_decks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bg.png").write_bytes(b"fake-png")

            good_spec = root / "good.json"
            good_spec.write_text(
                json.dumps(
                    {
                        "theme": "exec-report",
                        "page_numbers": True,
                        "slides": [
                            {"layout": "title", "title": "實驗總結", "bg_image": "bg.png"},
                            {
                                "layout": "exec_summary",
                                "title": "結論先行：先維持原方案不降噪",
                                "kpis": [{"value": "0.17", "label": "錯字率", "detail": "[PASS]最佳[/PASS]"}],
                                "summary_items": ["[PASS]結論明確[/PASS]"],
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            self.assertEqual(check_deck.check_deck_spec(good_spec), [])

            # Deliberate multi-defect deck
            bad_spec = root / "bad.json"
            bad_spec.write_text(
                json.dumps(
                    {
                        "theme": "exec-report",
                        "page_numbers": False,
                        "slides": [
                            {
                                "layout": "bullets",
                                "title": "這是一個故意超過四十五個字元的超級無敵爆炸長標題用來測試溢框攔截功能到底有沒有正常運作而且再加十個字確保超過門檻",
                                "bullets": [f"item {i}" for i in range(9)],
                                "bg_image": "not_found.png",
                            },
                            {
                                "layout": "table",
                                "title": "[PASS]標籤忘了關",
                                "headers": ["A", "B"],
                                "rows": [["TODO", "student_name"]],
                                "highlight_rows": [9],
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            defects = check_deck.check_deck_spec(bad_spec, edu_mode=True)
            self.assertTrue(any("page_numbers" in d for d in defects), defects)
            self.assertTrue(any("標題過長" in d for d in defects), defects)
            self.assertTrue(any("bullets 數量過多" in d for d in defects), defects)
            self.assertTrue(any("not_found.png" in d for d in defects), defects)
            self.assertTrue(any("標籤未成對閉合" in d for d in defects), defects)
            self.assertTrue(any("highlight_rows" in d for d in defects), defects)
            self.assertTrue(any("佔位文字" in d for d in defects), defects)
            self.assertTrue(any("去識別化紅線" in d for d in defects), defects)


class TestCheckKB(unittest.TestCase):
    def test_valid_kb_and_deliberate_corruption(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            _init_temp_git_repo(vault)

            (vault / "Clipping").mkdir()
            (vault / "創作庫").mkdir()
            (vault / "知識庫" / "01-基礎").mkdir(parents=True)
            (vault / "Clipping" / "ep01.md").write_text("# EP01\n", encoding="utf-8")
            (vault / "創作庫" / ".gitkeep").write_text("", encoding="utf-8")
            (vault / "知識庫" / "01-基礎" / "總覽.md").write_text("# 總覽\n", encoding="utf-8")
            (vault / "知識庫" / "Log.md").write_text("# Log\n", encoding="utf-8")
            (vault / "知識庫" / "Index.md").write_text(
                "- [[知識庫/01-基礎/總覽]]\n- [[Clipping/ep01]]\n", encoding="utf-8"
            )
            subprocess.run(["git", "add", "-A"], cwd=vault, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=vault, check=True, capture_output=True)

            # Clean KB passes
            self.assertEqual(check_kb.check_kb_vault(vault), [])

            # Deliberate errors: modify read-only Clipping/ + broken link + orphan note + tracked .env
            (vault / "Clipping" / "ep01.md").write_text("# TAMPERED\n", encoding="utf-8")
            (vault / "知識庫" / "01-基礎" / "孤兒.md").write_text("# 孤兒\n", encoding="utf-8")
            (vault / "知識庫" / "Index.md").write_text(
                "- [[知識庫/01-基礎/總覽]]\n- [[知識庫/不存在的筆記]]\n", encoding="utf-8"
            )
            (vault / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
            subprocess.run(["git", "add", "-f", ".env"], cwd=vault, check=True, capture_output=True)
            defects = check_kb.check_kb_vault(vault)
            self.assertTrue(any("K1:" in d and "唯讀目錄" in d for d in defects), defects)
            self.assertTrue(any("K3:" in d and "不存在的筆記" in d for d in defects), defects)
            self.assertTrue(any("K4:" in d and "孤兒.md" in d for d in defects), defects)
            self.assertTrue(any("K5:" in d and ".env" in d for d in defects), defects)


class TestWorkspaceDoctor(unittest.TestCase):
    def test_cloud_markers_stale_locks_and_tracked_env(self) -> None:
        # Cloud path markers
        self.assertIsNotNone(workspace_doctor.cloud_sync_marker(r"G:\我的雲端硬碟\Ai agent\demo"))
        self.assertIsNotNone(
            workspace_doctor.cloud_sync_marker("/Users/demo/Library/CloudStorage/GoogleDrive-x/My Drive/repo")
        )
        self.assertIsNotNone(workspace_doctor.cloud_sync_marker(r"C:\Users\USER\OneDrive\repo"))
        self.assertIsNone(workspace_doctor.cloud_sync_marker(r"C:\Users\USER\Projects\demo"))

        # Stale lock + tracked .env in temp git repo
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "local-repo"
            repo.mkdir()
            _init_temp_git_repo(repo)
            (repo / "README.md").write_text("# hi\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)

            # Clean repo passes offline
            rep_ok = workspace_doctor.run_doctor(repo, offline=True)
            self.assertEqual(rep_ok.exit_code, 0, rep_ok)

            # Stage tracked .env FIRST, then plant stale .lock (aged 120s) -> MUST return exit_code 2 (BLOCK)
            (repo / ".env").write_text("KEY=123\n", encoding="utf-8")
            subprocess.run(["git", "add", "-f", ".env"], cwd=repo, check=True, capture_output=True)

            lock_file = repo / ".git" / "index.lock"
            lock_file.write_text("stale", encoding="utf-8")
            old_ts = lock_file.stat().st_mtime - 120
            os.utime(lock_file, (old_ts, old_ts))

            rep_bad = workspace_doctor.run_doctor(repo, offline=True)
            self.assertEqual(rep_bad.exit_code, 2)
            self.assertTrue(any("鎖定檔" in b for b in rep_bad.block), rep_bad.block)
            self.assertTrue(any(".env" in b for b in rep_bad.block), rep_bad.block)


if __name__ == "__main__":
    unittest.main()
