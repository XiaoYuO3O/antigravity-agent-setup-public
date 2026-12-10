---
name: paper-research
description: >-
  Conducts structured technology evolution, method comparison, and academic paper research
  (Eight-Step Project Workflow Step 3) with Lite (3-5 papers quick baseline) and Full
  (8-15 papers + NotebookLM cross-paper synthesis) modes, explicit time-window filtering,
  survey/counter-example checks, Obsidian single-source note sinking, and deterministic
  citation verification via scripts/verify_citations.py plus read-only literature verification.
  Also enforces full source recording (papers, patents and research reports, including ones
  checked but not adopted) and a paper-ready research log, so every project's results and
  progress can later be written up as a paper.
  Use when the user says 「找論文」, 「幫我找論文」, 「論文調研」, 「文獻探討」, 「歷年技術調研」,
  「查相關論文與方法」, 「選 Baseline 找論文」, 「RDQ 找論文」, 「查專利」, 「找研究報告」, or 「整理論文素材」. Don't use for requirement
  discovery interviews (run rdq first), pure library API syntax lookups (use Context7 MCP),
  or building slide decks (use 15-slides).
---

# 歷年技術與論文調研（`paper-research`：八步 Step 3 × 五層工程）

> **核心鐵律**：**沒有來源的資料，下一步不能用；假引用比沒引用更糟；未跑過 `scripts/verify_citations.py` 取得 `Exit Code 0` 前，嚴禁宣告完成。**
> **全收錄制**：查到的論文、專利、研究報告，不論採用與否一律記錄；每個專案的研究成果與進展一律寫成可直接改寫成論文的紀錄（階段 6）。

## 觸發詞與負向邊界
- **適用觸發**：`找論文`、`幫我找論文`、`RDQ 找論文`、`論文調研`、`文獻探討`、`歷年技術調研`、`查相關論文與方法`、`找幾個方法選 Baseline`、`查專利`、`專利調研`、`找研究報告`、`研究成果寫成論文`、`整理論文素材`
- **不適用情境（負向邊界）**：
  - 專案目標與驗收條件尚未釐清 → 先跑 **`rdq`**，避免邊找論文邊發散。
  - 只查單一開源套件最新版 API 語法（如 PyTorch、Firebase、LangGraph 寫法）→ 優先用唯讀 **Context7 MCP** 查官方文件，不需啟動整套論文調研。
  - 製作簡報或投影片 → 使用 **`15-slides`**。

---

## 六階段標準 SOP（三層漸進載入）

> 筆記模板／Few-shot 範例／單篇 JSON Schema 見 `references/note-template.md`；獨立審查凍結標準見 `references/paper-rubric.md`；硬檢核腳本見 `scripts/verify_citations.py`（直接執行，不佔視窗）。

### 階段 1：承接規格、判定規模（Lite / Full）與鎖定時間窗
1. **讀取專案脈絡**：檢查 `specs/需求.md`、`rubric.md`、`ANTIGRAVITY.md`／`CLAUDE.md`、`handoff.md` 或當前定案的《需求規格卡》。
2. **規模分流**：
   - **`Lite` 模式（快速選型，3–5 篇）**：目標為快速比較方案、定出 Baseline 與開源 Repo；**免建 NotebookLM**，直接跑階段 1 → 2 → 4 → 5。
   - **`Full` 模式（完整調研，8–15 篇）**：目標為系統性技術演進、文獻探討或大型專案架構決策；走完整流程（階段 1–6，含 NotebookLM、獨立抽查與論文素材紀錄）。
3. **擬定檢索計畫並先確認（寫入外部服務前必問）**：
   - 列出 **3–5 組中英文關鍵字**、**明確時間窗**（預設：`經典奠基不限年 ＋ 近 2–3 年 SOTA`）、**規模模式（Lite / Full）**，若為 Full 再確認 NotebookLM 筆記本名稱（預設：`<專案名稱> - 技術與論文調研`）。

---

### 階段 2：多源核實檢索（防幻覺 ＋ 時間窗 ＋ 反例檢視）
1. **權威來源與結構化核對**：優先鎖定 `arxiv.org`、`semanticscholar.org`、`aclanthology.org`、`openreview.net`、`openalex.org`、`crossref.org`、`ieee.org`、`huggingface.co/papers` 與官方 GitHub Repo，核對精確標題、作者、年份、DOI／URL，不靠斷章摘要拼湊。
   - **專利**：Google Patents（`patents.google.com`）、Espacenet、USPTO、TIPO（臺灣）；核對專利號（含種類碼）、標題、申請人／專利權人、發明人、申請日、公開／公告日與法律狀態，查不到寫「原文未載」。
   - **研究報告**：機構技術報告、白皮書、政府或產業報告；核對發行單位、年份、報告編號與官方連結，只有二手轉載的不算來源。
