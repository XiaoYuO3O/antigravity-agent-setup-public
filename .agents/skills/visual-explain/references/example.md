# 圖文解說標準 Few-shot 正例（`visual-explain` 按需參考）

> 需要對齊四段式節奏或 Mermaid 寫法時再載入本檔；平時不佔常駐視窗。

---

## 示範題目：「請解釋 `check_rdq.py` 跟原本只寫在 `SKILL.md` 差在哪？」

### 1. 一句白話定位 ＋ 生活比喻
`check_rdq.py` 是把原本「用嘴巴提醒 AI 別寫模糊詞」升級成「電腦自動抓錯的檢票閘門」。就像圖書館原本只貼海報「請勿攜帶飲料」（AI 忙起來照樣帶進去），裝了閘門感應器後，只要 `rubric.md` 出現「美觀、良好」或還沒 `confirmed`，直接嗶嗶擋下來不給過。

### 2. 升級前後對照圖（Mermaid `flowchart LR`）
```mermaid
flowchart LR
    subgraph Before["升級前 (純文字提醒)"]
        B1["SKILL.md 寫禁模糊詞"] --> B2["AI 偶爾偷寫良好與美觀"]
        B2 --> B3["人類目視漏看就動工"]
    end
    subgraph After["升級後 (Harness 硬檢核)"]
        A1["產出 specs 與 rubric"] --> A2["跑 check_rdq.py"]
        A2 --> A3["Exit Code 0 才准交棒"]
        A2 --> A4["抓到模糊詞回傳 Exit 1"]
    end
```

### 3. 實際操作情境圖（Mermaid `sequenceDiagram`）
```mermaid
sequenceDiagram
    actor User as 使用者
    participant Agent as AI Agent
    participant Checker as check_rdq.py

    User->>Agent: "跑 RDQ，我想做班級抽籤小工具"
    Agent->>Agent: 產出 specs/需求.md 與 rubric.md
    Agent->>Checker: python3 scripts/check_rdq.py --spec specs/需求.md --rubric rubric.md
    Checker-->>Agent: Exit 1 (第 12 行含模糊詞「美觀」)
    Agent->>Agent: 改為「按鈕字體 >= 16px 且手機不水平捲動」
    Agent->>Checker: 重跑 check_rdq.py
    Checker-->>Agent: Exit 0 (PASS)
    Agent-->>User: 呈現過關雙文件，請確認後改為 confirmed
```

### 4. 一眼看懂速查表
| 項目 | 升級前（文字叮嚀） | 升級後（`check_rdq.py`） | 解決的痛點 |
| :--- | :--- | :--- | :--- |
| 模糊形容詞 | 靠 AI 自覺不寫 | 程式掃描 11 禁用詞報行號 | 杜絕「看起來很專業」假驗收 |
| `status` 閘門 | 靠記憶停下來問 | `--require-confirmed` 直接擋 | 防止未確認就偷動工 |
| 規格卡篇幅 | 可能越寫越長 | 超過 60 行自動告警 | 維持一螢幕快速掃讀 |
