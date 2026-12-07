---
name: visual-explain
description: >-
  Explains concepts, tools, workflows, existing architectures, or upgrade diffs in two tiers.
  Light (default): plain-language analogy, one before/after or concept Mermaid diagram,
  a hands-on usage scenario, and an at-a-glance table, so the user understands what they
  asked, the current architecture, or the part that confuses them. Heavy: everything in
  Light plus four mandatory diagrams (system architecture, data flow, sequence, state
  machine). All diagrams stay small and readable. Use when the user says 「請解釋」,
  「圖文解釋」, 「用圖文說明」, 「畫圖解釋」, 「畫圖給我看」, 「舉實際情境解釋」; use Heavy when they
  say 「重工」, 「完整圖解」, 「系統架構圖」, 「資料流向圖」, 「時序圖」, 「狀態機」, or ask for
  Step 4 spec diagrams. Don't use for slide decks (use 15-slides), requirement interviews
  (use rdq), or trivial one-line lookups where a diagram adds clutter.
---

# 圖文解說技能（`visual-explain`：輕量／重工兩層）

> **核心定位**：使用者說「**請解釋**」時，用白話＋簡單圖解讓他看懂。分兩層：
> - **輕量**（預設）：讓使用者讀懂他問的內容、現有架構或不解的地方。
> - **重工**：在輕量之上，**強制**補齊系統架構圖、資料流向圖、時序流程圖、狀態機四張圖。

## 觸發詞與負向邊界
- **輕量觸發**：`請解釋`、`請解釋一下`、`圖文解釋`、`用圖文說明`、`畫圖解釋`、`畫圖給我看`、`舉實際情境解釋`、`用白話和圖解釋`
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
- 解說對象若是**本專案程式碼、技能（`SKILL.md`）、腳本、設定檔或知識庫筆記**，畫圖前**必須先以唯讀工具讀取真實檔案**（或回查 `Clipping/`、`知識庫/` 原文）；圖中的檔名、參數與資料流向要與現況一致，嚴禁憑印象編造。
- 查不到的部分寫「未確認」，不畫成事實。
- 版型與寫法範例：[references/example.md](references/example.md)（需要時再載入）。

---

## 一、輕量模式（預設）：四段式

### 1. 一句白話定位 ＋ 生活比喻
- 第一句講人話：**它是什麼、解決什麼困擾**；術語第一次出現要白話解釋。
- 補 1–2 句比喻。

### 2. 一張概念圖（Mermaid `flowchart`）
- 單一工具或升級：`flowchart LR` 左右對照（沒用 vs 有用、升級前 vs 升級後）。
- 多個元件配合：`flowchart TD` 上下分工。
- **只畫一張**，抓重點。

### 3. 實際操作情境（三拍節奏）
- 帶入使用者的真實脈絡，不用 `Foo / Bar` 假例子。
- 三拍：**你說什麼 → 背後做了什麼 → 你拿到什麼**。
- 步驟 ≤ 4 時可用文字箭頭代替圖；需要圖時用小型 `sequenceDiagram`。

### 4. 速查表 ＋ 一句話總結
- 3–5 列 Markdown 表（例：`你想做的事｜你只要說｜觸發什麼`）。
- 有可執行的下一步時，給 1–2 個選項。

---

## 二、重工模式：輕量四段 ＋ 四張強制圖

先完成輕量第 1、4 段（白話定位、速查表），中間改為下列四張圖，**依序全部出現，不得省略**：

| 順序 | 圖 | Mermaid 圖型 | 回答的問題 |
| :-: | :--- | :--- | :--- |
| 1 | **系統架構圖** | `flowchart TD` | 有哪些元件？各自負責什麼？ |
| 2 | **資料流向圖** | `flowchart LR` | 資料從哪來、經過哪裡、存到哪？ |
| 3 | **時序流程圖** | `sequenceDiagram` | 一次操作中，誰先誰後呼叫誰？ |
| 4 | **狀態機** | `stateDiagram-v2` | 主要物件有哪些狀態？什麼事件讓它轉換？ |

規定：
- **每張圖上方一行標題、下方一行「怎麼讀」**（例：「從左往右看：學生上傳 → 存檔 → 批改」）。
- 某張圖確實不適用（例如純計算腳本沒有狀態），**仍要保留該標題**，寫「不適用：<一句理由>」，不可默默略過。
- 元件太多時**拆成多張小圖**（例：「架構圖 1／2：前端」），不得把字縮小硬塞。
- 每張圖的元件名稱要一致（同一個東西四張圖都用同一個名字）。
- 使用者要求寫入檔案，且專案有 `specs/規格.md` 時，依該檔順序（流程圖 → 狀態機 → 規格 → 紅隊挑錯）寫入；預設只在對話中呈現。

---

## 三、圖示簡潔紅線（兩層都必守：不要大量線條、不要超小字）

| 項目 | 上限 |
| :--- | :--- |
| `flowchart` 節點數 | 每張 **≤ 8 個** |
| 每個節點拉出去的線 | **≤ 3 條**；同一張圖盡量不交叉 |
| `subgraph` 分組 | 每張 **≤ 3 組**，不巢狀 |
| `sequenceDiagram` | 參與者 **≤ 4**、訊息 **≤ 8 則** |
| `stateDiagram-v2` | 狀態 **≤ 6 個**，不用複合狀態 |
| 節點／狀態文字 | **≤ 12 字** |
| 連線標籤與時序訊息 | **≤ 10 字**；指令與長路徑放圖下文字，不放圖裡 |

- 超過上限就**拆圖或刪枝節**，不要縮字、不要加 `classDef` 改小字級。
- 不用 `linkStyle`、`style` 調字級或線寬；顏色裝飾非必要不用。

## 四、Mermaid 跨平台渲染防呆（必守）
1. **只用通用圖型**：`flowchart TD`、`flowchart LR`、`sequenceDiagram`、`stateDiagram-v2`、`erDiagram`。
2. **特殊字元加雙引號**：節點文字含 `()`、`[]`、`:`、箭頭或斜線時，寫成 `A["節點 (範例)"]`。
3. **不用 HTML 標籤**：不寫 `<br/>`、`<b>`；要換行就拆短句。
4. **繁體中文**：只保留必要專有名詞（如 `MCP`、`SKILL.md`、`Exit Code 0`）。

## 收尾檢核（必做）
- [ ] 第一行已標明「輕量」或「重工」。
- [ ] 圖中檔名、指令、參數皆已讀取真實檔案核對，無憑空腦補。
- [ ] 每張圖都在第三節上限內（節點、線、參與者、狀態、字數）。
- [ ] Mermaid 只用通用圖型、特殊字元已加雙引號、零 HTML 標籤。
- [ ] 輕量：白話比喻、1 張概念圖、操作情境、3–5 列速查表都有。
- [ ] 重工：另含系統架構、資料流向、時序流程、狀態機四張圖（不適用者已寫理由），每張有「怎麼讀」。
