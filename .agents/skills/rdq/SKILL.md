---
name: rdq
description: >-
  Runs the Requirement Discovery Quadrant (RDQ 需求探索四象限法) structured interview
  with domain-specific question banks (workshop, slides, lesson, video, dev, general),
  strict quadrant verb-locking, Lite/Full interaction budgets, explicit assumptions,
  and Five-Layer Engineering binary pass/fail acceptance criteria (rubric.md) before
  building a project or major deliverable. Also classifies project_scale (lightweight
  vs full Eight-Step + Five-Layer Engineering) for init-project handoff.
  Use this skill when the user says 「RDQ」, 「用 RDQ 問我」, 「跑 RDQ」, 「需求探索」,
  「需求探索四象限」, 「幫我釐清專案需求」, 「寫驗收條件」, or 「做需求規格」.
  Don't use for explaining RDQ itself, routine small edits/bug fixes, pure Q&A,
  ongoing start-work/end-work/init-project routines, or routine 6-15 slide decks
  (use 15-slides Fast Align instead).
---

# RDQ 需求探索四象限 × 是非可判定驗收規格（`rdq`）

> **核心定位（八步 Step 1＋2 × 前置需求層）**：RDQ 自己不做成品，它用最低打擾次數把真正的問題與踩雷點挖出來，產出帶 `status: draft → confirmed` 閘門的 **`specs/需求.md`** 與凍結版 **`rubric.md`**，經使用者確認後才交棒動工。
> **一句話原則**：訪談的成本，必須低於它省下的返工成本；違反這條就立刻收手。

## 觸發詞與邊界
- **適用觸發**：`RDQ`、`用 RDQ`、`跑 RDQ`、`用 RDQ 問我`、`需求探索`、`需求探索四象限`、`幫我釐清專案需求`、`寫驗收條件`、`做需求規格`（語音同音如「阿滴Q」「R滴Q」依上下文還原後同樣觸發）。
- **主動提議規則**：使用者提出全新中大型任務但只給一兩句、缺對象／時間／產出格式時，只用一句話問「要不要先跑 RDQ 需求訪談？」；被婉拒一次就不再提議。
- **不適用情境（負向邊界）**：
  - 要求介紹、解釋或製作關於 RDQ 方法論本身的教材／簡報 → 直接執行，不跑訪談。
  - 一般 6～15 頁簡報製作 → 改走 `15-slides` 的「3 題快速對齊（Fast Align）」，僅在含資料庫／即時互動之大型教學簡報或使用者明示時才啟動 RDQ。
  - 單純修小 Bug、改文案、單檔小改、純查詢或使用者明說「直接做／不用問」→ 直接處理。
  - `start-work` / `end-work` / `init-project` 等既定流程進行中 → 不重複觸發。

---

## 一、四象限動詞鎖定（不可越界）

每個象限鎖定專屬動詞，防止退化成一直聊天的問答機器人：

| 象限 | 英文 | 動詞鎖定 | 絕不可以 |
| :--- | :--- | :--- | :--- |
| **Ⅰ** | Known Knowns | **只擷取**——回顯使用者已明說的目標與規模初判 | 不可在此提問 |
| **Ⅱ** | Known Unknowns | **只解答**——直接回答使用者疑問與技術取捨 | 不可反問使用者 |
| **Ⅲ** | Unknown Knowns | **只問**使用者當場答得出來的現場事實 | 不可夾帶建議、不可問答不出來的 |
| **Ⅳ** | Unknown Unknowns | **只端菜單**讓使用者勾選（必標代價／影響） | 不可問開放式問句（如「還有沒想到的嗎？」） |

- **Ⅲ／Ⅳ 判別測試**：先自問「**使用者現在當場答得出來嗎？**」答得出來放 Ⅲ 用問的；要我先給風險或替代方案他才能判斷，放 Ⅳ 用端的。

---

