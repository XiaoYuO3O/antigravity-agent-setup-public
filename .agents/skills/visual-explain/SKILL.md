---
name: visual-explain
description: >-
  Explains concepts, tools, workflows, project repos, existing architectures, or upgrade diffs in two tiers.
  Light (default): a seven-part walkthrough — one-line definition with a role-per-component analogy,
  one big-picture diagram plus up to two supporting diagrams (AntiGravity MUST render via built-in
  Nano Banana 3 `image-generator` subagent first, and on quota/limit exhaustion automatically downgrade
  along the official Nano Banana ladder — Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 ->
  Nano Banana 2 Lite — via `12-draw`'s Interactions API script, never `generative_ui` or ASCII fallback;
  if in read-only Plan Mode, must exit Plan Mode first to generate images; chat never shows raw Mermaid), what the thing itself did, a component table with a
  "how it relates to you" column, a three-beat scenario, how to run or demo it, and a quick-lookup
  table with one-line summary and caveats. Heavy: the Light definition and lookup table plus four
  mandatory diagrams (system architecture, data flow, sequence, state machine). All diagrams stay
  small and readable. Use when the user says 「請解釋」, 「圖文解釋」, 「用圖文說明」, 「畫圖解釋」,
  「畫圖給我看」, 「舉實際情境解釋」, 「讓我了解全貌」; use Heavy when they say 「重工」, 「完整圖解」,
  「系統架構圖」, 「資料流向圖」, 「時序圖」, 「狀態機」, or ask for Step 4 spec diagrams. Don't use
  for slide decks (use 15-slides), requirement interviews (use rdq), or trivial one-line lookups
  where a diagram adds clutter.
---

# 圖文解說技能（`visual-explain`：輕量／重工兩層）

> **核心定位**：使用者說「**請解釋**」時，用白話＋簡單圖解讓他看懂，並讓他知道**自己在圖上的哪個位置**。分兩層：
> - **輕量**（預設）：七段式，讓使用者讀懂他問的內容、現有架構或不解的地方。
> - **重工**：在輕量的定位與速查表之上，**強制**補齊系統架構圖、資料流向圖、時序流程圖、狀態機四張圖。

## 觸發詞與負向邊界
- **輕量觸發**：`請解釋`、`請解釋一下`、`圖文解釋`、`用圖文說明`、`畫圖解釋`、`畫圖給我看`、`舉實際情境解釋`、`用白話和圖解釋`、`讓我了解全貌`
- **重工觸發**：`重工`、`完整圖解`、`系統架構圖`、`資料流向圖`、`時序圖`、`狀態機`、`畫完整架構`，或八步 Step 4「規格與圖」需要正式圖。
- **不適用（負向邊界）**：
  - 要產出 `.pptx`／HTML／Google Slides 投影片 → **`15-slides`**。
  - 要做需求探索與驗收條件 → **`rdq`**。
  - 單一路徑、單一指令報錯或是非題 → 直接簡短回覆，不硬塞圖。

## 模式判定（動手前先決定，並在回覆第一行標明「輕量」或「重工」）
1. 使用者說了重工觸發詞，或要的是可放進 `specs/規格.md` 的正式圖 → **重工**。
2. 其他「請解釋」→ **輕量**。
3. 拿不準 → 先做**輕量**，最後一行用一句話詢問是否要升級成重工；不自行升級。

## 執行前鐵律：先查證再畫圖（兩層都適用）
- 解說對象若是**本專案程式碼、別人交付的 repo、技能（`SKILL.md`）、腳本、設定檔或知識庫筆記**，畫圖前**必須先以唯讀工具讀取真實檔案**（或回查 `Clipping/`、`知識庫/` 原文）；圖中的檔名、參數與資料流向要與現況一致，嚴禁憑印象編造。
- **數字要用指令算**：檔案數、API 路徑數、測試數、commit 數等，用 `git ls-files`、OpenAPI、測試輸出等實際算出，不估。
- **文件和程式不一致時以程式為準**，啟動或操作類文件過時在第 6 段點出，架構或功能面提醒放在第 7 段注意事項，不重複敘述。
- 使用者說明某部分是舊版、demo 或已移除時，圖與說明**以現況為準**，不再畫出舊部分。
- 查不到的部分寫「未確認」，不畫成事實。
- 版型與寫法範例：[references/example.md](references/example.md)（需要時再載入；**範例三是輕量的標準範本**）。

