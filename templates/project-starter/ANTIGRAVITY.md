# ANTIGRAVITY.md（專案單一事實源藍圖｜嚴守 ≤ 200 行）

> 本檔案只放**慢變動的專案固定規則**；動態進度與交接狀態請讀 `handoff.md`，驗收門檻請讀 `rubric.md`。

## 1. 專案簡介
- **專案名稱**：`<專案名稱>`
- **目標**：`<用 2～3 行說明這個專案解決誰的什麼問題、最終交付什麼產出>`
- **本機工作區（唯一合法 `.git` 位置）**：
  - Windows：`C:\Users\USER\Projects\<repo_name>`
  - macOS：`~/Projects/<repo_name>`
- **Google Drive Obsidian 駕駛艙**：
  - Windows：`g:\我的雲端硬碟\Ai agent\Obsidian Vault\01-專案與主題 (Projects)\<專案名稱>-駕駛艙.md`
  - macOS：`<OBSIDIAN_VAULT_MAC>/01-專案與主題 (Projects)/<專案名稱>-駕駛艙.md`（例：`~/Library/CloudStorage/GoogleDrive-<email>/My Drive/Ai agent/Obsidian Vault/...`）
- **Google Drive 專案資料夾（選填，僅放非私密大檔／交付物；無大檔可刪除此欄）**：
  - Windows：`g:\我的雲端硬碟\Ai agent\<專案名稱>\`
  - macOS：`~/Library/CloudStorage/GoogleDrive-<email>/My Drive/Ai agent/<專案名稱>/`

## 2. 常用指令（可直接複製執行）
```bash
# 跨平台工作區健檢（開工與收工必跑）
python scripts/workspace_doctor.py

# 專案自動化檢核 / 測試（依專案替換）
# python scripts/check_project.py
# pytest -q
```

## 3. 常駐紅線與禁止事項
- **Git 放本機、筆記放雲端**：絕不將含 `.git` 的程式碼放進 Google Drive / OneDrive / Dropbox / iCloud。
- **大檔不進 Git、非私密大檔存雲端**：模型權重（`.safetensors`、`.gguf`、`.pt`、`.pth`、`.onnx`）、資料庫（`.db`、`.sqlite`、`.sqlite3`）與資料集（`data/`、`models/`）嚴禁進 Git Repo；非私密大檔改存上述 Google Drive 對應專案資料夾，私密錄音與未去識別化個資仍嚴禁進任何同步資料夾。
- **開工優先安全快轉**：開工先做工作區健檢與 `git fetch`；僅當工作樹完全乾淨且純粹落後遠端時自動執行 `git pull --ff-only`。若有未提交變更或與遠端分歧，嚴禁自動 merge/rebase；`git push` 與公開倉庫一律須先經確認。
- **機密與個資零外洩**：嚴禁提交 `.env`、API Key、Token、Cookie、私鑰；若為教學互動 App，學生端一律**只收班級＋座號，嚴禁收集真實姓名**。
- **唯讀資料保護**：若專案含 `Clipping/` 或 `創作庫/` 等原始資料夾，嚴禁修改或覆蓋原檔。
- **跨平台編碼防呆**：Windows 中文語系（cp936/cp950）下，Python `subprocess.*(text=True)` 必加 `encoding="utf-8", errors="replace"`，`open()`／`read_text()`／`write_text()` 必加 `encoding`，讀 JSON 設定檔用 `utf-8-sig`；Node／其他語言讀寫檔案同樣明確指定 UTF-8。
- **完成由檢查決定**：未執行 `rubric.md` 所列硬檢核指令並取得 Exit Code `0` 前，嚴禁口頭宣布完成。

## 4. 完成定義（Definition of Done）
1. `rubric.md` 所列全部硬檢核指令回傳 Exit Code `0`。
2. 必要軟檢核已交由乾淨視窗唯讀審查者（`rubric-grader`）依證據判定 `PASS`。
3. `handoff.md`（含失敗／受阻／未驗證分欄）與 Obsidian 駕駛艙已更新，且 `workspace_doctor.py` 無 `[阻擋]`。
