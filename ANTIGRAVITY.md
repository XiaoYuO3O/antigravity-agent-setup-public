# ANTIGRAVITY.md

開工先讀本專案 `ANTIGRAVITY.md`、`handoff.md`、`rubric.md`、Google Drive 共用 `AGENTS.md` 與 Google Drive 上的 Obsidian 駕駛艙，透過 `/skills` 選擇最小需要的技能。

所有外部服務先做唯讀或 dry-run；登入、安裝、寫入、公開與刪除前先取得使用者確認。禁止跳過 AntiGravity 2 權限檢查。

> **跨裝置同步鐵律**：本 Git 倉庫與程式碼一律放於**本機硬碟**（僅透過 GitHub 同步），絕不放進 Google Drive 等雲端同步資料夾，避免 `.git` 被逐檔同步破壞。
> **平台適配層分離**：Claude 專用 `.claude/` 設定範本統一放置於 `templates/project-starter/.claude/`，不污染本 repo 根目錄核心。
> **跨平台編碼鐵律**：Windows 中文語系為 cp936/cp950，Python 文字 I/O 一律明確指定編碼——`subprocess.*(text=True)` 必加 `encoding="utf-8", errors="replace"`（呼叫 Python 子程序再設 `PYTHONIOENCODING=utf-8`）；`open()`／`read_text()`／`write_text()` 必加 `encoding`；讀 JSON 設定檔用 `utf-8-sig` 防 BOM。由 `check_skills.py --check-encoding`（H6c，含於 `--all`）強制檢核。

## 跨平台路徑對照
- **macOS 專案路徑（本機硬碟）**：`~/Projects/antigravity-agent-setup`
- **Windows 專案路徑（本機硬碟）**：`C:\Users\USER\Projects\antigravity-agent-setup`
- **Google Drive 共用規則（`AGENTS.md`）**：
  - macOS：`/Users/<user>/Library/CloudStorage/GoogleDrive-<email> Drive/Ai agent/AGENTS.md`
  - Windows：`g:\我的雲端硬碟\Ai agent\AGENTS.md`
- **Google Drive Obsidian 駕駛艙（優先）**：
  - macOS：`/Users/<user>/Library/CloudStorage/GoogleDrive-<email> Drive/Ai agent/Obsidian Vault/01-專案與主題 (Projects)/Ai-agent初始設定-駕駛艙.md`
  - Windows：`g:\我的雲端硬碟\Ai agent\Obsidian Vault\01-專案與主題 (Projects)\<專案名稱>-駕駛艙.md`

## 常用檢核與同步指令（完成與否由檢查決定）
```bash
# 工作區防呆健檢（開工與收工必跑）
python scripts/workspace_doctor.py

# 全套硬檢核（H2 技能結構 + H3 五處同步 + H4 全域規則 + H5 README + H6 語法、資安與編碼）
python scripts/check_skills.py --all

# 故意放錯測試閉環（H7）
python -m unittest discover -s tests -v

# 安全五處技能同步（預設唯讀 dry-run；確認後再加 --apply）
python scripts/sync_skills.py
python scripts/sync_skills.py --apply
```

## 開工與收工規範
- **開工**：先執行 `python scripts/workspace_doctor.py` 與 `git fetch`，當工作樹完全乾淨且純粹落後遠端時自動執行 `git pull --ff-only`（有未提交變更或分歧時嚴禁自動合併／rebase），再讀取最新版 `ANTIGRAVITY.md`、`handoff.md`、`rubric.md`、Google Drive `Ai agent/AGENTS.md` 與 Obsidian 駕駛艙，分欄回報上次完成、失敗待修、受阻與未驗證狀態並等待方向。
- **收工（檢核優先一條龍）**：當使用者說「收工」時，依序執行：
  1. **先跑硬檢核**：執行 `python scripts/workspace_doctor.py`、`python scripts/check_skills.py --all` 與 `python -m unittest discover -s tests -v`，未全過絕不宣告完成。
  2. **更新交接與駕駛艙**：更新本專案 `handoff.md`（嚴格區分「已完成 / ❌ 失敗待修 / ⏸️ 受阻等外部條件 / 🧪 未驗證」）與 Google Drive Obsidian 駕駛艙（里程碑 > 30 行自動歸檔歷史日誌）。
  3. **五處同步 Skills（若有異動）**：執行 `python scripts/sync_skills.py --apply` 同步至 `~/.agents/skills/`、`~/.gemini/config/skills/`、`~/.claude/skills/`（保留 `synced/` 與 `.trash/`）、`~/.config/opencode/skills/` 與 Google Drive `Ai agent/.agents/skills/`，再以 `check_skills.py --check-sync` 確認雜湊 100% 一致。
  4. **納入 `chezmoi` 並推送（若有異動）**：以 `chezmoi add` 納入可攜式全域規則與自訂技能（嚴禁納入 `synced`、`~/.claude.json`、token、session、cache），提交並推送至 `<your-github>/dotfiles`（嚴禁 `--force`）。
  5. **上傳 GitHub 私有 Repo**：安全確認零機密後執行 `git commit` 與 `git push`，最後回讀驗證狀態。
