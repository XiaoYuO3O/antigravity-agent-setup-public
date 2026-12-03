---
name: start-work
description: >-
  Starts a work session by running a workspace health check (blocking cloud-drive .git
  corruption and stale locks), checking local and remote Git status via git fetch and
  automatically fast-forwarding (git pull --ff-only) the project repo when the working
  tree is clean and strictly behind origin (never force-merging or rebasing), then reading
  the up-to-date project blueprint/handoff/rubric/spec files and Google Drive Obsidian
  Vault project cockpit, reporting structured progress (separating Failed, Blocked, and
  Unverified items), and waiting for user direction.
  Use this skill when the user says 「開工」, 「專案繼續」, 「我來了」, 「上次做到哪」,
  「我們繼續」, or 「接下來」. Don't use for initializing a brand-new project
  (use init-project), wrapping up and pushing work (use end-work), or deep weekly rule
  audits (use weekly-harness-review).
---

# 開工（start-work）

> **核心目標**：跨 Windows 與 macOS 零斷層接續專案。先做工作區防呆健檢，再**優先拉取遠端最新進度**（工作樹乾淨且純粹落後時自動安全 `git pull --ff-only`），接著以最小 Context 載入最新版「藍圖＋交接單＋驗收條件索引＋Obsidian 駕駛艙」，輸出清晰摘要後等待使用者選擇方向。

## 觸發詞與邊界
- **適用觸發**：`開工`、`專案繼續`、`<專案名稱> 專案繼續`、`我來了`、`上次做到哪`、`我們繼續`、`接下來`
- **不適用情境（負向邊界）**：
  - 建立全新專案與 GitHub 倉庫 → 使用 `init-project`
  - 結束工作、寫交接並 commit/push → 使用 `end-work`
  - 全面檢視規則膨脹、Hook 與外來 Skill 資安 → 使用 `weekly-harness-review`

---

## 執行步驟

### 0. 工作區健檢（防止雲端同步破壞 Git，最先執行）
1. **確認專案位置**：若專案路徑位於雲端同步資料夾（含 `CloudStorage`、`GoogleDrive`、`我的雲端硬碟`、`My Drive`、`OneDrive`、`Dropbox`、`iCloud`）**且含 `.git`**：
   - **醒目警告阻擋**：雲端硬碟逐檔非原子同步會破壞 `.git`（殘留 `.lock`、分支 ref 遺失、`index` 損毀、雙機互蓋）。
   - 若目錄內有 `已搬家-README.md` 或 `handoff.md`／`ANTIGRAVITY.md` 載明本機 clone 路徑，告知正確本機路徑並請使用者於該路徑重新開工；**不在舊雲端路徑繼續寫程式**。
   - 若尚未搬家，提議搬遷至本機硬碟（macOS `~/Projects/<repo>`、Windows `C:\Users\USER\Projects\<repo>`）並等待確認，絕不擅自搬移或刪除。
2. **優先執行專案自帶健檢腳本**：
   - 若存在 `scripts/workspace_doctor.py`，執行 `python scripts/workspace_doctor.py`（macOS 用 `python3`），將結果納入開工摘要；出現 **`[阻擋]`（Exit Code 2）** 時先解決阻擋，不開始寫程式。
3. **無健檢腳本時手動唯讀檢查**：
   - 檢查 `.git` 內是否有殘留 `*.lock`（PowerShell：`Get-ChildItem .git -Recurse -Filter *.lock`；macOS：`find .git -name '*.lock'`）。
   - 執行 `git rev-parse --verify HEAD` 確認分支頭正常；若顯示 `No commits yet` 或上游 `[gone]` 而 `git ls-remote origin` 明明有提交，即為雲端同步損毀，需經使用者同意後才修復或重新 clone 至本機。

### 1. 優先拉取遠端最新進度（安全快轉 `git pull --ff-only`）
在讀取 `handoff.md` 與藍圖前，先分別對「**當前專案倉庫**」、「**Obsidian Vault**（若為 Git 倉庫）」與「**`~/.local/share/chezmoi`（`dotfiles`）**」檢查遠端狀態並優先快轉同步：
1. `git status -sb`（目前分支、未暫存／未提交變更、未追蹤檔案）與 `git remote -v`（遠端網址）
2. 若有遠端，執行 `git fetch`，接著檢視差異：
   - PowerShell 務必加單引號避免 `@{u}` 被誤判為雜湊表：`git log 'HEAD..@{u}' --oneline` 與 `git log '@{u}..HEAD' --oneline`
   - macOS / bash：`git log HEAD..@{u} --oneline` 與 `git log @{u}..HEAD --oneline`
3. **安全自動快轉規則（優先對齊最新進度）**：
   - 當「步驟 0 無 `[阻擋]`」且「本地工作樹完全乾淨（`git status --porcelain` 為空）」且「純粹落後遠端（`HEAD..@{u}` 非空、`@{u}..HEAD` 為空）」時，**直接執行 `git pull --ff-only`** 拉取遠端最新進度，確保接下來讀取的 `handoff.md` 與專案規則皆為最新版本，並於開工摘要回報已拉取的 commit。
   - 若本機有 `chezmoi`，順帶跑一次唯讀 `chezmoi status` 確認是否有未納入異動；若 `dotfiles` 落後遠端，請在摘要醒目提醒並於使用者確認後再執行 `chezmoi update`。

