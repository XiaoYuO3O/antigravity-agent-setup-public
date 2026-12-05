---
name: 08-firebase
description: >-
  在 AntiGravity 2 安全連接、建置與管理 Firebase（Cloud Firestore、Firebase Hosting、
  Auth、Firebase CLI 與 Firebase MCP），專為開發者個人小工具、Web 儀表板與遊戲輔助網頁
  （如 MC 伺服器狀態頁／排行榜）設計，結合五層工程硬門禁（專案防呆、Security Rules 驗證、
  免費額度保護、零私鑰外洩與修復上限）。當使用者提到 Firebase、Firestore、Hosting、
  Firebase CLI 或小工具雲端後端時使用。
  Don't use for local-only tools or MC mod internal data (use local JSON/SQLite),
  or complex relational SQL databases (use 07-supabase).
---

# 連接與安全使用 Firebase（`08-firebase`｜開發者小工具專用版）

> **核心定位（對標五層工程 Prompt → Context → Harness → Loop）**：
> 專為個人小工具、Web 儀表板、MC 輔助網頁（如伺服器狀態／白名單／排行榜）打造免維運雲端後端（Firestore + Hosting + Auth）。**完成與否由 Rules 驗證與正式回讀決定，絕不口頭宣稱部署成功。**

## 觸發詞與負向邊界（Prompt 邊界）
- **適用觸發**：`Firebase`、`Firestore`、`Firebase Hosting`、`Firebase CLI`、`Firebase MCP`、`小工具雲端後端`、`即時排行榜`
- **不適用情境（負向邊界）**：
  - 純本機小工具或 MC 模組內部存檔資料 → 用本機 JSON / SQLite 即可，不必上雲增加延遲與維護成本。
  - 需要複雜關聯式 SQL JOIN／交易查詢 → 使用 **`07-supabase`**。
  - 若專案屬於含未成年／課堂學生之互動網頁 → 另依全域規則啟用「班級＋座號去識別化」審查。

---

## 五層工程硬門禁（Harness 不可違背紅線）
1. **專案隔離防呆（禁擅自切換或新建正式專案）**：動手前必先唯讀列出可用專案（`firebase projects:list` 或 `firebase_list_projects`），**由使用者明確指定 Project ID** 後才綁定 `.firebaserc`。
2. **Security Rules 必經程式化驗證**：修改 `firestore.rules` 後，必先執行 `firebase_validate_security_rules`（或本機 Emulator 測試）；**嚴禁以永久 `allow read, write: if true;` 裸奔上線**（避免公開網頁被惡意腳本刷爆免費額度）。
3. **Spark 免費方案防超支紅線**：
   - 查詢集合預設加 `limit()`（例如 `limit(50)`），禁止無上限全表監聽或迴圈重複讀取。
   - 首次建置時關閉不必要的付費／追蹤項（**不啟用 Gemini in Firebase、不啟用 Google Analytics**），Firestore 選 **Standard 版＋台灣區（`asia-east1`）**。
4. **機密與不可逆部署確認**：Service Account 私鑰（Firebase 控制台預設檔名 `*-firebase-adminsdk-*.json`，以及 `*service*account*.json`）、`.env` 絕不進入 Git（部署前先確認 `.gitignore` 已含這兩組樣式，並以 `git ls-files | grep -iE 'adminsdk|service.?account'` 驗證輸出為空）；寫入正式資料、改 Rules 或 `firebase deploy` 前必摘要影響範圍並取得使用者確認。

---

## 標準作業流程（四階段）

### 階段 1：唯讀盤點環境與鎖定目標專案（Context 精簡）
1. 唯讀檢查 `firebase --version`、登入狀態（`firebase_get_environment` / `firebase login:list`）與專案清單。
2. 讀取專案內既有 `firebase.json`、`.firebaserc`、`firestore.rules`（只讀設定檔，不盲掃無關目錄）。
3. 若尚未登入，請使用者於可見終端親自執行 `firebase login`（不背景重複嘗試、不索取帳密）。

### 階段 2：首次建置最小設定（僅新專案需要）
若需新建 Firebase 專案，引導於 Console 完成最小開通：
1. 建立專案 → 關閉 Gemini in Firebase 與 Google Analytics。
2. 啟用 Cloud Firestore → 選 **Standard**、區域選 **台灣（`asia-east1`）**、以正常模式啟動。
3. 以唯讀 `firebase_list_projects` 驗證 CLI / MCP 已能讀到該 Project ID。

### 階段 3：Rules 驗證與本地／Dry-run 測試（Harness 門禁）
1. 檢查前端／工具查詢是否皆帶 `limit()` 與最小權限設計（公開讀、驗證寫，或僅限指定集合）。
2. 執行 `firebase_validate_security_rules` 驗證 `firestore.rules` 語法與權限邏輯；有設定 Emulator 時優先於本機測試。
3. **Loop 修復護欄**：若 Rules 驗證或部署報錯，最多執行 **3 輪**「讀錯誤 → 單步修正 → 重驗」；連續 **2 輪**出現相同錯誤立即停止，將具體錯誤與受阻點交回使用者決策，避免盲目重試。

### 階段 4：確認後部署與回讀驗證
1. 向使用者摘要 **目標 Project ID、部署項目（Hosting / Firestore Rules）與影響範圍**，取得明確確認後才執行 `firebase deploy`。
2. 部署後以唯讀回讀正式 Hosting URL、規則版本或 `firestore_list_collections` 確認實際生效。

---

## 收尾檢核（必做）
- [ ] 目標 Project ID 已經使用者明確確認，未誤動其他正式專案。
- [ ] `firestore.rules` 已通過程式化驗證（無永久 `if true` 裸奔），且查詢皆含 `limit()` 防免費額度爆表。
- [ ] 已核對 `.gitignore` 與 `git status`，確認無 Service Account 私鑰或 `.env` 被追蹤。
- [ ] 部署後已完成實際回讀驗證（非口頭宣稱完成）。
