---
name: bootstrap-pc
description: >-
  One-stop cross-platform (Windows & macOS Intel/Apple Silicon) environment bootstrapper
  supporting two scenarios: (Mode A) restoring your own setup on a new computer via
  chezmoi dotfiles, and (Mode B) cloning and replicating this entire AI Agent architecture
  (25 skills, Five-Layer Engineering templates, and personalized global rules) for any new
  user directly from this GitHub repo. Performs a single consolidated read-only audit,
  presents a menu of core required tools (git, python 3.10+, uv, node/npm, gh) plus
  per-skill optional packages for one-time selection, batch-installs selected missing tools,
  configures MCP JSONs, hands off browser logins together, and transitions cleanly into
  rdq -> init-project. Use when the user says 「新電腦一鍵建置」, 「新電腦安裝」,
  「換電腦安裝套件」, 「複製這套 AI Agent 架構」, 「照這個 repo 建置環境」, or
  「bootstrap-pc」. Don't use for creating a new project repo (use init-project) or
  resuming an existing project (use start-work).
---

# 新電腦一鍵建置 × 跨使用者架構複製（`bootstrap-pc`）

> **核心目標**：同時支援 **情境 1（本人開新電腦 → 建置 → `rdq` → `init-project`）** 與 **情境 2（其他使用者把本 repo 丟給他的 AI Agent → 複製整套 AI Agent 架構）**。
> 堅持「**一次總體檢 ➔ 勾選需要套件只確認一次 ➔ 跨平台批次安裝與設定 ➔ 集中瀏覽器登入 ➔ 銜接 `rdq` / `init-project`**」，絕不逐個工具碎片詢問，也不寫死任何個人信箱或帳號。

## 觸發詞與邊界
- **適用觸發**：`新電腦一鍵建置`、`新電腦安裝`、`換電腦安裝套件`、`一鍵安裝全部環境`、`複製這套 AI Agent 架構`、`照這個 repo 建置環境`、`bootstrap-pc`
- **不適用情境（負向邊界）**：
  - 環境已就緒，要為新想法釐清需求 → 直接使用 **`rdq`**
  - 環境已就緒，要建立單一新專案骨架與私有庫 → 直接使用 **`init-project`**
  - 日常接續既有專案 → 使用 **`start-work`**

---

## 執行流程（四階段零碎念 SOP）

### 階段 0：靜默判別模式（模式 A vs 模式 B）
1. **模式 A（本人換新電腦｜跨機還原）**：使用者已有自己的 `chezmoi` dotfiles 遠端庫或既有全域規則檔，目的是快速還原既有跨機環境。
2. **模式 B（其他使用者從 GitHub Repo 複製整套架構）**：使用者剛 clone 或貼上本 repo 網址給自己的 AI Agent（AntiGravity / Claude Code / Codex / OpenCode），想複製這套 25 技能與五層工程架構。
   - **若為模式 B，在階段 1 總確認時一併收集一次個人化參數**（絕不套用原作者的帳號或信箱）：
     1. GitHub 帳號與 Git 作者 Email
     2. Obsidian Vault 路徑（選用；若無雲端硬碟則預設本機 `~/Documents/Obsidian Vault` 或 `C:\Users\<USER>\Documents\Obsidian Vault`）
     3. 是否要順便建立／綁定自己的 `chezmoi` dotfiles 庫（選用）

---

### 階段 1：一次唯讀全環境總體檢 ＋ 套件勾選菜單（只確認一次！）
**嚴禁逐個工具分批詢問！** 優先執行跨平台唯讀腳本 [scripts/audit_env.py](scripts/audit_env.py)（`python3 <skill_dir>/scripts/audit_env.py`，可加 `--json`；`<skill_dir>` 為本技能所在目錄，例如 `~/.claude/skills/bootstrap-pc`、`~/.agents/skills/bootstrap-pc`；在本 repo 內為 `.agents/skills/bootstrap-pc`）一次檢查 OS／CPU 架構（自動偵測 Intel Mac `x86_64` / Apple Silicon `arm64` / Windows）與下列套件狀態（不輸出帳密、Token 或私人筆記）：

