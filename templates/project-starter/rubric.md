# 專案驗收條件表（Frozen Rubric）

> **狀態**：`DRAFT`（經使用者定案後改為 `FROZEN — YYYY-MM-DD`，審查期間**嚴禁修改或放寬條目**）
> **撰寫鐵律**：每條必須能客觀判定 `PASS / FAIL`。**嚴禁出現**「良好、適當、清楚、美觀、穩定、高效、完善、流暢」等模糊形容詞。

---

## 一、硬檢核（Deterministic — 由程式指令判定，Exit Code `0` 才算過）

- [ ] **H1（工作區健康與無雲端風險）**：執行 `python scripts/workspace_doctor.py --offline` 回傳 Exit Code `0`（無 `[阻擋]`）。
- [ ] **H2（核心功能測試通過）**：執行 `<填入測試指令，例如 pytest -q 或 python -m unittest>` 回傳 Exit Code `0`，且 0 項 skipped/failed。
- [ ] **H3（機密與隱私紅線）**：`git ls-files` 不包含 `.env`、`*.pem`、`*.key`；原始碼零硬編碼 API Key；若為教學 App，表單與資料庫 Schema 零學生真實姓名欄位（僅班級＋座號）。
- [ ] **H4（業務專屬硬檢核）**：`<填入具體檢核腳本或指令，並用故意放錯測試確認抓得到>`。

---

## 二、軟檢核（Rubric — 由乾淨視窗唯讀子代理 `rubric-grader` 先列證據後評分）

- [ ] **S1（規格一致性）**：實作行為與 `specs/需求.md`、`specs/規格.md` 之流程圖／狀態機無矛盾；審查須引用對應程式碼檔案與行號。
- [ ] **S2（可讀性與邊界誠實）**：對外文件／介面明確列出已知限制與錯誤指引，無殘留 `TODO` / `TBD` 佔位字樣；審查須附逐檔行號證據。

---

## 三、自動修復迴圈停止條件（若啟用 `scripts/run_loop.py`）
- `PASS`：所有硬檢核缺陷清單為空
- `HANDOFF_MAX_ITERS`：達上限 `5` 輪仍未全過 → 停止並寫入 `handoff.md` 交人
- `HANDOFF_TIME_BUDGET`：累計超過 `600` 秒 → 停止交人
- `HANDOFF_NO_PROGRESS`：連續 `2` 輪缺陷完全沒變 → 立即停止避免空轉燒錢
