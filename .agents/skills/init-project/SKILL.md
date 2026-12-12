---
name: init-project
description: >-
  Initializes a new project workspace on local disk (Windows/macOS) combining the
  One-Desk Three-Cabinets workflow with Five-Layer Engineering and the Eight-Step Project
  Workflow. Reads global rules, creates SSOT entry files (ANTIGRAVITY.md <=200 lines with
  CLAUDE.md/AGENTS.md adapters), handoff.md (Failed/Blocked/Unverified split), rubric.md,
  specs/ skeleton (需求.md & 規格.md), .gitignore, mandatory dual-platform Harness gates
  (workspace_doctor.py, .claude/settings.json deny->ask->allow, .claude/hooks/stop_check.py
  with stop_hook_active anti-deadlock, .agents/hooks.json + pre_tool_guard.py +
  stop_check.py with continuationActive anti-deadlock) plus optional advanced gates
  (rubric-reviewer subagent, conditional .claude/rules/, run_loop.py, .mcp.example.json),
  and the Google Drive Obsidian cockpit, runs git init and initial commit, creates a
  PRIVATE GitHub repo via gh CLI (after confirmation), pushes to origin/main, and runs
  a final verification check.
  Use this skill when the user says 「初始化專案」, 「專案初始化」, or 「建新專案骨架」.
  Don't use for resuming an existing project (use start-work) or requirement discovery
  interviews (run rdq first).
---

# 初始化專案（init-project：一桌三櫃 × 五層工程 × 八步骨架）

> **核心原則**：不單靠 `.md` 文字約束！讓每個新專案在開工第一天就落在**本機硬碟**、具備**單一事實源藍圖（≤ 200 行）**、**是非可判定驗收表（`rubric.md`）**、**雙平台必裝 Harness 硬門禁（`.claude/` ＋ `.agents/hooks.json` ＋ `workspace_doctor.py`）**與**跨平台 Obsidian 駕駛艙**；其餘進階項目再依規模與屬性按需選配，不為複雜而過度工程。

## 觸發詞與邊界
- **適用觸發**：`初始化專案`、`專案初始化`、`建新專案骨架`、`補齊專案骨架`、`補建專案駕駛艙`（既有專案若缺少 `handoff.md`、`workspace_doctor.py` 或駕駛艙亦適用；既有一律不覆蓋）
- **不適用情境（負向邊界）**：
  - 專案需求還沒想清楚 → 先跑 **`rdq`** 產出需求規格卡與驗收條件，再來初始化。
  - 專案已建好，今天要接續開發 → 使用 **`start-work`**。

---

## 執行步驟

### 0. 確認專案位置（Git 專案嚴禁放雲端硬碟）
- Git 倉庫與程式碼一律建立於**本機硬碟**：
  - macOS：`~/Projects/<repo_name>`
  - Windows：`C:\Users\USER\Projects\<repo_name>`
- 若目前目錄位於雲端同步資料夾（`CloudStorage`、`GoogleDrive`、`我的雲端硬碟`、`My Drive`、`OneDrive`、`Dropbox`、`iCloud`），**立即停手不可 `git init`**：說明雲端逐檔非原子同步會破壞 `.git`（殘留 `.lock`、遺失 ref、蓋壞 `index`），提議改建於上述本機路徑並等使用者確認。
- Google Drive 僅放 Obsidian 駕駛艙、簡報交付物、**非私密大檔（模型權重／資料集／`.db`）**與私有設定備份；私密錄音／受試者資料／未去識別化個資亦嚴禁進任何同步資料夾。

### 1. 讀取全域設定並確認專案類型
1. 讀取全域規則檔（`~/.gemini/GEMINI.md` / `~/.claude/CLAUDE.md` / `~/.agents/AGENTS.md`），確認：
   - GitHub 帳號（預設 `XiaoYuO3O`）、預設**私有倉庫（`--private`）**政策
   - 跨平台 Google Drive Obsidian Vault 路徑
   - 本機 Git 作者（`git config user.name` / `user.email`；未設定時補設為 `XiaoYuO3O` 與 `XiaoYuO3O@users.noreply.github.com`）