## 二、互動預算（硬上限）與四條隨時退出條件

| 模式 | 適用情境（靜默判定，不問使用者選哪種） | Ⅲ 訪談 | Ⅳ 菜單 | 確認 | **打擾總次數** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Lite**（預設） | 單一成品、半天內可完成 | 1 輪 ≤ 3 題 | 併入同輪 1 題 | 1 次 | **2 次** |
| **Full** | 多產出、跨天、對外公開、花錢、不可逆 | ≤ 2 輪，每輪 ≤ 4 題 | 獨立 1 題 | 1 次 | **3 次** |

- **Full 第 2 輪限制**：只在第 1 輪答案打開新分支時才發；沒開新分支就立刻收手。
- **四條隨時退出條件（任一成立即收斂出規格卡）**：
  1. **逃生口**：每輪最後一題固定附「先這樣，直接開始」選項。
  2. **逃生語**：出現「直接做」「不用問了」「先給初版」→ 立刻停止訪談出卡。
  3. **零題坍縮**：必要欄位（目標／對象／產出格式／硬限制）已齊全 → 象限 Ⅲ 直接 0 題出卡。
  4. **疲勞收斂**：使用者連續簡答或表現不耐 → 立刻收斂，把沒問到的寫進 `❓ 假設`。

---

## 三、六階段執行流程（搭配按需參考檔）

按需讀取附屬檔案（平時不全部灌入 Context）：
- 6 領域題庫與領域判定表：[references/question-bank.md](references/question-bank.md)
- 40 行規格卡逐字模板：[references/spec-template.md](references/spec-template.md)
- 雙文件硬檢核腳本：[scripts/check_rdq.py](scripts/check_rdq.py)（直接執行，不佔視窗）

### Phase 0：靜默前置（0 次打擾）
1. 檢查目錄內是否已有 `specs/需求.md`、`SPEC.md` 或訪談逐字稿（有則先讀）。
2. 依 `references/question-bank.md` 底部「領域判定表」，靜默判定主領域 `domain`（`workshop` / `slides` / `lesson` / `video` / `dev` / `general`），**只讀取對應領域段**（通用段只補缺口，不重複問）。
3. 靜默判定互動預算（`Lite` / `Full`）並**初判專案規模級別（`project_scale`）**：
   - **`lightweight`（輕量專案）**：單人小工具、一次性腳本、純靜態單頁展示、無資料庫／無付費 API 風險／無複雜狀態機。
   - **`full`（完整八步＋五層工程）**：含資料庫／後端（Firebase / Supabase）、串接外部付費 API、教育互動網頁（涉學生去識別化）、多狀態流程、需文獻調研、多 Agent 接力或長期維護。

### Phase 1–2：象限 Ⅰ（只擷取）＋ 象限 Ⅱ（只解答）
- **象限 Ⅰ**：3～5 點回顯已說出的目標、對象、輸入輸出與資料流，抓出易誤解關鍵詞，並列出 **`project_scale` 初判結果**（輕量 vs 完整八步）。
- **象限 Ⅱ**：針對使用者未確定的平台、資料庫或部署方式，直接給具體推薦與取捨理由（並提醒 API Key 絕不可寫死於前端或進 Git）。

### Phase 3：象限 Ⅲ（只問現場事實）
- 從 `references/question-bank.md` 對應領域段，依「**不問會怎樣**」踩雷嚴重度挑題（Lite ≤ 3 題；Full 每輪 ≤ 4 題）。
- 題幹 ≤ 25 字、口語、**不夾帶建議**；選項具體且涵蓋光譜兩端，一律另附「不確定／其他」，最後一題附「先這樣，直接開始」。
- 超過預算的題不追問，直接降級寫入規格卡的 **`❓ 假設`**。

