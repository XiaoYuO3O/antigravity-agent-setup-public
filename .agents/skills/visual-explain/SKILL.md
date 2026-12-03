---
name: visual-explain
description: >-
  Explains technical concepts, tools, workflows, MCP servers, or upgrade diffs using the
  user's preferred visual-first format: plain-language analogy, before/after or architecture
  Mermaid diagram, concrete hands-on usage scenario diagram (what the user types -> what
  runs behind the scenes -> what output is produced), and an at-a-glance decision table.
  Use when the user says 「請解釋」, 「圖文解釋」, 「用圖文說明」, 「畫圖解釋」, 「畫圖給我看」,
  「舉實際情境解釋」, or asks to explain a tool/workflow/upgrade visually. Don't use for
  making slide decks (use 15-slides), running requirement interviews (use rdq), or trivial
  one-line factual/syntax lookups where a diagram adds clutter.
---

# 圖文解說習慣技能（`visual-explain`）

> **核心定位**：當使用者說「**請解釋**」或要求用圖文說明工具、架構、升級差異與工作流時，一律以**白話人話 ＋ Mermaid 圖解 ＋ 真實操作情境 ＋ 速查對照表**回覆，讓使用者一眼看懂「這是什麼、跟原本差在哪、實際怎麼用」。

## 觸發詞與負向邊界
- **適用觸發**：`請解釋`、`請解釋一下`、`圖文解釋`、`用圖文說明`、`畫圖解釋`、`畫圖給我看`、`舉實際情境解釋`、`用白話和圖解釋`
- **不適用情境（負向邊界）**：
  - 要產出可簡報的 `.pptx` / HTML / Google Slides 投影片 → 使用 **`15-slides`**。
  - 要做專案需求探索與撰寫驗收標準 → 使用 **`rdq`**。
  - 僅詢問單一檔案路徑、單一終端指令報錯或簡短是非題 → 直接簡潔回覆，不硬塞多餘圖表。

---

## 執行前鐵律：先查證再畫圖（防幻覺架構圖）
- 若解說對象為**本專案程式碼、技能（`SKILL.md`）、腳本、設定檔或知識庫筆記**，畫圖前**必須先以唯讀工具讀取真實檔案**（或回查 `Clipping/` 與 `知識庫/` 原文），確保圖中出現的檔名、參數、旗標與資料流向 100% 與現況一致，嚴禁憑印象編造不存在的檔名或功能。
- 標準四段式完整正例參考：[references/example.md](references/example.md)（需要對齊版型與 Mermaid 寫法時再按需載入）。

---

## 標準四段式圖文輸出結構

### 1. 一句白話定位 ＋ 生活比喻
- 第一句直接講人話：**它是什麼、幫你解決什麼痛點**（禁用未解釋的術語堆疊）。
- 補一個 1–2 句的直覺比喻（例如「沒用 vs 有用」的對照感）。

### 2. 概念／分工／前後對照圖（Mermaid `flowchart`）
- 依主題選擇最適合的視覺結構：
  - **單一工具或新功能**：畫左右對照 `flowchart LR`（「沒接／升級前」vs「接了／升級後」）。
  - **多工具配合或系統架構**：畫上下分層 `flowchart TD`（清楚標出分工邊界與資料流向）。
- 每個節點文字精簡（盡量 ≤ 18 字），抓重點不塞整段散文。

### 3. 實際操作情境圖（Mermaid `sequenceDiagram` 或 `flowchart`）
- **優先帶入使用者的真實脈絡**（當前工作區專案、常用工具鏈或日常研究／教學場景），避免空泛的 `Foo / Bar` 假例子。
- 清楚呈現三拍節奏：
  1. **你實際打什麼口語指令**
  2. **背後 AI／工具自動做了什麼步驟**
  3. **你最後實際拿到什麼檔案或結果**
- 若該工具或技能有雙模式（例如 `Lite` vs `Full`），視需要提供 1～2 個對照情境；單一小概念則以 1 張圖講清即可，不為湊數而畫。

### 4. 一眼看懂速查表 ＋ 一句話總結
- 附一張 3–5 列的 Markdown 對照表（例如：`你心裡想做的事｜你只要說的口語｜觸發的工具或模式`，或 `升級前｜升級後｜解決的痛點`）。
- 若有實作／安裝選項，最後給出 1–2 個明確可執行的下一步選項。

---

## Mermaid 跨平台渲染防呆紅線（必守）
為確保在 AntiGravity、Obsidian、GitHub 與 Markdown 預覽器都能零錯誤渲染：
1. **只用通用支援圖型**：`flowchart TD`、`flowchart LR`、`sequenceDiagram`、`stateDiagram-v2`、`erDiagram`（禁用冷門或實驗性語法）。
2. **特殊字元必加雙引號**：節點文字凡含括號 `()`、方括號 `[]`、冒號 `:`、箭頭或斜線，一律以雙引號包住，例如 `A["節點說明 (範例)"]`。
3. **避免 HTML 標籤**：節點與訊息標籤內不寫 `<br/>`、`<b>` 等 HTML 標籤；需要換行時改用 `\n` 或拆成簡潔短句。
4. **中文介面友善**：圖內節點與標題一律使用繁體中文，僅保留必要專有名詞（如 `MCP`、`SKILL.md`、`Exit Code 0`）。

## 收尾檢核（必做）
- [ ] 圖中所有專案檔名、指令與參數皆已讀取真實檔案核對，無憑空腦補。
- [ ] Mermaid 僅使用通用圖型、含特殊字元節點皆已加雙引號、全文零 HTML 標籤。
- [ ] 已包含白話比喻、對照／架構圖、真實情境圖與 3–5 列速查表。