---

## 一、輕量模式（預設）：七段式

> 標準範本：`references/example.md` 範例三（解釋隊友交付的系統 repo）。解釋對象較小（單一工具、單一概念）時，第 3、6 段不適用可省略，其餘五段必寫。

### 1. 一句話定位 ＋ 角色比喻
- 第一句講人話：**它是什麼、解決什麼困擾**；術語第一次出現要白話解釋。
- 比喻要**一個元件對一個角色**（例：櫃台、查資料員、警衛室、跑腿、檔案櫃），讓使用者能把每個角色對回圖上的方塊。

### 2. 全貌圖（主圖）＋ 你在哪裡
- 主圖 1 張（照 flowchart 結構構思，呈現方式依第四節）：多個元件配合用上下分層；單一工具或升級用左右對照。
- 圖下一句點出重點，並說明**使用者負責或會碰到的是哪個方塊、哪一條線**。
- 可再加 **1–2 張輔助圖**（例：一次操作的小時序圖、資料流向、升級前後對照），**全部 ≤ 3 張**；每張圖上方一行標題、下方一行「怎麼讀」。

### 3. 它本身做了什麼（解釋 repo、版本、工具或升級時必寫）
- 例：Git 有幾個 commit、哪些分支與 tag、使用者的分支從哪裡岔出；工具改了哪些設定、裝了什麼。

### 4. 組成對照表
- 欄位固定：`資料夾／元件｜是什麼｜跟你的關係`，3–8 列。
- 「跟你的關係」寫使用者要不要碰、誰負責（例：「你的串接主戰場」「隊友負責，你不碰」）。

### 5. 一次操作背後發生什麼（三拍）
- 帶入使用者的真實脈絡，不用 `Foo / Bar` 假例子。
- 三拍：**你說什麼 → 背後做了什麼（編號步驟，引用真實檔名）→ 你拿到什麼**。
- 步驟 ≤ 5 時用文字；需要圖時用第 2 段的輔助圖。

### 6. 怎麼跑／怎麼展示（對象可以執行時）
- 啟動方式、入口網址或指令、哪些服務是 Mock、展示腳本有哪幾段。
- 啟動指令或操作教學文件與程式不一致時在這裡點出來，並說以哪份為準。

### 7. 速查表 ＋ 一句話總結 ＋ 注意事項
- 速查表 3–5 列：`你想做的事｜去看哪裡`（或 `你想做的事｜你只要說｜觸發什麼`）。
- 一句話總結：它是什麼，以及使用者在其中管哪一塊。
- 查證時發現的 1–2 個架構或功能面注意事項（如預設關閉的舊功能、尚未驗證的假設、待確認的事；不與第 6 段操作文件重複）放最後，再用一句話問要不要升級重工。

---

## 二、重工模式：輕量定位與速查表 ＋ 四張強制圖

先完成輕量第 1 段（定位＋比喻）與第 7 段（速查表＋總結）；第 4 段組成對照表若本對話已給過可省略。中間改為下列四張圖，**依序全部出現，不得省略**：

| 順序 | 圖 | 圖型（寫入檔案時的 Mermaid 語法） | 回答的問題 |
| :-: | :--- | :--- | :--- |
| 1 | **系統架構圖** | `flowchart TD` | 有哪些元件？各自負責什麼？ |
| 2 | **資料流向圖** | `flowchart LR` | 資料從哪來、經過哪裡、存到哪？ |
| 3 | **時序流程圖** | `sequenceDiagram` | 一次操作中，誰先誰後呼叫誰？ |
| 4 | **狀態機** | `stateDiagram-v2` | 主要物件有哪些狀態？什麼事件讓它轉換？ |