2. **反例與綜述必納（防盲目追新 SOTA）**：至少收錄 **1–2 篇 Survey 綜述、限制分析或失敗／消融案例**，點出算力門檻、資料假設或落地風險。
3. **本機長論文 PDF 與多篇防中段遺忘（Lost in the Middle）**：
   - 單篇長 PDF（> 2 萬 token）依 `references/note-template.md` 第 3–5 節以 `pypdf` 逐頁擷取留頁碼（外來 PDF 先放獨立空資料夾、以 `python -I` 讀取；掃描檔沒有文字層就標「原文未載（掃描檔）」），採「**長資料放上（XML 包住）→ 先引原文段落與頁碼 → 再寫結論**」（高精度精讀可先輸出 JSON Schema 再轉筆記）。
   - `Full` 模式 8–15 篇若未經 NotebookLM 統整，先逐篇產出精要卡片再彙整橫向對照表，避免十多篇原文硬塞單一視窗導致中段遺漏。
4. **無來源剔除**：每篇必含可點擊真實 URL／DOI／arXiv；原文未提的數據一律標註「**原文未載**」，無法核實者寧缺勿濫。

---

### 階段 3：NotebookLM 跨文獻統整（僅 `Full` 模式；含未登入優雅降級）
> Windows／macOS 執行 `nlm` 前建議設定 `PYTHONUTF8=1`（macOS 確保 `PATH` 含 `~/.local/bin`）。

1. **唯讀驗證登入與優雅降級**：
   - 執行 `nlm login --check`（僅回報連線狀態，不輸出敏感資訊）。
   - 若認證失效：提示使用者於可見終端機跑 `nlm login --profile default`；若使用者當下不想中斷，**允許降級跳過階段 3**（先完成階段 4 落地 Obsidian 與階段 5 檢核，並在專案 `handoff.md` 的 `⏸️ 受阻` 記錄待補匯入 NotebookLM）。
2. **建立或複用筆記本並批次匯入**：
   ```bash
   nlm notebook list --json
   nlm notebook create "<專案名稱> - 技術與論文調研" --json
   nlm source add <notebook_id> --url "<url_1>" --url "<url_2>" --wait
   ```
   - **防爬蟲備援**：若個別網站擋抓取導致 `--url` 失敗，改以 `--text "<已核實摘要>" --title "<標題>" --wait` 匯入。
   - **選配 Deep Research（強制帶入年份時間窗，防抓舊資料）**：一般補漏用 `--mode fast`，缺綜述或跨領域用 `--mode deep`：
     ```bash
     nlm research start "<英文核心查詢句> (2024-2026)" --source web --mode fast --notebook-id <notebook_id> --auto-import
     ```
3. **三題精準連發（取代單一籠統長問句，強制要求附出處）**：
   - **題 1（演進與機制）**：依時間軸整理從早期基線到最新 SOTA 的技術演進與核心機制對照，每項標明來源編號。
   - **題 2（資料集與數據）**：彙整各論文的資料集、評估指標、具體實驗數據與算力門檻；原文未提者明寫「原文未載」，逐項附來源。
   - **題 3（痛點與落地）**：對照本專案需求，指出現有方法未解的痛點、推薦 Baseline、升級路線與踩坑預警。

---

### 階段 4：單一事實源沉澱（Obsidian Vault ＋ 輕量專案索引）
1. **定位 Google Drive Obsidian Vault（優先跨機同步版）**：
   - macOS：依全域規則或偵測 `~/Library/CloudStorage/GoogleDrive-*/My Drive/Ai agent/Obsidian Vault`
   - Windows：`g:\我的雲端硬碟\Ai agent\Obsidian Vault`（無雲端時回退本機 `Documents/Obsidian Vault`）
2. **讀取 `references/note-template.md` 並依固定 Schema 寫入**：
   - **`Clipping/` 原始快照**：`<Obsidian Vault>/00-收件匣 (Inbox)/Clipping/<專案名稱>-論文原始清單_<YYYY-MM-DD>.md`
   - **`知識庫/` 結構化筆記**：`<Obsidian Vault>/02-可重用創作庫 (Assets)/知識庫/<專案名稱>-歷年技術與論文調研.md`
