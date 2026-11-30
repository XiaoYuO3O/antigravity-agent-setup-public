---
name: paper-research
description: >-
  Conducts historical technology evolution, core concept, method, and academic paper
  research (Eight-Step Project Workflow Step 3) based on a project's RDQ Spec Card and
  rubric, verifies every source URL and page/section citation (no source, no claim),
  automatically imports verified paper sources into Google NotebookLM (via nlm CLI /
  notebooklm-mcp) for cross-paper synthesis, and writes structured, agent-readable
  literature & method notes into the Google Drive Obsidian Vault while linking them in
  the project cockpit and handoff files.
  Use this skill when the user says 「找論文」, 「論文調研」, 「文獻探討」, 「歷年技術調研」,
  「查相關論文與方法」, or 「RDQ 找論文」. Don't use for requirement discovery interviews
  before defining acceptance criteria (run rdq first) or building slide decks (use 15-slides).
---

# 歷年技術與論文調研（paper-research：專案八步 Step 3 × NotebookLM × Obsidian）

> **核心目標**：承接 **`rdq`（Step 1 需求＋Step 2 驗收條件）**之後的 **專案八步 Step 3（前例與文獻）**。嚴守「**沒有來源的資料，下一步不能用；假引用比沒引用更糟**」鐵律，透過多源真實檢索、**NotebookLM** 跨文獻統整與 **Obsidian** 分層沉澱，讓所有 AI Agent 後續開發都能帶著可回查的出處做決策。

## 觸發詞與邊界
- **適用觸發**：`找論文`、`幫我找論文`、`RDQ 找論文`、`論文調研`、`文獻探討`、`歷年技術調研`、`查相關論文與方法`、`整理這個架構的相關技術與論文`
- **不適用情境（負向邊界）**：
  - 專案目標與驗收條件尚未釐清 → 先執行 **`rdq`**，避免邊找論文邊發散方向。
  - 只查單一套件最新 API 語法 → 優先以唯讀 **Context7 MCP** 或官方文件查詢，不必大費周章建 NotebookLM 筆記本。

---

## 執行流程（五階段標準 SOP）

### 階段 1：承接專案規格與驗收條件，確認調研範圍
1. **自動讀取專案脈絡**：
   - 優先檢查當前專案目錄之 `specs/需求.md`、`SPEC.md`、`rubric.md`、`ANTIGRAVITY.md`、`CLAUDE.md`、`AGENTS.md`、`handoff.md`，或讀取當前對話剛定案的《專案需求規格卡》。
   - 若涉及特定開源套件最新 API 規範，可一併規劃以 **Context7**（唯讀）核對文件，與論文文獻互補。
2. **擬定四大調研維度與中英文檢索詞**：
   - **核心概念與問題定義**（Core Concepts & Problem Formulation）
   - **歷年技術演進脈絡**（Historical Evolution：早期規則／傳統統計 ➔ 深度學習 ➔ 預訓練模型／LLM／Agent 最新世代）
   - **主流方法、評估基準與開源實作**（Key Architectures, Datasets, Metrics & Open-Source Repos）
   - **代表性必讀論文**（奠基經典 Seminal Papers ＋ 近 2～3 年最新 SOTA Papers）
3. **寫入外部服務前先確認**：
   - 簡短列出「擬檢索的 3～5 組關鍵字」與「預計建立／使用的 NotebookLM 筆記本名稱（預設：`<專案名稱> - 技術與論文調研`）」，取得使用者確認後才建立或寫入外部筆記本。

---

### 階段 2：多源真實論文與歷年方法檢索（防幻覺＋無來源不可用鐵律）
1. 使用網路搜尋工具針對英文與中文學術關鍵字進行多輪檢索，優先鎖定權威來源：
   - `arxiv.org`、`semanticscholar.org`、`aclanthology.org`、`openreview.net`、`ieee.org`、`huggingface.co/papers` 及對應官方 GitHub Repo。
2. 篩選出 **8～15 篇**具代表性的論文與技術方案（涵蓋早期基線方法至最新突破方法）。
3. **防幻覺與引用核實鐵律**：
   - **無來源不可進下一步**：每篇收錄論文必須具備經即時搜尋核實的**真實論文標題、年份、作者／團隊與可點擊的真實 URL**（如 `https://arxiv.org/abs/xxxx.xxxxx` 或 `https://doi.org/...`）。
   - **結論必附出處**：後續撰寫筆記時，凡引用具體實驗數據、基準分數、資料集規模或核心宣稱，**必須附上來源編號、對應論文標題／URL 與章節或頁碼**；原文未載者明確標註「**原文未載**」，絕不憑記憶補齊或腦補數字。
   - 無法核實連結者一律剔除，寧缺勿濫。

---

### 階段 3：自動串接 NotebookLM 匯入文獻與深度交叉統整
> Windows 環境執行任何 `nlm` 指令前，務必先設定環境變數 `PYTHONUTF8=1`（macOS 亦建議加上 `export PYTHONUTF8=1` 與包含 `~/.local/bin` 的 `PATH`）。

1. **唯讀驗證 NotebookLM 登入狀態**：
   - 執行 `nlm login --check` 確認認證有效（只摘要連線狀態，不輸出帳號敏感資訊）。
   - 若認證失效，依 `01-notebooklm` 規範請使用者在一般可見終端機執行一次 `nlm login --profile default`，完成後再繼續，不在背景反覆重試登入。