> [!IMPORTANT]
> **安全防呆禁令**：僅在工作樹乾淨且純粹落後遠端時才自動執行 `git pull --ff-only`；若本地有未提交變更、與遠端分歧（同時領先與落後）或 `--ff-only` 失敗，**嚴禁自動執行 `git merge`、`git rebase`、`git reset` 或 `chezmoi update`**，必須在摘要中醒目標示待拉取的 commit 與風險，等待使用者確認處理方式。

### 2. 讀取最新版專案脈絡與 Obsidian 專案駕駛艙（控制 Context 預算）
1. **專案根目錄核心檔（跨 Claude Code / AntiGravity / Codex / OpenCode 互通）**：
   - 必讀：`handoff.md`（動態交接進度）與主規則檔（`ANTIGRAVITY.md` / `CLAUDE.md` / `AGENTS.md`，不區分大小寫；若上層目錄存在 `AGENTS.md` 亦一併讀取）。
   - 若以上皆無，依序回退檢查 `README.md`、`SPEC.md`、`PLAN.md`、`GEMINI.md`；完全沒有時建議先執行 `rdq` 或 `init-project`。
   - **五層工程檔案存在性盤點（只讀索引／確認是否存在，不盲目塞爆視窗）**：
     - 檢查是否存在 `rubric.md`、`specs/需求.md`、`specs/規格.md`、`.claude/settings.json`、`.claude/hooks/`、`scripts/check_*.py`。
     - 若主規則檔超過 **200 行**，於摘要溫和提醒可用 `weekly-harness-review` 瘦身。
2. **Obsidian 專案駕駛艙（優先雲端跨機同步版，含雲端 VM 優雅降級）**：
   - 依全域規則檔所載路徑定位 Vault（未指定時依序自動偵測）：
     1. **雲端跨機同步 Vault（優先）**：
        - macOS：自動偵測 `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/Obsidian Vault`
        - Windows：`g:\我的雲端硬碟\Ai agent\Obsidian Vault`（或 `g:\My Drive\Ai agent\Obsidian Vault`）
     2. **本機備份 Vault（回退）**：
        - macOS：`~/Documents/Obsidian Vault`
        - Windows：`C:\Users\<USER>\Documents\Obsidian Vault`
   - 只讀取 `<Obsidian Vault>/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md`（**絕不廣泛掃描其他私人筆記**）。若進度區累積超過 30 行，於摘要註記下次收工可自動歸檔至歷史日誌。
   - **多倉庫與雲端 VM 優雅降級**：
     - 若工作區同時掛載多個 Git 倉庫，逐一檢查健康度與遠端狀態，但**僅讀各倉庫核心藍圖與 `handoff.md`**，避免一次展開大量檔案塞爆視窗。
     - 若執行於遠端 Linux VM／容器環境（未掛載 Google Drive 或未安裝 `chezmoi`），於摘要註明環境限制即可，不視為 `[阻擋]`。

### 3. 輸出結構化開工摘要
以簡潔繁體中文輸出四段摘要：
1. **專案與跨裝置同步狀態**
   - 工作區健檢結果（是否位於本機硬碟、`.git` 是否健康、有無 `[阻擋]`）
   - 專案倉庫、Obsidian Vault、`chezmoi` 各自與遠端同步狀態（若已自動執行 `git pull --ff-only`，列出剛拉取的最新 commit；若因有未提交修改或分歧而未拉取，醒目提醒）
   - 讀取到的專案核心檔、Obsidian 駕駛艙與已偵測到的五層工程門禁檔（`rubric.md` / `settings.json` / `hooks` / `check_*.py`）
2. **上次進度與關鍵決策／踩坑摘要**
   - 精簡條列上次已完成里程碑與踩坑備忘
3. **未結狀態分欄（若 `handoff.md` 有記載必清楚拆開）**
   - **❌ 失敗／待修（Agent 可修）**
   - **⏸️ 受阻／等外部條件（需人類或外部資源解鎖）**
   - **🧪 未驗證項目（尚未跑過檢核或測試）**
4. **建議下一步方向（2～4 個編號具體選項）**
   - **優先序鎖定**：若 `❌ 失敗／待修` 非空，強制將修復該缺陷列為第 1 項；若無失敗項，優先排入當前環境可直接驗證的 `🧪 未驗證項目` 或主要里程碑。

### 4. 收尾檢核與等待確認
- 輸出前自我確認：**未擅自修改任何專案程式碼、未在有未提交修改或分歧時強制合併、未未經確認執行 `chezmoi update`**。
- 明確詢問使用者：「**這次想從哪個方向開始？（若有需要補做同步或 `chezmoi update`，請一併告訴我）**」並停止動手直到使用者確認。