規定：
- **每張圖上方一行標題、下方一行「怎麼讀」**（例：「從左往右看：學生上傳 → 存檔 → 批改」）。
- 架構圖可用虛線框分出 ≤ 3 層（例：使用者端／後端／資料與外部）；資料流向圖標出使用者負責的區段；狀態機挑**使用者最常追問的那個物件**（例：一筆提問、一張案件）。
- 某張圖確實不適用（例如純計算腳本沒有狀態），**仍要保留該標題**，寫「不適用：<一句理由>」，不可默默略過。
- 元件太多時**拆成多張小圖**（例：「架構圖 1／2：前端」），不得把字縮小硬塞。
- 每張圖的元件名稱要一致（同一個東西四張圖都用同一個名字）。
- 使用者要求寫入檔案，且專案有 `specs/規格.md` 時，依該檔順序（流程圖 → 狀態機 → 規格 → 紅隊挑錯）寫入；預設只在對話中呈現。
- 對話中的四張圖一律依第四節渲染成內嵌視覺化或圖片；Mermaid 原始碼只在寫入 `specs/規格.md`、Obsidian 時使用。

---

## 三、圖示簡潔紅線（兩層都必守：不要大量線條、不要超小字）

| 項目 | 上限 |
| :--- | :--- |
| `flowchart` 節點數 | 每張 **≤ 8 個** |
| 每個節點拉出去的線 | **≤ 3 條**；同一張圖盡量不交叉 |
| `subgraph`／虛線分組框 | 每張 **≤ 3 組**，不巢狀 |
| `sequenceDiagram` | 參與者 **≤ 4**、訊息 **≤ 8 則** |
| `stateDiagram-v2` | 狀態 **≤ 6 個**，不用複合狀態 |
| 節點／狀態文字 | **≤ 12 字** |
| 連線標籤與時序訊息 | **≤ 10 字**；指令與長路徑放圖下文字，不放圖裡 |

- 超過上限就**拆圖或刪枝節**，不要縮字、不要加 `classDef` 改小字級。
- 不用 `linkStyle`、`style` 調字級或線寬；顏色只用 2–3 組並附一行圖例（例：「綠＝你負責　紫＝後端　灰＝資料」）。

## 四、呈現方式（必守：對話中不放 Mermaid 程式碼區塊）
- **Claude Code 桌面版（Code 分頁）、Remote Control 與手機 App 都不渲染 Mermaid**，使用者只會看到原始碼（2026-12-10 使用者第二次回報）。對話中絕不放 Mermaid 程式碼區塊，依執行中的 Agent 選用對應方式：

| Agent 環境 | 對話呈現方式 | 備註 |
| :--- | :--- | :--- |
| **AntiGravity（專屬）** | **強制**優先使用內建 Google 生圖模型 **Nano Banana 3**（呼叫 `invoke_subagent(TypeName="image-generator", ...)`）產圖；若實跑達上限／配額耗盡，改執行 `12-draw` 的 Interactions API 備援腳本（`uv run --with "google-genai>=3.8.0" python <12-draw_dir>/scripts/generate_image.py --start-model gemini-nano-banana-2.1 ...`）依序自動降級 **Nano Banana 2.1 → Nano Banana Pro → Nano Banana 2 → Nano Banana 2 Lite**，並於回覆明確標註「實際模型與降級原因」。無論哪一級模型產圖，交付前都必以 `read_file` 讀圖確認繁體中文關鍵文字無亂碼、不切字，再呈現圖片（`![標題](file:///...)`）；**嚴禁**靜默改用 `generative_ui` 或窄版純文字框線圖。若當下處於唯讀規劃模式（Plan Mode），**必須先 `exit_plan_mode` 切入執行階段再產圖**；僅當未設 `GEMINI_API_KEY` 或全數 5 級模型皆達上限／報錯時，才停下回報失敗原因與嘗試清單並詢問使用者 | 必先以 `read_file` 讀圖品管並標註實際模型；圖片僅存對話 artifact 目錄或被 Git 排除之 `outputs/` |
| **Claude Code** | ① **內嵌視覺化**：用 `mcp__visualize__show_widget`（先靜默呼叫 `mcp__visualize__read_me` 再用 SVG 畫；一次一張圖，圖間寫一句說明）<br>② **圖片檔**：使用者可能在 Remote Control／手機看時，同一份標記另存 `.svg` 用 `SendUserFile`（`display: "render"`）送出，多張一次送 | 無內建 Nano Banana 3（若有 `GEMINI_API_KEY` 亦可選用 `12-draw` 腳本）；兩者皆不可用時改窄版純文字圖 |
| **其他 Agent（Codex／OpenCode 等）** | 無內建 Nano Banana 3 時依各自支援方式產圖（SVG／PNG 存至被 Git 排除的 `outputs/`）；皆不可用時改用**窄版純文字框線圖**（由上往下、每行 ≤ 30 個全形字寬）或表格 | 無法確定對話會渲染 Mermaid 時絕不賭 Mermaid |