2. **建立或複用專屬研究筆記本**：
   - 先執行 `nlm notebook list --json` 檢查是否已有同名筆記本 `<專案名稱> - 技術與論文調研`。
   - 若無則建立新筆記本並記錄回傳的 `<notebook_id>`：
     ```bash
     nlm notebook create "<專案名稱> - 技術與論文調研" --json
     ```
3. **批次匯入論文與技術來源**：
   - 將階段 2 核實過的論文網頁／PDF URL（或本機 PDF）批次加入筆記本：
     ```bash
     nlm source add <notebook_id> --url "<url_1>" --url "<url_2>" --wait
     ```
   - （選用加強）啟動 NotebookLM Web Research 補充來源：
     ```bash
     nlm research start "<英文核心技術查詢句>" --source web --mode fast --notebook-id <notebook_id> --auto-import
     ```
   - **防爬蟲備援**：若個別學術網站阻擋抓取導致 `--url` 失敗，將已檢索核實的元資料與摘要整理為 Markdown 文字，透過 `--text "<內容>" --title "<標題>" --wait` 補入筆記本。
4. **向 NotebookLM 發起帶引用要求的跨文獻提問**：
   - 透過 `notebooklm-mcp` 或 CLI 執行（**強制要求回答附上來源文獻依據**）：
     ```bash
     nlm notebook query <notebook_id> "請根據所有來源文獻，依時間軸梳理本領域從早期基線到最新 SOTA 的技術演進脈絡，比較各主流方法的核心機制、常用資料集與評估指標、算力成本與優缺點，並指出目前尚未完全解決的研究痛點與落地建議。每個關鍵結論與數據請標明出自哪一篇來源文獻，原文未提及者請明寫原文未載。" --timeout 180
     ```

---

### 階段 4：結構化統整並寫入 Obsidian Vault（保護 Context Window）
1. **定位跨平台 Obsidian Vault（優先 Google Drive 同步版）**：
   - **macOS**：依全域規則檔所載路徑，或自動偵測 `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/Obsidian Vault`
   - **Windows**：`g:\我的雲端硬碟\Ai agent\Obsidian Vault`
   - （僅當上述路徑不存在時回退至本機 `~/Documents/Obsidian Vault` 或 `C:\Users\USER\Documents\Obsidian Vault`）
2. **依「三層第二大腦 ＋ 一桌三櫃」分層寫入**：
   - **① 原始文獻快照（`Clipping/` 唯讀層）**：
     寫入 `<Obsidian Vault>/00-收件匣 (Inbox)/Clipping/<專案名稱>-論文原始清單_<YYYY-MM-DD>.md`，保留每篇標題、年份、真實 URL、作者／會議、原始摘要快照與 NotebookLM `<notebook_id>`。
   - **② Agent 專用結構化技術與論文調研筆記（`知識庫/` 核心層）**：
     寫入 `<Obsidian Vault>/02-可重用創作庫 (Assets)/知識庫/<專案名稱>-歷年技術與論文調研.md`，包含：
     - **YAML Frontmatter**：`project`、`updated`、`notebooklm_id`、`source_count`、`tags: [paper-research, literature-review, architecture]`
     - **1. 核心概念與問題形式化定義**
     - **2. 歷年技術演進時間軸**（早期 ➔ 中期 ➔ SOTA，逐項附文獻編號）
     - **3. 主流方法與模型架構橫向對照表**（方法類別｜代表論文與年份｜核心機制｜資料集 & 指標｜優勢｜限制與算力門檻｜來源編號）
     - **4. 必讀代表性論文精要卡片**（標題、年份、真實 URL、解決痛點、方法亮點、頁碼／章節線索、對本專案啟發）
     - **5. 對接本專案 `specs/需求.md` 與 `rubric.md` 的落地實作建議**（推薦 Baseline、升級路線、開源 Repo、潛在踩坑預警）
     - **6. 關聯雙向連結**：連回 `[[<專案名稱>-駕駛艙]]` 與 `[[<專案名稱>-論文原始清單_<YYYY-MM-DD>]]`
   - **③ 輕量索引掛載（讓 Agent 用「拉」取代「推」）**：
     - 於 `<Obsidian Vault>/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md` 補上 `[[<專案名稱>-歷年技術與論文調研]]` 與 NotebookLM ID。
     - 於專案 `handoff.md`（及 `ANTIGRAVITY.md` 參考資源區）只加一行路徑指路，**絕不把整篇萬字文獻塞進常駐規則檔**。

---

### 階段 5：收尾檢核與回報（銜接八步 Step 4）
1. **交卷前自檢（不可跳過）**：
   - [ ] 核實清單中每篇論文皆含真實 `http(s)://` 連結且無任何編造標題或待補幽靈引用。
   - [ ] 知識庫核心結論與數據皆附來源編號；原文未提之處已標註「原文未載」。
   - [ ] 專案藍圖未被萬字文獻撐爆，僅掛輕量索引連結。
2. **向使用者輸出精簡摘要**：
   - 收錄論文篇數與涵蓋年份區間、NotebookLM 筆記本名稱與 ID
   - Obsidian `知識庫/` 與 `Clipping/` 檔案連結
   - 針對本專案的 Top 3 落地建議，並引導進入**專案八步 Step 4**（先畫 Mermaid 流程圖與狀態機 → 撰寫 `specs/規格.md` → 找獨立子代理紅隊挑錯，之後再進最小 Demo）。