2. 讀取 `rdq` 結論或 `specs/需求.md`，確認「**專案規模級別**」與「**業務屬性**」（若尚未經 `rdq` 判定，先詢問使用者確認）：
   - **專案規模級別（決定骨架深度）**：
     - **`輕量專案（Lightweight）`**：建立核心精簡骨架——本機路徑、`ANTIGRAVITY.md`（≤ 200 行）＋`CLAUDE.md`/`AGENTS.md` 轉接、`handoff.md`、`specs/需求.md`、精簡版 `rubric.md`、**基礎必裝雙平台 Harness 門禁**（6 檔：`scripts/workspace_doctor.py`、`.claude/settings.json`、`.claude/hooks/stop_check.py`、`.agents/hooks.json`、`.agents/hooks/pre_tool_guard.py`、`.agents/hooks/stop_check.py`）、`.gitignore`、Obsidian 駕駛艙與私有 GitHub 倉庫（`main` 分支）；僅**跳過** `specs/規格.md` 狀態機、`.claude/agents/rubric-reviewer.md`、`scripts/run_loop.py` 與 `.mcp.example.json`（日後擴大再補裝）。
     - **`完整八步＋五層工程（Full）`**：在基礎必裝上完整建置上述全部骨架，**額外納入** `specs/規格.md`（Mermaid 流程圖＋狀態機＋紅隊紀錄）、凍結版 `rubric.md`、`.claude/agents/rubric-reviewer.md`，並按需選配 `scripts/run_loop.py`、`.mcp.example.json`、`.claude/rules/`。
   - **業務屬性附加規則（可與規模級別正交疊加）**：
     - **標準程式／研究專案**：依上述規模級別建立即可。
     - **知識庫／教材三層專案（一桌三櫃）**：額外建立 `Clipping/`（唯讀）、`創作庫/`（唯讀）、`知識庫/`，補齊 `.claude/rules/readonly-assets.md`，並由 `.claude/settings.json` 與 `.agents/hooks/pre_tool_guard.py` 雙邊用 `deny` 鎖死 `Clipping/` 與 `創作庫/` 寫入。
     - **教育互動網頁／Firebase 專案**：強制把「**學生端去識別化（只收班級＋座號，嚴禁真實姓名）**」寫入藍圖與 `rubric.md` 硬檢核條目。
     - **實驗室／AI 模型與資料集專案（含非私密大檔）**：按需於 Google Drive 依既有慣例建立 `Ai agent/<專案名稱>/` 存放非私密大檔與交付物，並把路徑寫入 `ANTIGRAVITY.md` 與 `handoff.md`；無大檔之一般純程式專案不建空資料夾。

### 2. 建立跨 Agent 互通與八步流程骨架（既有一律不覆蓋）
範本來源：`antigravity-agent-setup/templates/project-starter/`（若本機可讀取則優先參考該處最新版範本；既有檔案絕不覆蓋，僅補齊缺少檔案）：

1. **單一事實源藍圖（SSOT，防止多檔雙寫飄移）**：
   - **`ANTIGRAVITY.md`**（主規則檔，**嚴守 ≤ 200 行**）：只放專案目標（2～3 行）、可直接複製的常用指令、常駐紅線（安全／去識別化／Git 本機原則）與完成定義。
   - **`CLAUDE.md`**：精簡寫 `@ANTIGRAVITY.md` 並註明動態進度請讀 `handoff.md`（改一次主檔全部 Agent 同步生效）。
   - **`AGENTS.md`**：同樣精簡指向 `ANTIGRAVITY.md` 與 `handoff.md`，供 Codex / OpenCode / AntiGravity 互通。
2. **動態交接單 `handoff.md`**：
   - 載明 Windows / macOS 本機路徑、Google Drive Obsidian 駕駛艙路徑、GitHub 遠端網址，並內建標準五區塊：**✅ 已完成**、**❌ 失敗／待修**、**⏸️ 受阻／等外部條件**、**🧪 未驗證**、**🎯 下次開工建議下一步**。
3. **八步流程文件骨架**：
   - **`specs/需求.md`**（承接 `rdq` 規格卡與非目標排除項）
   - **`specs/規格.md`**（依八步 Step 4 順序保留：`1. Mermaid 流程圖` → `2. Mermaid 狀態機` → `3. 規格與資料契約` → `4. 紅隊挑錯紀錄`）
   - **`rubric.md`**（是非可判定驗收條件表：硬檢核＋軟檢核，明確禁用模糊形容詞）
