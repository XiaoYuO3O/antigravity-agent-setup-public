---
name: 15-slides
description: >-
  All-in-one presentation automation skill supporting editable text .pptx, plain-language
  progress report .pptx (exec-report), full-image visual .pptx, interactive HTML teaching
  decks, and Google Slides cloud decks. Integrates cognitive-science dual-color highlight
  formatting, 12-draw text-free backgrounds plus sprite-sheet icon slicing, python-pptx
  deck building, and deterministic QA verification via scripts/check_deck.py and
  references/slides-rubric.md. Progress reports default to talk mode (sparse slides +
  full speaker notes + generated 講稿 markdown, rendered and eyeballed page by page).
  Use when the user asks to make slides, 「做簡報」, 「簡報製作」, 「生成簡報」, 「匯報」,
  「進度報告」, 「講稿」, 「演講稿」, 「PPT」, 「PPTX」, 「投影片」, 「HTML 簡報」, or
  「Google Slides」. Don't use for pure academic literature surveys (use paper-research) or
  full software architecture discovery without slides (use rdq).
---

# 全能簡報自動化技能（`15-slides`）

結合三師爸（`@sensebar`）AI Agent 簡報方法論、實務白話進度匯報需求與五層工程程式化品管，支援**教學視覺簡報**與**白話口語進度匯報**兩大路線，皆透過 `scripts/build_pptx.py` 產出原生可編輯 16:9 簡報，並於交付前強制通過 `scripts/check_deck.py` 檢核。

## 觸發詞與邊界
- **適用觸發**：`做簡報`、`簡報製作`、`生成簡報`、`匯報`、`進度報告`、`講稿`、`演講稿`、`PPT`、`PPTX`、`投影片`、`HTML 簡報`、`Google Slides`
- **不適用情境（負向邊界）**：
  - 純學術文獻脈絡整理、論文檢索與 NotebookLM 歸檔 → 使用 `paper-research`。
  - 不做簡報、僅規劃軟體系統架構與驗收規格 → 使用 `rdq`。

---

## 1. 簡報型態決策樹（動工前先選型）

| 模式 | 輸出格式 | 適用情境 | 核心工具鏈 |
| :--- | :--- | :--- | :--- |
| **A1. 教學／主題可編輯簡報** | `.pptx` | 課程教材、工作坊、視覺主題分享（需無字底圖＋裁切圖標） | `12-draw`（底圖＋圖標總表）＋ `build_pptx.py` ＋ `check_deck.py` |
| **A2. 進度／實驗匯報型簡報（預設：精簡投影片＋講稿）** | `.pptx` ＋ 講稿 `.md` | 實驗結果分享、研究進度、回應老師／審查回饋、專案週報（投影片字少，細節靠講） | `exec-report` ＋ `references/talk-deck.md` ＋ `references/report-patterns.md` ＋ `build_pptx.py` ＋ `check_deck.py --talk-mode` ＋ `render_preview.py` ＋ `build_talk_script.py` |
| **B. 純圖片高視覺簡報** | `.pptx` | 定案不再改字、演講視覺衝擊、低年級繪本式教材 | `12-draw`（16:9 整頁生圖）＋ `build_pptx.py`（`full_image` 版型） |
| **C. HTML 互動教學簡報** | `index.html` | 課堂教學完全體：需內嵌滑桿圖解、計時器、即時文字雲／投票 | HTML/CSS/JS ＋ `12-draw` ＋（選配）`08-firebase` ＋ `03-github` |
| **D. Google Slides 雲端簡報** | Google 簡報 | 需線上多人協作、直接存在 Google Drive 或匯出縮圖 | `gslides` 外掛 CLI ＋ `12-draw` |

---

## 2. 標準五階段作業流程（SOP）

### 階段零：動工前條件分流與快速對齊（Fast Align）
收到使用者要求做簡報後，**先快速讀完專案資料／教材，再依指令明確程度分流**（嚴禁自己亂猜格式就先動工或生圖）：
1. **條件已齊全（Smart Skip）**：若使用者已明確說出受眾、格式與風格（例如「做一份 8 頁的 `exec-report` 白話匯報 `.pptx`」或「做成 HTML 互動簡報」），**直接跳過提問**，進入階段一產出分頁大綱。
2. **指令較簡短模糊（如「生成簡報」、「把這份資料做成簡報」）**：先用 2～3 句精簡確認資料背景，並用 **3 題極簡選擇題**（把最符合該份資料的選項放第一順位推薦）對齊一次，**不需啟動完整 `rdq`**：
   - ① **報告對象與語氣**：白話口語匯報（團隊／老師）／課堂教學（學生）／正式演講
   - ② **輸出格式與風格**：`exec-report` 白底匯報 `.pptx`／教學底圖 `.pptx`／HTML 互動簡報／Google Slides
   - ③ **篇幅取向**：精簡重點版（6～8 頁）／完整細節版（10～15 頁）
