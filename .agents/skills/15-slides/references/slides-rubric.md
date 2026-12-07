# `15-slides` 是非可判定驗收表（Frozen Slides Rubric）

> **使用方式**：
> 1. 所有 `.pptx`（`deck.json`）簡報交付前，**必須先通過全部硬檢核（`H1`–`H7`）**，由 `scripts/check_deck.py` 程式判定（Exit Code `0`）。
> 2. 公開演講、重要實驗匯報或教材簡報，另將 `deck.json` 與本表交由**乾淨視窗唯讀審查子代理（`rubric-grader`）**逐條查核軟檢核（`S1`–`S4`），先列頁碼與原文證據，最後才判 `PASS / FAIL`。
> 3. 本表在審查期間為凍結狀態，嚴禁為求過關私自放寬條目。

---

## 一、硬檢核（Deterministic — 由 `scripts/check_deck.py` 自動判定）

- [ ] **H1（JSON 與頂層 Schema 合法）**：`deck.json` 可被 UTF-8 JSON 解析，具備非空 `slides` 陣列，`theme` 屬於 `{sensebar-dark, clean-light, ocean-tech, exec-report}`。
- [ ] **H2（版型與必填欄位完整）**：每一頁的 `layout` 皆屬於 `build_pptx.py` 支援清單，且該版型核心內容欄位（如 `title`、`bullets`/`items`、`cards`、`headers`+`rows`、`kpis`、`steps`、`image`）不為空、型別正確。
- [ ] **H3（所有外部圖片資產實際存在）**：凡 `bg_image`（或相容別名 `background_image`）、`image` 或卡片 `icon` 欄位有指定路徑者，解析後檔案於本機磁碟實際存在，零死連結。
- [ ] **H4（行內標記語法成對閉合）**：所有文字欄位中 `[PASS]...[/PASS]`、`[FAIL]...[/FAIL]`、`[WARN]...[/WARN]` 皆成對出現，無半截殘留標籤。
- [ ] **H5（匯報型強制設定）**：當 `theme == "exec-report"` 時，頂層 `"page_numbers"` 必為 `true`，且表格頁若設 `highlight_rows`，其索引未越界。
- [ ] **H6（文字密度防溢框門檻）**：
  - 單頁 `bullets` 條數 ≤ `7` 條；單頁 `cards` ≤ `6` 張；`process_caveat` 步驟 ≤ `5` 步；表格列數 ≤ `8` 列、欄數 ≤ `6` 欄。
  - 除封面與純圖頁外，單頁 `title` 非空且不超過 `45` 個字元（防標題折行破版）。
- [ ] **H7（資安與去識別化紅線）**：簡報文字與講者備忘稿不含硬編碼 API Key／私鑰樣式（如 `AIza...`、`sk-...`、`ghp_...`、`BEGIN PRIVATE KEY`）；教育互動簡報須加上 `--edu-mode` 執行，確認不收集學生真實姓名欄位。

---

## 一之二、精簡投影片＋講稿硬檢核（`check_deck.py --talk-mode`，A2 預設必跑）

- [ ] **T1（講稿完整）**：封面、章節頁以外，每頁 `notes` ≥ 60 字。
- [ ] **T2（副標、註腳、提醒）**：`subtitle` ≤ 30 字、`footnote` ≤ 50 字、`callout_text` ≤ 40 字。
- [ ] **T3（清單）**：`summary_items` ≤ 70 字；`conclusion_items`／`limit_items`／`decision_items` ≤ 32 字。
- [ ] **T4（表格）**：≤ 5 欄、每格 ≤ 36 字（必須完整列出的對照表設 `dense_table: true` 才豁免）。
- [ ] **T5（解讀卡）**：每頁 `insights` ≤ 2 張；標題 ≤ 14 字、內文 ≤ 40 字。
- [ ] **T6（步驟與 KPI）**：步驟標題 ≤ 12 字、內文 ≤ 36 字；KPI `label` ≤ 10 字、`detail` ≤ 14 字。
- [ ] **T7（tag 只寫主題）**：`tag` 不含「第 N 點」「老師細節」「老師說」「回應」等回饋對照標記（對照放講稿 `feedback_map`）。

---

## 二、軟檢核（Rubric — 由 `rubric-grader` 獨立唯讀子代理判定）

- [ ] **S1（結論先行標題｜A2 匯報型必檢）**：至少 80% 的內頁標題為「看完就懂的結論句」（含動詞或明確立場），而非空洞名詞標題（如「實驗結果」、「背景介紹」）。審查須逐頁列出不合格標題頁碼與原文。
- [ ] **S2（口語白話與證據誠實｜A2 匯報型必檢）**：關鍵數據旁皆附白話原因或行動解讀，且至少有一頁明確揭露樣本規模／實驗限制（不可隱瞞限制或把小樣本誇大為全面結論）。審查須引用對應頁碼原文。
- [ ] **S3（單頁單核心與雙色高亮｜A1 教學型必檢）**：每頁僅聚焦 1 個核心概念，重點要點多數控制在短句並善用 `**關鍵詞**` 或 `==重點==` 引導視覺焦點，無連續超過 80 字的無斷行文字牆。審查須引用違規頁碼與字數。
- [ ] **S5（精簡模式：講得出來、查得到）**：投影片上每個術語在講稿 `terms`／`notes` 都有白話解釋；每個數字能對回原始檔；單次實測和統計值、預估和實測都有分開標示；沒有 `talk-deck.md` 第 5 節列的 AI 腔用詞。審查須列出不合格的頁碼與原文。
- [ ] **S4（起承轉合完整性）**：整體簡報具備明確開場（`title` 或 `exec_summary`）與收尾頁（`decision_summary` 或明確下一步／總結頁），無未替換的佔位符文字（如 `TODO`、`TBD`、`範例文字`、`Lorem ipsum`）。審查須列出檢查到的頁碼。