4. **跨平台工作區健檢腳本 `scripts/workspace_doctor.py`**（純 Python 標準庫零依賴，檢查雲端路徑防呆、`.lock`、HEAD、敏感檔追蹤與唯讀遠端差異）。
5. **Obsidian 專案駕駛艙（跨電腦優雅降級）**：
   1. **優先建於 Google Drive 跨機同步 Vault**（父目錄不存在則自動建立；既有檔案絕不覆蓋）：
      - macOS：自動偵測 `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/Obsidian Vault/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md`
      - Windows：`g:\我的雲端硬碟\Ai agent\Obsidian Vault\01-專案與主題 (Projects)\<專案名稱>-駕駛艙.md`
   2. **未掛載 Google Drive 時（如新電腦尚未安裝雲端硬碟）**：回退至本機備份 Vault（macOS `~/Documents/Obsidian Vault/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md`、Windows `C:\Users\<USER>\Documents\Obsidian Vault\01-專案與主題 (Projects)\<專案名稱>-駕駛艙.md`）。
   3. **連本機 Vault 皆無時（如遠端 VM）**：不阻擋初始化，改於 `handoff.md` 的 `🧪 未驗證項目` 註明待回有雲端之電腦補建駕駛艙。
   - 內含跨平台本機路徑、GitHub 連結、里程碑（註明超過 30 行自動歸檔至 `<專案名稱>-歷史日誌.md`）、決策與踩坑專區、接續點。