#### A. 基礎必裝套件（跑 `rdq` → `init-project` → 五層工程檢核必備）
- `git`（版本控制與 `start-work` / `end-work`）
- `python` 3.10+ ＋ `uv`（執行 `workspace_doctor.py`、`check_skills.py`、`run_loop.py` 與 Python 工具管理）
- `node` ＋ `npm`（多數 MCP Server 與前端專案建置）
- `gh`（GitHub CLI，`init-project` 自動建私有庫必備）

#### B. 各 Skill 對應選配套件菜單（讓使用者勾選需要的編號，沒用到的不裝）
| 編號 | 對應 Skill | 所需套件／工具 | 備註 |
| :---: | :--- | :--- | :--- |
| **1** | `13-chezmoi` | `chezmoi` | 跨 Windows / Mac 同步全域規則與 Skills |
| **2** | `05-obsidian` / `06-second-brain` | `Obsidian` 桌面版 | 第二大腦與專案駕駛艙（支援雲端或本機 Vault） |
| **3** | `01-notebooklm` / `paper-research` | `notebooklm-mcp-cli`（`nlm` + MCP） | 論文／資料自動匯入 NotebookLM（Intel Mac 自動避坑） |
| **4** | `08-firebase` | `firebase-tools`（CLI + MCP） | Firebase Hosting / Firestore 開發 |
| **5** | `07-supabase` | `supabase` CLI | Supabase Postgres 後端開發 |
| **6** | `15-slides` | Python `python-pptx`、`Pillow`（選配 `LibreOffice`） | 自動化產出可編輯 `.pptx` 與轉圖品管 |
| **7** | `09-ollama` | `Ollama` | 本機離線大模型（體積較大，預設不勾） |

#### 單次總確認（只問這一次）
輸出「✅ 已安裝 ／ ❌ 缺少」總表＋上述選配編號表，向使用者發起**唯一一次確認**：
- 「請回覆要安裝的項目（例如：`基礎全裝 + 選配 1, 2, 3, 6`，或 `只裝基礎`）；若為模式 B 首次複製架構，請一併回覆你的 GitHub 帳號、Git Email 與是否使用 Obsidian。」

---

### 階段 2：跨平台批次安裝、複製 Skills 與設定（只裝勾選且缺少的項目）

#### 1. 依作業系統批次安裝勾選且缺少的軟體（已安裝自動跳過）
- **Windows（PowerShell + `winget` / `uv` / `npm`）**：
  - 先設 `$env:PYTHONUTF8 = '1'`。
  - 基礎：`winget install -e --accept-source-agreements --accept-package-agreements --id <ID>`（`Git.Git`、`Python.Python.3.12`、`astral-sh.uv`、`OpenJS.NodeJS.LTS`、`GitHub.cli`）。
  - 選配（依勾選）：`twpayne.chezmoi`、`Obsidian.Obsidian`、`uv tool install notebooklm-mcp-cli`、`npm install -g firebase-tools`、`winget install Supabase.CLI`、`uv pip install --system python-pptx Pillow`（或專案虛擬環境）、`Ollama.Ollama`。
- **macOS（Homebrew / `uv` / `npm`）**：
  - 確保 `~/.zshrc` 的 `PATH` 包含 `/opt/homebrew/bin`、`/usr/local/bin` 與 `$HOME/.local/bin`。
  - 基礎：`brew install git python uv node gh`（亦可用 `uv python install 3.12`）。
  - 選配（依勾選）：`brew install chezmoi`、`brew install --cask obsidian`、`npm install -g firebase-tools`、`brew install supabase/tap/supabase`、`uv pip install python-pptx Pillow`、`brew install --cask libreoffice`、`brew install ollama`。
  - **Intel Mac (`x86_64`) 關鍵避坑（勾選 3 時）**：強制執行 `uv tool install --with "cryptography<45" notebooklm-mcp-cli`（Apple Silicon `arm64` 直接 `uv tool install notebooklm-mcp-cli`）。

