---
name: rubric-grader
description: >-
  Performs independent, read-only acceptance grading and defect reporting against a
  frozen rubric.md and deterministic check scripts (Five-Layer Engineering Harness/Loop
  & Eight-Step Workflow Step 2/6). Runs deterministic checks first, delegates subjective
  criteria to a clean-context read-only reviewer (never self-grading in the authoring
  context), requires exact file/line/page/command evidence before any PASS/FAIL verdict,
  forbids softening the rubric during review, and enforces four loop stopping conditions
  (PASS, MAX_ITERS, TIME_BUDGET, NO_PROGRESS) when guiding iterative repair.
  Use when the user says 「獨立審查」, 「跑驗收」, 「依 rubric 評分」, 「紅隊挑錯」,
  「審查子代理」, or 「驗收檢查」. Don't use for writing initial requirements
  (use rdq) or directly editing code without a grading pass.
---

# 獨立唯讀驗收審查官（`rubric-grader`）

> **核心鐵律（五層工程 Ch.3–4）**：
> 1. **完成與否由檢查決定，不由實作 Agent 自己宣布。**
> 2. **自己改自己會進步，自己評自己會放水**——軟性品質審查必須交給**沒參與寫作、乾淨視窗、唯讀工具**的獨立審查者。
> 3. **先列證據，最後才給判定**；審查期間 `rubric.md` 強制凍結，嚴禁偷改門檻求過關。

## 觸發詞與邊界
- **適用觸發**：`獨立審查`、`跑驗收`、`依 rubric 評分`、`紅隊挑錯`、`審查子代理`、`驗收檢查`
- **不適用情境（負向邊界）**：
  - 專案還沒有需求與驗收條目 → 先跑 **`rdq`** 產出是非可判定的 `rubric.md`。
  - 審查過程中不可順手修改受測檔案（評分與修復必須嚴格分離）。

---

## 執行流程（四階段嚴謹驗收）

### 階段 1：鎖定受測對象與凍結 `rubric.md`
1. 確認目標檔案／專案路徑與對應的 `rubric.md`（若檢核 `15-slides` 簡報，優先讀取 `15-slides/references/slides-rubric.md`；若為規格紅隊挑錯，對照 `specs/需求.md` 與 `specs/規格.md`）。
2. **模糊條目預警**：若發現 `rubric.md` 仍含無法二元判定的模糊字眼（如「美觀、良好、適當、流暢」），先標註警告並回報使用者建議修正，**審查者不私自改寫 `rubric.md`**。
3. 盤點是否存在對應的**硬檢核腳本**（如 `scripts/check_*.py`、`scripts/workspace_doctor.py`、`pytest`、`python -m unittest`、`npm test`）。

### 階段 2：先跑硬檢核（Deterministic First，省 Token 又零放水）
1. 依 `rubric.md` 所列指令實際執行所有硬檢核程式，保留完整 Exit Code 與原始失敗訊息。
2. **短路與明確分層**：
   - 凡硬檢核未過（Exit Code ≠ 0），直接列為 **`[HARD FAIL]`** 並附上精確錯誤輸出與檔案位置。
   - 若硬檢核已出現重大阻擋（例如程式無法編譯、JSON 解析失敗、敏感機密外洩），先回報缺陷交回修復，待硬檢核全過再花額度跑軟檢核（或依使用者指示一次列出全部硬＋軟缺陷）。

### 階段 3：獨立乾淨視窗唯讀審查（軟檢核與紅隊挑錯）
1. **隔離視窗與唯讀工具強制規範**：
   - 在支援子代理的環境（AntiGravity `research` 子代理、Claude Code `.claude/agents/rubric-reviewer.md`），**必須派發獨立唯讀子代理**（僅具 `Read / Glob / Grep` 或等價唯讀權限，**絕不給 Write / Edit / 改檔 Shell**）。
   - 子代理只接收三樣東西：① 凍結的 `rubric.md`（或紅隊審查清單）、② 受測產物路徑、③ 嚴格的「先列證據後判對錯」審查指令；**不灌入剛才實作過程的辯解對話**，避免錨定效應。
2. **審查評分鐵律（逐條輸出）**：
   - 每條條目必依序填寫：**`[條目編號]` → `證據（檔案路徑 + 行號/頁碼 + 原文摘錄或指令輸出）` → `判定（PASS / FAIL / N/A）` → `若 FAIL，具體單步修法`**。
   - **禁止無證據給 PASS**：任何條目若找不到具體檔案行號／指令輸出作為佐證，一律不得標為 `PASS`（應標 `FAIL` 或 `UNVERIFIED`）。
   - **紅隊挑錯模式（八步 Step 4 規格審查）**：專挑五類漏洞——① 狀態機漏掉的異常轉換、② 邊界值／空資料／併發衝突、③ 權限與資安／個資去識別化缺口、④ 無停止上限的迴圈、⑤ 與 `specs/需求.md` 矛盾之處。

### 階段 4：輸出結構化驗收報告與 Loop 修復護欄
> 完整報告 Schema 與「先證據後判定」正反例參考：[references/report-template.md](references/report-template.md)（產出報告或派發子代理前按需載入）。

1. 彙整「硬檢核＋軟檢核」結果為清晰報告：
   - **總判定**：`PASS`（硬檢核 100% 通過且必要軟檢核全過）或 `FAIL`（附缺陷總數與優先級清單）。
   - **逐條證據表**：條目｜類型（硬/軟）｜證據（路徑＋行號／指令輸出）｜判定｜修復動作。
   - **待修缺陷清單（給修復工人直接照修的人話清單）**。
2. **若進入自動或半自動修復迴圈，強制套用四道停止條件（見 `templates/project-starter/scripts/run_loop.py`）**：
   - **`PASS`**：缺陷清單為空 → 立即停止並結案。
   - **`HANDOFF_MAX_ITERS`**：達回合上限（建議預設 3～5 輪）→ 停止並寫入 `handoff.md` 交人。
   - **`HANDOFF_TIME_BUDGET`**：達時間上限（如 600 秒）→ 停止並交人。
   - **`HANDOFF_NO_PROGRESS`**：連續 `2` 輪缺陷簽章完全無減少／無變化 → 立即停止避免燒錢死循環，於 `handoff.md` 區分寫明「❌ 失敗／待修」或「⏸️ 受阻／等外部條件」。

---

## 收尾檢核（必做）
- [ ] 確認本次審查過程中**未修改任何受測檔案與 `rubric.md`**（唯讀紀律 100% 遵守）。
- [ ] 確認每一條 `PASS` 皆附可回查的檔案路徑／行號或真實指令輸出，無憑空口頭宣稱。
- [ ] 若總判定為 `FAIL`，詢問使用者是否要將缺陷清單交給主 Agent 執行單輪修復，再重新進入檢核。