3. **何時才呼叫 `rdq`？**：僅當使用者明確說「用 `RDQ` 規劃簡報」，或要製作**含資料庫／即時互動／跨權限系統的大型教學簡報網頁**時，才先跑完整四象限訪談。

### 階段一：內容拆解與大綱確認（人類把關 10%）
1. 讀取使用者提供的教材、實驗紀錄、筆記或主題需求。
2. 判斷屬於「教學視覺型（A1）」或「匯報進度型（A2）」：
   - **教學型**：重「單頁一核心、≤18 字短句、雙色高亮（`**關鍵詞**`、`==重點==`）」，搭配 `sensebar-dark` / `clean-light` / `ocean-tech`（配色詳見 `references/styles.md`）。
   - **匯報型**：先讀取 `references/talk-deck.md`（精簡投影片＋講稿流程、字數預算、事實查核、AI 腔禁用詞），再讀 `references/report-patterns.md`（版型範例）。回應回饋時先列 `feedback_map`，頁序照回饋順序；投影片 `tag` 只寫主題，不標「老師第 N 點」（對應關係只放講稿）。**先寫每頁 `notes` 講稿，再從中挑上投影片的字**。使用者只說要「完整細節版」時才關閉精簡模式。
   - 匯報型寫作要點：重點是**講人話（白話口語）＋ 結論先行標題**，用「想解什麼問題 → 試了什麼 → 結果行不行 → 下一步怎麼辦」說故事，避免滿頁冰冷術語；主題選 `exec-report` 並開啟 `"page_numbers": true`。
3. 向使用者簡短確認分頁大綱與風格，確認後再動工。

### 階段二：視覺資產準備
- **A1 教學型（串接 `12-draw`）**：
  1. **底圖一律無字留白**：Prompt 明確要求 `no text, no words, no letters, clean negative space for typography`。
  2. **圖標總表裁切去背（省額度去 Emoji）**：只生 1 張 `2x2` 或 `2x3` 純白底扁平圖標總表，用腳本一次裁切並邊界洪泛去背：
     ```bash
     uv run --with python-pptx --with pillow python <skill_dir>/scripts/build_pptx.py slice-grid \
       --input output/icons_sheet.png --rows 2 --cols 3 --out-dir output/icons --prefix icon
     ```
- **A2 匯報型**：**預設不生底圖與裝飾圖標**，保留乾淨白底與寬裕空間給比較表、白話解讀卡與結論橫幅；只有需要概念流程圖時才酌量配圖。

### 階段三：組裝產出簡報

#### 路線 A1 / A2 / B：組裝 `.pptx`
1. 依大綱撰寫 `output/deck.json`（Schema 見第 3 節與 `references/report-patterns.md`）。
2. **先檢核再產出**（詳見階段四），通過後執行腳本建置 `.pptx`：
   ```bash
   uv run --with python-pptx --with pillow python <skill_dir>/scripts/build_pptx.py build \
     --spec output/deck.json --output output/presentation.pptx
   ```

#### 路線 C：HTML 互動簡報（教學完全體）
- 產出單檔或模組化 `index.html`，依需求加入概念滑桿、課堂倒數計時器或 `08-firebase` 即時投票／文字雲（**學生端嚴格去識別化，只收班級＋座號，嚴禁真實姓名**）。

#### 路線 D：Google Slides 雲端簡報
- 使用 `gslides mutate create`、`gslides mutate batch` 與 `gslides mutate insert-image-from-file` 建立與編修，並以 `gslides readonly export-thumbnail` 匯出縮圖驗收。

