---
name: 11-workspace
description: >-
  Coordinates the cross-platform (Windows & macOS) project workspace lifecycle combining
  One-Desk Three-Cabinets with Five-Layer Engineering: local-disk project initialization,
  read-only start-work checks, verification-first end-work sync, independent rubric
  grading, and weekly harness reviews. Use when the user asks about workspace workflow
  setup, 「建立工作模式」, 「工作區流程」, or how init-project / start-work / end-work
  work together. Don't use for directly executing a single phase (use init-project,
  start-work, end-work, rdq, rubric-grader, or weekly-harness-review directly instead).
---

# 專案工作區與跨平台開工／收工總覽（`11-workspace`）

> 適用於 **Windows 與 macOS 雙平台**，跨 Claude Code、AntiGravity、Codex 與 OpenCode 互通。核心鐵律：**Git 專案與程式碼一律放本機硬碟（僅透過 GitHub 同步），Obsidian 駕駛艙與交付物放 Google Drive**。

## 觸發詞與邊界
- **適用觸發**：`建立工作模式`、`工作區流程`、`說明開工與收工怎麼配合`、`11-workspace`
- **不適用情境（負向邊界）**：
  - 直接執行單一階段動作時，勿停留在本總覽技能，請直接啟用對應專職技能：需求釐清用 `rdq`、建新專案用 `init-project`、日常開工用 `start-work`、日常收工用 `end-work`、驗收審查用 `rubric-grader`、每週規則清理用 `weekly-harness-review`。

## 1. 全生命週期技能分工圖（八步流程 × 五層工程）

| 階段 | 建議技能 | 核心產出與紅線 |
| :--- | :--- | :--- |
| **需求與驗收（Step 1–2）** | `rdq` | `specs/需求.md`＋是非可判定凍結版 `rubric.md`（禁用模糊形容詞） |
| **初始化專案** | `init-project` | 本機 `~/Projects/` 或 `C:\Users\USER\Projects\`、SSOT 藍圖（≤ 200 行）、`handoff.md`、`workspace_doctor.py`、**必裝雙平台基礎 Harness 門禁（`.claude/`＋`.agents/hooks.json`）**、按需進階選配、Google Drive 駕駛艙與 `--private` GitHub 庫 |
| **前例與文獻（Step 3）** | `paper-research` | 核實 URL＋頁碼來源、NotebookLM 跨文獻統整、Obsidian `Clipping/` 與 `知識庫/`（無來源不用） |
| **開工接續** | `start-work` | 先跑 `workspace_doctor.py` 防呆 → `git fetch`（工作樹乾淨且純粹落後時自動安全 `git pull --ff-only`，分歧或有改動時禁止自動合併）→ 讀最新版藍圖／`handoff.md`／駕駛艙 → 拆開呈現失敗／受阻／未驗證項 |
| **獨立驗收（Step 6）** | `rubric-grader` | 先跑檢核程式（Exit Code），再交乾淨視窗唯讀子代理依凍結 `rubric.md` 先列證據後評分（**不自評**） |
| **收工同步** | `end-work` | **先跑檢核再宣告完成** → 更新 `handoff.md`（分開記失敗／受阻／未驗證）與駕駛艙（> 30 行歸檔歷史日誌）→ 安全 commit/push（嚴禁 `--force`）→ 條件式五處同步 Skills 與 `chezmoi` |
| **每週規則掃除（Step 8）** | `weekly-harness-review` | 檢查藍圖 ≤ 200 行、駕駛艙 ≤ 30 行、規則升級階梯、外來 Skill/MCP 資安、刪過時規則 |

## 2. 跨平台路徑對照（不可混放）
- **本機專案工作區（唯二合法 `.git` 位置）**：
  - Windows：`C:\Users\USER\Projects\<repo>`
  - macOS：`~/Projects/<repo>`
- **Google Drive Obsidian 專案駕駛艙（優先）**：
  - Windows：`g:\我的雲端硬碟\Ai agent\Obsidian Vault\01-專案與主題 (Projects)\<專案名稱>-駕駛艙.md`
  - macOS：依全域規則檔所載路徑，或自動偵測 `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/Obsidian Vault/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md`
- **全域 Skills 五處同步目標**（搭配 `scripts/sync_skills.py` 與 `scripts/check_skills.py --check-sync`）：
  1. `~/.agents/skills/`
  2. `~/.gemini/config/skills/`
  3. `~/.claude/skills/`（保留 `synced/` 與 `.trash/` 不動）
  4. `~/.config/opencode/skills/`
  5. Google Drive `Ai agent/.agents/skills/`
  - 異動後以 `chezmoi add` 納入可攜式規則與自訂技能並推送至 `<your-github>/dotfiles`（**嚴禁納入 `synced/`、`~/.claude.json`、token、session、cache、`.env`**）。

## 3. 執行檢核與防呆紅線
- 切勿在 Google Drive / OneDrive / Dropbox / iCloud 內操作 `.git`。
- 開工僅在工作樹完全乾淨且純粹落後遠端時自動執行 `git pull --ff-only`；未經使用者確認不執行 `git merge`/`rebase`、`chezmoi update`、`git push` 或公開倉庫。
- 每次調整工作區結構後，執行 `python scripts/workspace_doctor.py`（macOS 用 `python3`）確認 0 個 `[阻擋]` 才算完成。
