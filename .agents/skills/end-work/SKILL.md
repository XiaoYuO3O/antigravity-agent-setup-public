---
name: end-work
description: >-
  Wraps up a work session by first running deterministic verification checks (workspace
  doctor, test suites, check_*.py scripts) so completion is decided by checks rather than
  self-claim, updating handoff.md (explicitly separating Failed vs Blocked vs Unverified
  items) and the Google Drive Obsidian Vault project cockpit (auto-archiving when over
  30 lines), syncing modified global skills across all 5 locations and chezmoi dotfiles
  (excluding secrets/synced/cache), and committing and pushing the project repo without
  force-push.
  Use this skill when the user says 「收工」, 「下班」, 「同步」, or 「換電腦繼續做」.
  Don't use for starting a session (use start-work) or full rule hygiene audits
  (use weekly-harness-review).
---

# 收工（end-work）

> **核心目標**：遵循「**完成與否由檢查決定，不由 Agent 自己宣布**」鐵律。先跑檢核與安全掃描，再把今日進度、失敗／受阻／未驗證項目、關鍵決策與踩坑沉澱進 `handoff.md` 與 Google Drive Obsidian 駕駛艙，條件式同步全域 Skills 與 `chezmoi`，最後安全 `commit` 並 `push`，讓 Windows 與 macOS 無縫接力。

## 觸發詞與邊界
- **適用觸發**：`收工`、`下班`、`同步`、`換電腦繼續做`
- **不適用情境（負向邊界）**：
  - 剛打開專案想知道做到哪 → 使用 `start-work`
  - 定期掃除過時規則、檢查外來 Skill 資安 → 使用 `weekly-harness-review`

---

## 執行步驟

### 1. 盤點今日變更並優先跑程式化檢核（Verify First）
1. 盤點變更：執行 `git status`、`git diff --stat` 與（若有今日提交）`git log --since="today" --oneline`。
2. **執行專案檢核門禁（有就必跑，不可跳過）**：
   - 若存在 `scripts/workspace_doctor.py`：執行 `python scripts/workspace_doctor.py`（macOS 用 `python3`）。
   - 若存在 `scripts/check_*.py`、專案測試套件（`pytest` / `python -m unittest` / `npm test`）或 `.claude/hooks/stop_check.py`：對本次有異動的範圍實際執行檢核並記錄確切輸出與 Exit Code。
   - **紅線原則**：若任何檢核失敗或出現 **`[阻擋]`**，**嚴禁在交接單寫成「已完成」**——必須先修復，或明確告知使用者並歸入 `handoff.md` 的「❌ 失敗／待修項目」。

### 2. 更新專案交接檔（`handoff.md` / `antigravity.md`）
- 若專案已有 `handoff.md`，**優先更新 `handoff.md`**（慢變動規則保留於 `ANTIGRAVITY.md` / `CLAUDE.md` / `AGENTS.md`，絕不雙寫飄移）。
- 若僅有單一 `antigravity.md`，更新該檔進度區；若皆無則新建 `handoff.md`。
- **`handoff.md` 必填結構（嚴格區分「失敗」、「受阻」與「未驗證」）**：
  1. **✅ 本次已完成事項**（僅列已通過檢核或實測之項目，附具體檔名／檢核證據）
  2. **❌ 失敗／待修項目（Failed — Agent 或程式可修）**：寫清錯誤訊息、檔案行號、重現指令與建議修法（無則註明「無」）
  3. **⏸️ 受阻／等外部條件（Blocked — 需人類或外部資源解鎖）**：寫清等待條件（如網頁開通權限、瀏覽器登入、等使用者拍板）與解鎖後接續動作（無則註明「無」）
  4. **🧪 未驗證項目（Unverified）**：列出已改動但尚未實測／尚未經 `rubric-grader` 審查的項目（無則註明「無」）
  5. **🎯 下次開工建議下一步**（2～4 條具體行動）

### 3. 更新 Obsidian 專案駕駛艙（優先雲端跨機同步版）
1. **定位 Obsidian Vault（依全域規則檔所載路徑，未指定時自動偵測）**：
   - **雲端跨機同步 Vault（優先）**：
     - macOS：自動偵測 `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/Obsidian Vault`
     - Windows：`g:\我的雲端硬碟\Ai agent\Obsidian Vault`（或 `g:\My Drive\Ai agent\Obsidian Vault`）
   - **本機備份 Vault（回退）**：
     - macOS：`~/Documents/Obsidian Vault` ｜ Windows：`C:\Users\<USER>\Documents\Obsidian Vault`
2. **更新專案駕駛艙（嚴守 30 行自動歸檔規則）**：
   - 路徑：`<Obsidian Vault>/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md`（若已存在就原地更新，不另建重複檔）。
   - 同步寫入：最新更新時間、GitHub 連結、精簡里程碑、**關鍵決策與踩坑紀錄**、受阻提醒與下次開工接續點（**嚴禁寫入密碼、API Key、Token、Cookie 或未去識別化學生個資**）。
   - **30 行自動歸檔**：若進度里程碑累積超過 **30 行**，自動將較舊紀錄搬移至同目錄 `<專案名稱>-歷史日誌.md`，於駕駛艙留下連結保護上下文空間。
3. 若該 Vault 本身為 Git 倉庫：執行安全檢查後 `git add -A`、`git commit` 與 `git push`（遇衝突嚴禁 `--force`）。
4. **研究成果論文化檢查（`paper-research` 階段 6）**：本次若跑出實驗數字、做出架構決策、遇到負面結果，或查到新的論文／專利／研究報告，確認已追加到 `<專案名稱>-研究成果與論文素材.md` 與調研筆記（全收錄制，含「已查未採用」）；沒有就略過，不新建空檔。

