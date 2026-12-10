---
name: weekly-harness-review
description: >-
  Conducts a weekly (or milestone) audit of AI Agent rules, Context Window hygiene,
  Harness permissions/hooks, Obsidian cockpit size, and third-party Skill/MCP security
  (Five-Layer Engineering Ch.2-3 & Eight-Step Workflow Step 8). Flags bloated rule files
  (>200 lines), stale or contradictory rules, oversized Obsidian cockpits (>30 lines),
  skill sync drift across the 5 directories, unreviewed foreign skills/scripts, and
  over-engineered hooks or unused MCPs, then proposes concrete pruning or rule promotions
  for user approval before making any deletions.
  Use when the user says 「每週規則回顧」, 「規則掃除」, 「整理藍圖」, 「Harness 體檢」,
  「檢查外來 Skill 資安」, or 「weekly-harness-review」. Don't use for daily session
  start (use start-work) or daily wrap-up (use end-work).
---

# 每週規則與 Harness 體檢掃除（`weekly-harness-review`）

> **核心理念（專案八步 Step 8 × 五層工程 Ch.2–3）**：維護的對象不只程式碼，還包括 Agent 的規則與工具箱。規則只增不減會撐爆 Context Window（引發 Lost in the Middle）；工具接太多會選錯工具並擴大資安風險。本技能採**先唯讀體檢、提出增刪清單、經使用者確認後才動手修剪**。

## 觸發詞與邊界
- **適用觸發**：`每週規則回顧`、`規則掃除`、`整理藍圖`、`Harness 體檢`、`檢查外來 Skill 資安`、`weekly-harness-review`
- **不適用情境（負向邊界）**：
  - 日常開工看進度 → 使用 `start-work`
  - 日常收工寫交接與推送 → 使用 `end-work`
  - 審查專案功能或文件是否達標 → 使用 `rubric-grader`

---

## 體檢流程（先跑唯讀腳本 ＋ 六大維度語意掃描）

> **自動化硬體檢優先**：動手盤點前，先執行跨平台唯讀腳本 [scripts/harness_audit.py](scripts/harness_audit.py) 取得客觀數據（`Exit 0`=全綠、`1`=有警告、`2`=有紅燈阻擋）：
> ```bash
> python3 <skill_dir>/scripts/harness_audit.py --project-dir . --scan-skills <skill_dir>/..
> ```
> （`<skill_dir>` 為本技能所在目錄，例如 `~/.claude/skills/weekly-harness-review`、`~/.agents/skills/weekly-harness-review`；在本 repo 內為 `.agents/skills/weekly-harness-review`）；`--scan-skills <skill_dir>/..` 即掃描整個已安裝技能目錄。
> （若要同時檢查 Obsidian 駕駛艙行數，加上 `--cockpit "<駕駛艙路徑>"`；需要結構化輸出可加 `--json`。）

### 維度 1：Context 瘦身與單一事實源（SSOT）檢查
1. 掃描全域規則檔（`~/.gemini/GEMINI.md`、`~/.claude/CLAUDE.md`、`~/.agents/AGENTS.md`、`~/.codex/AGENTS.md`、`~/.config/opencode/AGENTS.md`）與當前專案主規則檔（`ANTIGRAVITY.md` / `CLAUDE.md` / `AGENTS.md`）：
   - **行數上限紅線**：逐檔計算行數，凡超過 **200 行**即標記 `[WARN] 需瘦身`（建議將特定路徑規則移入 `.claude/rules/*.md` 搭配 `paths:`，特定流程移入 `SKILL.md`）。
   - **單一事實源檢查**：確認五份全域規則檔內容完全一致；專案內 `CLAUDE.md` / `AGENTS.md` 是否乾淨轉接主規則檔而無雙寫飄移。
   - **逐行淘汰測驗**：對舊條目套用「**拿掉這一行，Agent 還會做錯事嗎？**」，列出已過時、重複或專案早已改架構的廢棄規則作為候選刪除項。

### 維度 2：交接單與 Obsidian 駕駛艙健康度檢查
1. 檢查專案 `handoff.md`：
   - 是否清楚區分 **❌ 失敗／待修**、**⏸️ 受阻／等外部條件**、**🧪 未驗證**？
   - 是否有長期卡住超過 7 天未處理的受阻項或已解決卻忘記清除的舊紀錄？