### 階段四：程式化品管與獨立審查（完成由檢核決定）
產出後**不得直接口頭宣布完成**，必須依序完成以下品管門禁（完整是非檢核條目見 `references/slides-rubric.md`）：
1. **硬檢核（必跑 `scripts/check_deck.py`，取得 Exit Code `0`）**：
   ```bash
   # 一般簡報與進度匯報
   python <skill_dir>/scripts/check_deck.py --spec output/deck.json

   # 教學／課堂互動簡報（必加 --edu-mode 啟用學生去識別化紅線檢查）
   python <skill_dir>/scripts/check_deck.py --spec output/deck.json --edu-mode

   # A2 精簡投影片＋講稿（預設）：再檢查每頁字數預算與 notes（T1–T7）
   python <skill_dir>/scripts/check_deck.py --spec output/deck.json --talk-mode
   ```
   - 自動檢查：頂層 Schema 與主題合法性、所有頁數版型合法性、必要欄位不為空、外部圖片檔（`bg_image` / `image` / `icon`）實際存在、未閉合的 `[PASS]`/`[FAIL]`/`[WARN]` 標記、`exec-report` 須開啟 `page_numbers: true`、單頁要點／列數溢出風險、API Key／私鑰外洩掃描，以及（加 `--edu-mode` 時）教育去識別化紅線掃描。
   - 若回傳非 `0`，依輸出的頁碼與缺陷說明逐項修到 Exit Code `0` 再重新建置 `.pptx`。
2. **渲染目視（必做，最多 3 輪）**：字數估算排版不準，建置後一定要轉成圖片逐頁看（重疊、溢出、「）」「。」單獨折行、空框、標題兩行）：
   ```bash
   uv run --no-project --with "pymupdf<2" --with pillow python <skill_dir>/scripts/render_preview.py \
     --pptx output/presentation.pptx --out-dir output/preview
   ```
   macOS 用 PowerPoint 轉 PDF，其他平台用 LibreOffice。A2 精簡模式再執行 `build_talk_script.py --spec output/deck.json --output output/講稿.md` 產生講稿。
3. **可編輯性檢查**：
   - 確認標題、副標、卡片、表格、註解與講者備忘稿皆為原生可編輯物件；字型為本機可讀繁中字型（預設 `Noto Sans TC` 或 `Microsoft JhengHei`）。
4. **軟檢核（重要報告／公開演講強烈建議交由 `rubric-grader` 獨立唯讀審查）**：
   - 依 `references/slides-rubric.md` 軟檢核項目（如標題是否結論先行、匯報是否口語白話、是否誠實揭露資料限制），由乾淨視窗唯讀子代理逐頁引用證據評分，**不自評放水**。
5. **路徑回報**：產出檔案存於 `output/` 並回報絕對路徑與 `check_deck.py` 實測結果。

---

## 3. `deck.json` 規格速查

- **頂層選項**：
  - `theme`：`sensebar-dark` | `clean-light` | `ocean-tech` | `exec-report`
  - `font_family`：預設 `"Noto Sans TC"`（純 Windows 環境亦可改 `"Microsoft JhengHei"`）
  - `page_numbers`：`true` / `false`（`exec-report` 匯報型**必設 `true`**，自動於右下角顯示 `頁碼 / 總頁數`）
- **行內高亮與狀態標記（通用於所有版型文字與表格，標籤必成對閉合）**：
  - `**橘色關鍵字**`、`==高亮重點==`
  - `[PASS]✓ 通過文字[/PASS]`（綠）、`[FAIL]✗ 沒達標文字[/FAIL]`（紅）、`[WARN]⚠ 提醒或推論[/WARN]`（橘）
- **支援版型（與 `build_pptx.py` `RENDERERS` 100% 對應）**：
  - **通用／教學版型**：`title`、`section`、`bullets`（別名 `content`）、`cards`、`two_column`（別名 `compare`）、`stat`、`table`（支援 `highlight_rows`、`footnote`）、`full_image`、`diagram`（標題＋一張大圖，如系統架構圖，可加 `footnote`）
  - **匯報專用版型**（詳見 `references/report-patterns.md`）：`exec_summary`、`table_analysis`、`process_caveat`、`decision_summary`
- **講稿欄位（精簡模式，`build_pptx.py` 只用 `notes`，其餘給 `build_talk_script.py`）**：每頁 `notes`（講稿）、`talk_moved`（從投影片拿掉的內容）、`terms`、`qa`、`dense_table`（完整對照表豁免 T4）；頂層 `feedback_map`、`talk_cautions`、`wording_changes`、`talk_intro`（詳見 `references/talk-deck.md`）