6. **按需建立 Google Drive 對應專案資料夾（僅限有非私密大檔或交付物時）**：
   - 依既有專案慣例建立：macOS `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/<專案名稱>/` 或 Windows `g:\我的雲端硬碟\Ai agent\<專案名稱>\`，並將路徑寫入 `ANTIGRAVITY.md` 與 `handoff.md`。
   - 若當前環境未掛載 Google Drive，不阻擋初始化，改寫入 `handoff.md` 的 `🧪 未驗證項目` 待回本機／裝好雲端後補建；**絕不將 `.git`、私密錄音或未去識別化個資放入其中**。
   - 一般純程式專案無大檔需求時，維持精簡，**不建立空的雲端專案資料夾**。

### 3. 補齊必裝 Harness 硬門禁與按需進階選配（不單靠 `.md` 約束）
優先透過一鍵腳本補齊雙平台必裝 Harness 門禁（**既有一律不覆蓋**，並依 OS 自動適配 Windows `python`／macOS `python3`）：
```bash
python <antigravity-agent-setup>/scripts/init_project_harness.py --target <專案路徑> --scale <lightweight|full>
# 先唯讀預覽加 --dry-run；既有專案補齊門禁加 --harness-only；知識庫專案加 --with-kb
```
#### A. 預設必裝（每個專案初始化皆補齊，涵蓋雙平台權限與 Stop Hook 防死鎖）
1. **`.claude/settings.json`（權限評估順序：`deny` → `ask` → `allow`）**：
   - `deny`：鎖定讀寫 `.env`、`.env.*`、私鑰憑證檔，以及寫入 `Clipping/` 與 `創作庫/`；阻擋 `git push --force/-f`、`rm -rf /`。
   - `ask`：保護 `git push`、`git reset --hard`、`gh repo create`、`firebase deploy`。
   - `allow`：放行唯讀檢核腳本（`python scripts/workspace_doctor.py`、`python scripts/check_*`、`unittest`、`pytest`）。
   - **Windows 平台警語**：原生 Windows 沒有內建指令沙箱，執行高風險或外部來源程式碼時須改於 **WSL2** 隔離執行。
2. **`.claude/hooks/stop_check.py`（Claude Code Stop Hook）**：
   - 收工前自動跑 `workspace_doctor.py --offline --block-only` 與 `check_*.py`；未通過時將缺陷理由印至 `stderr` 並以 **`sys.exit(2)`** 擋下。
   - **必備防死鎖機制**：讀取 stdin JSON 事件，若 `event.get("stop_hook_active")` 為 `True` 立即 `sys.exit(0)` 放行，避免無限卡死。
3. **`.agents/hooks.json` ＋ `.agents/hooks/`（AntiGravity 專屬 Harness 門禁）**：
   - `pre_tool_guard.py`（`PreToolUse`）：`deny → force_ask → allow` 鎖定 `.env`、私鑰、唯讀目錄（`Clipping/`、`創作庫/`）與高危指令，並對未列白名單指令維持 `ask` 不繞過權限。
   - `stop_check.py`（`Stop` Hook）：自動執行專案檢核，必含 `continuationActive` 防死鎖與非 `NO_TOOL_CALL` 安全放行（`hooks.json` 執行工作目錄為 `.agents/`，故指令寫 `python hooks/...` 或 macOS `python3 hooks/...`）。

#### B. 進階按需選配（依規模與屬性啟用）
4. **`.claude/agents/rubric-reviewer.md`（`Full` 專案必裝，輕量專案選配）**：
   - 僅授權唯讀工具（`Read, Glob, Grep`），以乾淨視窗依凍結版 `rubric.md` 先列證據再評分，絕不修改檔案。
5. **`.claude/rules/readonly-assets.md`（知識庫專案必裝，其餘按需）**：
   - 使用 YAML frontmatter 的 `paths:` 指定特定檔案模式才載入，不浪費常駐 Context Window。
6. **`scripts/run_loop.py` 與 `.mcp.example.json`（按需選配，對應 `--with-loop`／`--with-mcp`）**：
   - 需反覆檢核→修復才啟用 `run_loop.py`；高工具量官方 MCP 放 `.mcp.json` 不吃全域視窗。

> [!WARNING]
> **外來 Skill / MCP 資安四判準**：若新專案預計安裝任何第三方 Skill 或 MCP，必先確認 ① 官方或作者本人 repo、② **先讀過內容與腳本再安裝**（含腳本者漏洞風險高 2 倍以上）、③ 最小權限（先唯讀、絕不給刪除）、④ 實測不用就拆除。

### 4. 建立 `.gitignore`、執行 `git init` 與首次本地提交
1. 建立或檢查 `.gitignore`（涵蓋 OS 暫存檔、`.env` / `.env.*` / `!.env.example` / `*.pem` / `*.key`、`*-firebase-adminsdk-*.json` / `*service*account*.json`、`CLAUDE.local.md`、Python `.venv/` / `__pycache__/`、Node `node_modules/` / `dist/`、日誌與暫存 `*.log` / `tmp/`、**實驗室大檔排除：`*.safetensors` / `*.gguf` / `*.pt` / `*.pth` / `*.onnx` / `*.db` / `*.sqlite` / `*.sqlite3` / `data/` / `models/`；非私密大檔改存 Google Drive 對應專案資料夾**）。
2. 若尚無 `.git/`，執行 `git init -b main`（若有子目錄巢狀 `.git`，先詢問使用者是否整併）。
3. 執行 `git status` 安全檢查（零機密檔、零個資），接著 `git add -A` 與 `git commit -m "初始化專案：建立藍圖、交接單、驗收表與工作區健檢"`。

### 5. 建立 GitHub 遠端私有倉庫並推送（需確認名稱與權限）
1. 決定合法英文 kebab-case `<repo_name>`；**預設一律 `--private`**（公開前必先取得使用者明確認可；若為免費版 GitHub Pages 公開給學生使用，提醒零 API Key 外洩或改建議 Firebase Hosting）。
2. 經確認後以 `gh` CLI 建立並推播：
   ```bash
   gh repo create <GitHub帳號>/<repo_name> --private --source=. --remote=origin --push
   ```
   （若遠端已存在則改用 `git remote add/set-url origin` 後 `git push -u origin main`。）

### 6. 收尾程式化驗證與回報（必做）
1. 執行 `python scripts/workspace_doctor.py`（macOS 用 `python3`）確認輸出為 `[OK]`（Exit Code `0`），並執行 `python <antigravity-agent-setup>/scripts/init_project_harness.py --target . --scale <lightweight|full> --verify-only` 驗證全部必裝 Harness 檔案與防死鎖保護已到位，最後以 `git status -sb` 與 `git remote -v` 確認本地與 `origin/main` 同步、無敏感檔追蹤。
2. 以繁體中文簡潔回報：
   - 已建立的本機骨架檔案清單、Obsidian 駕駛艙路徑，以及（若有）Google Drive 對應專案資料夾路徑或未掛載降級備忘
   - 已啟用的雙平台必裝與選配 Harness 門禁、`workspace_doctor.py` 與 `--verify-only` 實測結果
   - 建立之**私有** GitHub 倉庫網址與首次推送狀態
   - 引導下一步：完善 `rubric.md` / `specs/需求.md`（`rdq`）、查文獻（`paper-research`），或進八步 Step 4 畫 Mermaid 流程圖與狀態機。