### 4. 規則沉澱檢視（八步 Step 8 輕量提點）
回顧本次對話是否發生「值得升級成規則的教訓」：
- 同一個錯**第二次出現** → 詢問是否補進 `ANTIGRAVITY.md` / `CLAUDE.md`（或條件規則 `.claude/rules/`）。
- 違反代價極高／不可逆的紅線 → 詢問是否升級為 `.claude/settings.json` `deny`/`ask` 或 `Stop Hook`。
- 同一個流程**第三次重複做** → 建議封裝成 `SKILL.md`。
- （不擅自把過多碎規則硬塞進藍圖，維持主規則檔 **≤ 200 行**；定期大掃除交給 `weekly-harness-review`。）

### 5. 專案倉庫安全掃描與 `git add` → `commit` → `push`
1. **位置與健康檢查**：
   - 若尚未 `git init`，先告知並確認是否初始化。
   - 若位於雲端同步資料夾且含 `.git`，提交前先警告風險並建議推送後搬家至本機硬碟。
   - 若 `workspace_doctor.py` 回報 `[阻擋]`（殘留 `.lock`、HEAD 損毀、機密檔被追蹤），**立即停止提交並先排除阻擋**。
2. **提交前機密與大檔檢查**：
   - 檢視 `git status` 與 `git diff --cached`，確認零 `.env`、API Key、OAuth Token、Cookie、私密錄音、學生真實姓名欄位，以及模型權重（`.safetensors`、`.gguf`、`.pt`、`.pth`、`.onnx`）、資料庫（`.db`、`.sqlite`、`.sqlite3`）、資料集（`data/`、`models/`）或超大暫存檔；必要時補進 `.gitignore`，**被排除之非私密大檔改存 Google Drive 對應專案資料夾以保證專案完整**。
3. **提交與推送**：
   - 若有待提交變更，使用清楚的繁體中文訊息執行 `git commit -m "<摘要>"`。
   - 若已設定遠端，執行 `git push`（無上游分支時用 `git push -u origin <目前分支>`）。
   - **嚴禁 `git push --force`**：若遭拒（non-fast-forward），立即停止並回報使用者遠端有新提交。

### 6. 條件式同步跨 Agent 全域 Skills（五處）與 `chezmoi`（`dotfiles`）
- **僅在本次有新增或修改 `.agents/skills/` 或全域規則檔時執行**：
  1. 同步至**五處技能目錄**（若有 `scripts/sync_skills.py` 優先使用 `--dry-run` 確認再 `--apply`）：
     - `~/.agents/skills/`（通用 / Codex）
     - `~/.claude/skills/`（Claude Code，**嚴格保留既有 `synced/` 與 `.trash/` 不覆動**）
     - `~/.gemini/config/skills/`（AntiGravity）
     - `~/.config/opencode/skills/`（OpenCode）
     - 雲端備份（若有掛載）：Windows `g:\我的雲端硬碟\Ai agent\.agents\skills\` ／ macOS 自動偵測 `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/.agents/skills/`
  2. 若存在 `scripts/check_skills.py`，執行 `python scripts/check_skills.py --check-sync --check-global-rules` 確認雜湊 100% 一致。
  3. 同步 `chezmoi`（若有啟用）：僅針對變更的可攜式規則檔與自訂技能執行 `chezmoi add`（**嚴禁納入 `~/.claude/skills/synced`、`~/.claude.json`、token、session、cache、`.env`**），至 `~/.local/share/chezmoi` 檢查 `git status`，執行 `git add -A`、`git commit` 與 `git push` 至使用者的 `dotfiles` 遠端庫（遇衝突嚴禁 `--force`）。
- **雲端 VM／無掛載環境優雅降級**：若執行於未掛載 Google Drive 或無本機技能目錄／`chezmoi` 的遠端 VM，跳過雲端駕駛艙與五處同步，但**必須將「回本機（Mac/Windows）後需補跑之指令（`git pull --ff-only`、`sync_skills.py --apply`、`check_skills.py --all` 與補記駕駛艙）」明確寫入 `handoff.md` 的 `🧪 未驗證項目` 與 `🎯 下次開工建議下一步`**。
- **公開鏡像選配提醒**：若專案存在 `scripts/publish_public_mirror.py` 且本次有技能或範本更新，僅於收工回報提醒使用者確認後可執行 `--dry-run` / `--apply`，**絕不未經確認自動公開推送**。
- 若本次未改動任何全域規則或技能，直接跳過本步驟。

### 7. 最終驗證與收工回報
- 執行 `git status -sb`（專案倉庫與有異動的 `chezmoi`）與 `workspace_doctor.py`（若有），確認無未提交、無未推送、無阻擋項。
- **收尾防呆自檢（必做）**：
  - [ ] 所有宣告「已完成」的項目皆已通過對應硬檢核程式或實測（無跳過檢核口頭結案）。
  - [ ] 未提交任何 `.env`、API Key、Token、Cookie、私密錄音或未去識別化學生姓名，亦未執行 `git push --force`。
  - [ ] 若於雲端 VM 收工，已在 `handoff.md` 留下回本機補同步指令，避免跨機斷層。
- 以繁體中文簡潔回報：
  1. **檢核程式／測試執行結果**（附指令與 PASS/FAIL 狀態）
  2. **今日完成、失敗待修、外部受阻與未驗證摘要**（已寫入 `handoff.md` 與 Obsidian 駕駛艙）
  3. **專案倉庫 Commit 編號與 `git push` 狀態**
  4. **Obsidian 駕駛艙與 `chezmoi`（`dotfiles`）同步狀態**
  5. **下次開工接續點**（及若有觸發規則沉澱或公開鏡像提醒時一併列出）