- **SVG vs PNG 統一分流口徑**：
  - **輕量架構／概念圖（非 AntiGravity）**：直接輸出 `.svg` 即可（本機 ffmpeg 沒有 SVG 解碼器，不必轉 PNG）。
  - **高密度數據／報表決策圖（如 `08-firebase` 階段 0 三張對照圖）**：Claude Code／其他 Agent 先出 `.svg` 再用無頭瀏覽器轉 2x `.png` 並先讀圖確認不切字再傳；AntiGravity 一律強制優先使用 **Nano Banana 3**（`image-generator`），觸頂時依 `12-draw` 階梯降級（`Nano Banana 2.1 → Pro → 2 → 2 Lite`）產圖，交付前一律以 `read_file` 讀圖確認數字與文字無誤。
- **圖片檔做法（同一份標記兩用）**：內嵌版用內建類別（`c-teal`、`c-purple`、`c-gray`、`th`、`ts`、`arr`）；檔案版沿用同一份標記，在檔頭加 `<style>` 定義這些類別的淺色配色、白底 `<rect>` 與中文字型（`Microsoft JhengHei`、`PingFang TC`、`Noto Sans TC`），箭頭 marker 改用固定色；`width`／`height` 設為 `viewBox` 的 2 倍讓手機看得清楚。存到專案被 Git 排除的 `outputs/`（或 scratchpad）。
- 第三節的簡潔紅線不論哪種呈現方式都適用（SVG 與生成圖也一樣：節點 ≤ 8、文字 ≤ 12 字）。

### 寫入檔案時的 Mermaid 語法防呆
Mermaid 原始碼只寫進會渲染的檔案（Obsidian 筆記、GitHub 上的 Markdown、`specs/規格.md`），並遵守：
1. **只用通用圖型**：`flowchart TD`、`flowchart LR`、`sequenceDiagram`、`stateDiagram-v2`、`erDiagram`。
2. **特殊字元加雙引號**：節點文字含 `()`、`[]`、`:`、箭頭或斜線時，寫成 `A["節點 (範例)"]`。
3. **不用 HTML 標籤**：不寫 `<br/>`、`<b>`；要換行就拆短句。
4. **繁體中文**：只保留必要專有名詞（如 `MCP`、`SKILL.md`、`Exit Code 0`）。

## 收尾檢核（必做）
- [ ] 第一行已標明「輕量」或「重工」。
- [ ] 圖中檔名、指令、參數、數字皆已讀取真實檔案或用指令算過，無憑空腦補；過時文件已點出。
- [ ] 每張圖都在第三節上限內（節點、線、參與者、狀態、字數），且有標題與「怎麼讀」。
- [ ] 對話回覆沒有 Mermaid 程式碼區塊；已依執行中的 Agent 以對應視覺方式呈現（AntiGravity **已實際呼叫 `image-generator`（Nano Banana 3）或依 `12-draw` Interactions API 階梯降級產出圖片並以 `read_file` 讀圖確認無亂碼，且已標註實際使用模型**，未靜默以 `generative_ui` 或純文字框線圖取代；Claude Code 用內嵌視覺化並視需要以 `SendUserFile` 送 `.svg`；其他 Agent 用各自產圖方式或窄版純文字圖）。
- [ ] 寫入檔案的 Mermaid 只用通用圖型、特殊字元已加雙引號、零 HTML 標籤。
- [ ] 輕量：七段都有（第 3、6 段不適用時已省略）；圖 ≤ 3 張；組成表有「跟你的關係」欄；已點出使用者在圖上的位置。
- [ ] 重工：另含系統架構、資料流向、時序流程、狀態機四張圖（不適用者已寫理由），每張有「怎麼讀」。