2. 檢查對應的 Google Drive Obsidian 專案駕駛艙（`<Obsidian Vault>/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md`）：
   - 進度紀錄區是否超過 **30 行**？超過則建議歸檔舊條目至 `<專案名稱>-歷史日誌.md`。
   - 索引連結是否皆指向實際存在的檔案（防「半套索引比沒索引更誤導」）。

### 維度 3：規則升級階梯盤點（避免過度工程或門禁不足）
檢視近期 `handoff.md` 與駕駛艙中的「踩坑紀錄」，依**違反代價**提出精準升級／降級建議：
- **口頭叮嚀 → 規則檔**：同一個錯出現 **2 次** → 提議寫入專案藍圖或 `.claude/rules/`。
- **規則檔 → Skill**：同一個多步流程做到 **3 次** → 提議固化成 `SKILL.md`。
- **規則檔 → Hook / 權限**：違反代價極高或不可逆（如誤改 `Clipping/`、洩漏 `.env`、未跑檢核就收工）→ 提議升級為 `.claude/settings.json`（`deny` / `ask`）或 `Stop Hook`。
- **過度工程降級**：若有「靠引導就夠卻寫成繁瑣 Hook」或「常誤擋正常開發」的規則，提議降回引導或拆除。

### 維度 4：Harness 門禁與檢核程式健全度
1. 檢查 `.claude/settings.json`（若有）：
   - 驗證 JSON 語法合法，確認 `deny → ask → allow` 優先邏輯清晰、金鑰與唯讀目錄受 `deny` 保護、高風險 Git 操作設為 `ask`。
2. 檢查 `.claude/hooks/stop_check.py`（若有）：
   - 驗證是否具備 **`stop_hook_active` 防死鎖檢查**，以及失敗時正確輸出理由至 `stderr` 並以 `sys.exit(2)` 擋下。
3. 執行專案現有程式化檢核（有就必跑）：
   - `python scripts/workspace_doctor.py`
   - 若在 `antigravity-agent-setup` 內：`python scripts/check_skills.py --check-sync --check-global-rules --check-readme --check-templates --check-security`

### 維度 5：外來 Skill 與 MCP 資安＆斷捨離審查
> 實證警示（五層工程 p. 45）：大規模掃描 31,132 個外來 Skill 中有 **26.1%** 含安全漏洞，附腳本者漏洞勝算為純文字的 **2.12 倍**。

1. 盤點本機已啟用的 MCP Server（唯讀檢查設定檔）與非自寫之外來 Skills：
   - **來源可信度**：是否來自官方或明確可查證的作者 repo？
   - **腳本與提示詞注入掃描**：外來 `SKILL.md`、`AGENTS.md` 或附帶腳本是否包含異常對外連線（`curl` / `Invoke-WebRequest` / `requests` 傳送本機檔案）、讀取 `~/.ssh` / `.env` / 憑證、或關閉權限確認之指令？
   - **最小權限原則**：是否遵守「先唯讀 → 再寫入 → 刪除不給」？
   - **14 天試跑淘汰與分層檢查**：新裝或既有之 MCP 與外來 Skill 凡 **14 天（兩週）**完全未呼叫，即列為建議停用／拆除清單；同時核對高工具量 MCP（如 Playwright／GitHub／Supabase）是否留在專案級 `.mcp.json` 而未塞進全域設定檔，以節省 Context Window。

### 維度 6：輸出體檢報告並等待使用者確認再修改
將上述六維度彙整為精簡表格：
- **🟢 正常項目**（附實測指令與結果）
- **🟡 建議精簡／歸檔項目**（過時規則、>200 行藍圖、>30 行駕駛艙、閒置 MCP）
- **🔴 安全／阻擋警告**（缺少防死鎖、同步飄移、敏感檔風險、外來腳本疑慮）
- **⬆️ 建議升級項目**（踩坑升規則／升 Skill／升 Hook）

---

## 收尾檢核與禁令（必做）
- **嚴格唯讀先審**：未取得使用者明確同意前，**絕不擅自刪除任何規則行、Skill、MCP 或 Hook**。
- 若使用者核准執行修剪／升級，改完後必須重跑對應檢核腳本（`check_skills.py` / `workspace_doctor.py`）確認全部 `[PASS]`，並提醒是否同步 `chezmoi`。
