# 新專案標準骨架與 Harness 門禁範本（`templates/project-starter`）

> 本目錄整合「三師爸一桌三櫃」與「蔡宗憲副教授五層工程 × 專案八步實戰」，供 `init-project` 初始化新專案時按需複製客製。
> **平台適配層分離原則**：核心流程（`ANTIGRAVITY.md`、`handoff.md`、`rubric.md`、`specs/`、`scripts/`）為全 Agent 通用（AntiGravity / Claude Code / Codex / OpenCode）；`.claude/` 內檔案屬於 **Claude Code 平台適配層**，依需求啟用，不污染共用核心。

## 檔案總覽與啟用時機

| 檔案路徑 | 對應層級 / 步驟 | 建議啟用方式 |
| :--- | :--- | :--- |
| `ANTIGRAVITY.md` + `CLAUDE.md` + `AGENTS.md` | Context（SSOT ≤ 200 行） | **必裝**：主規則寫於 `ANTIGRAVITY.md`，另兩檔單向轉接 |
| `handoff.md` | Context / Loop | **必裝**：區分「已完成 / ❌ 失敗待修 / ⏸️ 受阻等外部條件 / 🧪 未驗證」 |
| `specs/需求.md` | Prompt（八步 Step 1） | **必裝**：承接 `rdq` 需求規格卡 |
| `rubric.md` | Loop（八步 Step 2） | **必裝**：是非可判定驗收條件（禁用模糊詞），定案後凍結 |
| `specs/規格.md` | Context（八步 Step 4） | **建議**：流程圖 Mermaid → 狀態機 Mermaid → 契約 → 紅隊挑錯 |
| `scripts/workspace_doctor.py` | Harness（跨平台健檢） | **必裝**：防雲端硬碟 `.git` 損毀、殘留 `.lock`、機密追蹤 |
| `.claude/settings.json` | Harness（權限門禁） | **建議**：`deny → ask → allow` 鎖 `.env` 與唯讀目錄 |
| `.claude/hooks/stop_check.py` | Harness（Stop Hook） | **按需**：收工前跑檢核（含 `stop_hook_active` 防死鎖） |
| `.claude/agents/rubric-reviewer.md` | Harness（獨立審查） | **建議**：唯讀空白視窗子代理，只挑錯不改檔 |
| `.claude/rules/readonly-assets.md` | Context（條件規則） | **按需**：以 `paths:` 指定路徑觸發，不佔常駐視窗 |
| `scripts/run_loop.py` | Loop（自動修復迴圈） | **按需**：需反覆檢核→修復時啟用（四道停止上限＋三檔稽核） |
| `.mcp.example.json` | Context / Harness（專案級 MCP） | **按需**：複製為 `.mcp.json` 掛載高工具量官方 MCP（Playwright／唯讀 GitHub），不吃全域視窗 |

## 平台注意與限制
- **原生 Windows 無內建沙箱**：執行外部來源或高風險自動化指令時，請改在 **WSL2** 內執行（`.claude/settings.json` 仍可強制 `deny` 與 `ask` 攔截）。
- **Stop Hook 指令差異**：Windows 環境請在 `.claude/settings.json` 的 hook command 使用 `python .claude/hooks/stop_check.py`，macOS 請使用 `python3 .claude/hooks/stop_check.py`。
- **防過度工程**：靠引導就能守住的事寫在 `ANTIGRAVITY.md`；不可逆或高代價紅線才放 `deny` / `Stop Hook`。