### Phase 4：象限 Ⅳ（只端建議菜單）
- 從對應領域段挑 **3～5 條**防護建議（必檢視費用配額、資安隱私、教育 App **學生端去識別化：只收班級＋座號，嚴禁真實姓名**、資料效能與不可逆操作人工確認）。
- 格式固定為 `- **<建議>** — <代價／影響>`，**預設不勾選**；使用者勾選的進 `➕ 已採納`，**未勾選的自動寫入 `❌ 排除項`**，防止下游技能自作主張加回來。

### Phase 5：產出雙文件（`specs/需求.md` ＋ 凍結版 `rubric.md`）
依 [references/spec-template.md](references/spec-template.md) 產出（專案尚未建立時先完整貼在對話中，待 `init-project` 時落盤）：

1. **`specs/需求.md`（一螢幕約 40 行內讀完）**：
   - YAML frontmatter 含 `domain`、`project_scale: lightweight | full` 與 **`status: draft`**（硬停點：未改為 `confirmed` 前任何 Agent 不得動工）。
   - 內含 `一句話任務`、`📐 專案規模與判定理由`、`✅ 已確認`、`❓ 假設`、`➕ 已採納`、`❌ 排除項`、`📋 一段式需求規格`（關鍵詞粗體，作為語音同音錯字的最後目視安全網）。
2. **凍結版 `rubric.md`（3～7 條二元 `PASS / FAIL`，輕量專案可精簡為 2～4 條）**，嚴守四條鐵律：
   - **嚴禁模糊形容詞**：禁止單獨出現「良好、適當、清楚、美觀、穩定、高效、完善、流暢、合理、友善、專業」，必須寫成具體數值、檔案路徑或程式指令。
   - **硬檢核優先程式化**：能以指令判斷者歸入 **【硬檢核（Deterministic）】** 並列明實際指令（以 Exit Code `0` 判定）。
   - **軟檢核綁定獨立審查**：無法純程式化者歸入 **【軟檢核（Rubric）】**，寫明可觀察證據標準，並標註由乾淨視窗唯讀子代理（`rubric-grader`）評分，**嚴禁實作 Agent 自評放水**。
   - **安全與去識別化必查條目**：凡涉及外部 API 或教學互動網頁，自動納入硬檢核：① `.env` 與金鑰／Token 未被 Git 追蹤且未硬編碼；② 教學專案學生端零真實姓名欄位（僅班級＋座號）。

---

## 四、收尾檢核與 Phase 6 精準交棒（必做）

1. **確定性硬檢核（雙文件落盤後必跑，Exit Code `0` 才准送交確認）**：
   ```bash
   python3 scripts/check_rdq.py --spec specs/需求.md --rubric rubric.md
   ```
   （Windows 用 `python`；交棒下游動工前可加 `--require-confirmed` 驗證 `status: confirmed` 硬閘門；若尚未建專案僅貼於對話，須人工逐項確認：規格卡 ≤ 60 行、含 `project_scale` 與 `status: draft`、關鍵詞粗體、`rubric.md` 零模糊形容詞且含可執行硬檢核指令與凍結聲明）。
2. **硬停點確認與交棒**：
   - 明確詢問：「**請掃一眼 `❓ 假設` 與 `rubric.md`：有沒有要推翻或微調的地方？若沒問題，我就將 `status` 改為 `confirmed` 並凍結 `rubric.md`，接下來要走哪一步？**」
     1. 尚未建專案 → 執行 **`init-project`**（依 `project_scale` 建立輕量或完整八步＋五層工程骨架）
     2. 需要查技術前例或論文 → 執行 **`paper-research`**（專案八步 Step 3＋NotebookLM）
     3. 完整版專案且路線已明 → 進入八步 Step 4（畫 Mermaid 流程圖與狀態機、寫 `specs/規格.md` 並紅隊挑錯）
     4. 單一交付任務（簡報／生圖／教材）→ 直接攜帶 `📋 一段式需求規格` 交棒對應技能（如 `15-slides`、`12-draw`）