3. **研究來源全收錄制（不論採用與否）**：
   - 採用或參考的論文、專利、研究報告共用同一套 `[k]` 編號，寫進 `Clipping/` 與 `知識庫/`（分類加 `專利`／`研究報告`）；必填欄位見 `references/note-template.md` 第 1、6 節。
   - 查過但沒採用的寫進 `Clipping/` 的「已查未採用」表（標題、類型、連結、查閱日、排除理由）：日後重查不必從零開始，寫論文時 Related Work 也有完整脈絡。
   - PDF 本身不進 Git、不放專案資料夾，只記網址與頁碼；連結失效就改記 DOI 或專利號並註明查閱日，不留失效網址。
4. **輕量索引掛載（拉勝於推，防撐爆藍圖）**：
   - 於 `<Obsidian Vault>/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md` 掛上雙向連結與 `notebooklm_id`。
   - 於專案 `handoff.md`（或若專案內有 `research_notes/`）**只放精簡選型結論與連結**，絕不把萬字全文複製進 `ANTIGRAVITY.md`／`CLAUDE.md`。

---

### 階段 5：兩層驗證與交卷（`literature-verification` × Loop 護欄）
1. **第一層：確定性硬檢核（必跑，含 Loop 停止上限）**：
   ```bash
   python3 <skill_dir>/scripts/verify_citations.py "<Clipping檔路徑>" "<知識庫筆記路徑>" --check-urls
   ```
   （Windows 用 `python`；自動化迴圈可加 `--json` 取得結構化缺陷清單；離線環境可先省略 `--check-urls` 並於回報註明「未聯網抽驗 URL」）。
   - **Loop 停止護欄（防無限重試燒錢）**：未達 `Exit Code 0` 時，依錯誤訊息最多修復 **3 輪**；若連續 **2 輪** 缺陷清單完全未減少（`NO_PROGRESS`）或遇外部網站全面封鎖，**立即停止**，將未解缺陷寫入專案 `handoff.md`（區分 `❌ 失敗／待修` 或 `⏸️ 受阻`）交人裁決，絕不空轉。
2. **第二層：獨立唯讀軟檢核（`Full` 模式重大架構調研建議執行）**：
   - 依凍結標準 **`references/paper-rubric.md`**，交由乾淨視窗唯讀子代理（`rubric-grader`）隨機抽查 **3 條核心數據／結論**，先列檔案行號與原文頁碼證據再判 `PASS / FAIL`（不自評）。
3. **輸出精簡交卷摘要**：回報模式（Lite/Full）、時間窗與篇數、`verify_citations.py` 結果、NotebookLM ID、Obsidian 檔案連結與 Top 3 落地建議，並銜接**八步 Step 4**（寫入 `specs/規格.md` 用 Mermaid 流程圖與狀態機；對話呈現依 `visual-explain` 第四節不貼 Mermaid → 紅隊挑錯，寫程式查套件 API 時搭配 Context7 MCP）。

---

### 階段 6：研究成果論文化（Paper-ready，所有專案適用）
> 目的：保證每個專案的研究成果與進展日後都能直接寫成論文，不必回頭重找數據與出處。模板與論文章節對照見 `references/paper-ready-log.md`。
1. **一個專案一份論文素材紀錄**：`<Obsidian Vault>/02-可重用創作庫 (Assets)/知識庫/<專案名稱>-研究成果與論文素材.md`，章節依論文結構排列（研究問題與假設、貢獻、方法、實驗設定、結果、負面結果、限制與倫理、待補實驗）。
2. **何時追加**：跑出可報告的實驗數字、做出架構決策、遇到負面結果，或查到新的論文／專利／研究報告時；`end-work` 收工時檢查是否已追加。
3. **每筆結果必附可重現資訊**：日期、commit、完整指令、資料集名稱與版本、切分方式、亂數種子、指標數字（含對照組）、圖表路徑；對照文獻沿用調研筆記的 `[k]` 編號。負面結果與失敗照記，論文的消融與限制章節靠它。
4. **主張必有證據**：每個「優於／提升」都要對到一筆結果或一篇 `[k]`；資料集授權、去識別化與倫理限制寫進「限制與倫理」。
5. **大檔不進 Git**：圖表、模型與實驗輸出放 Google Drive 專案資料夾（`experiments/`、`outputs/`），紀錄裡只放路徑。