#### 2. 安裝全域規則與 25 顆跨 Agent Skills（依模式分流）
- **模式 A（本人跨機還原）**：
  - 依使用者指定的 dotfiles 倉庫網址執行 `chezmoi init <DOTFILES_REPO_URL>` 與 `chezmoi diff` 檢查後套用（若為私有庫且 `gh` 尚未登入，排入階段 3 登入 `gh` 後再執行 `chezmoi init --apply <DOTFILES_REPO_URL>`）。
- **模式 B（新使用者從本 Repo 複製整套架構）**：
  1. **複製 25 顆 Skills 至本機四大 Agent 目錄**：先跑 `python3 scripts/sync_skills.py --local-only` 預覽，再執行 `python3 scripts/sync_skills.py --apply --local-only`（同步至 `~/.agents/skills/`、`~/.gemini/config/skills/`、`~/.claude/skills/`、`~/.config/opencode/skills/`，絕不覆蓋既有 `synced/` 與 `.trash/`）。
  2. **生成使用者專屬全域規則檔**：讀取本 repo 的 `templates/global-rules-template.md`，將 `<GITHUB_USERNAME>`、`<GIT_EMAIL>`、`<OBSIDIAN_VAULT_*>`、`<DOTFILES_REPO_URL>` 替換成階段 1 收集的個人資訊（**嚴禁殘留任何佔位符或他人個資**），寫入本機 5 處全域規則位置（`~/.gemini/GEMINI.md`、`~/.claude/CLAUDE.md`、`~/.agents/AGENTS.md`、`~/.codex/AGENTS.md`、`~/.config/opencode/AGENTS.md`；既有檔案先備份不盲蓋）。
  3. 設定本機 `git config --global user.name` 與 `user.email`。

#### 3. 動態寫入本機真實路徑之 MCP 設定檔（僅針對有勾選之服務）
- 動態偵測本機真實執行檔絕對路徑，安全合併 JSON（保留既有 `mcpServers`），寫入已安裝之 Agent 設定檔（AntiGravity `~/.gemini/antigravity/mcp_config.json` 與 `~/.gemini/config/mcp_config.json`、Claude Code `~/.claude.json`、Claude Desktop `claude_desktop_config.json`）。
- 若勾選 2（Obsidian），自動偵測本機或雲端硬碟 Vault 路徑（如 `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/Obsidian Vault` 或使用者指定路徑），引導或綁定 `obsidian.json`。

---

### 階段 3：集中交接真人瀏覽器授權登入（只列有勾選且尚未登入的服務）
一次列出需要真人操作的登入指令（絕不背景 headless 重試，絕不索取帳密或 Cookie）：
1. **GitHub CLI（必備）**：`gh auth login` 接 `gh auth setup-git`（模式 A 若私有 dotfiles 尚未拉取，登入後補跑 `chezmoi init --apply <DOTFILES_REPO_URL>`）。
2. **Firebase CLI（有勾選 4 且未登入）**：`firebase login`
3. **NotebookLM CLI（有勾選 3 且未通過 `nlm login --check`）**：`nlm login --profile default`（Windows 先 `$env:PYTHONUTF8 = '1'`）

請使用者完成登入後回覆 **「登入完成」**。

---

### 階段 4：一次唯讀總驗收 ➔ 無縫銜接 `rdq` 與 `init-project`（必做）
1. 驗證所有已勾選工具版本號、`gh auth status`（及已勾選服務的登入狀態），並在本 repo 跑 `python3 scripts/check_skills.py --check-global-rules` 確認規則與技能到位。
2. 輸出完工驗收表，並明確提醒兩件事：
   - **完全關閉並重啟一次 AntiGravity / Claude**，讓剛寫入的 MCP 與 25 顆 `/skills` 正式生效。
   - **立即可開始第一個專案閉環**：
     1. 說「**用 RDQ 幫我規劃 `<你的想法>`**」→ 產出規格卡（含輕量／完整規模分級）與凍結版 `rubric.md`。
     2. 確認定案後說「**初始化專案**」→ `init-project` 自動建好本機 `~/Projects/` 倉庫、私有 GitHub `main` 與專案駕駛艙！
