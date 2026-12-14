---
name: 08-firebase
description: >-
  在 AntiGravity 2 安全連接、建置與管理 Firebase（Cloud Firestore、Firebase Hosting、
  Auth、Firebase CLI 與 Firebase MCP），專為開發者個人小工具、Web 儀表板與遊戲輔助網頁
  （如 MC 伺服器狀態頁／排行榜）設計，結合五層工程硬門禁（專案防呆、Security Rules 驗證、
  免費額度保護、零私鑰外洩與修復上限），並內建「上雲決策」流程：把訓練／實驗／評估等
  程式產出的紀錄放上 Firebase 前，先唯讀盤點、實跑估算寫入數、以圖片示意 A 只傳彙總／
  C 彙總＋有上限樣本／B 逐筆三級，再讓使用者決定上傳分級、共用或新開專案與呈現方式。
  當使用者提到 Firebase、Firestore、Hosting、Firebase CLI、小工具雲端後端，
  或要把訓練過程／實驗結果上雲可視化時使用。
  Don't use for local-only tools or MC mod internal data (use local JSON/SQLite),
  or complex relational SQL databases (use 07-supabase).
---

# 連接與安全使用 Firebase（`08-firebase`｜開發者小工具專用版）

> **核心定位（對標五層工程 Prompt → Context → Harness → Loop）**：
> 專為個人小工具、Web 儀表板、MC 輔助網頁（如伺服器狀態／白名單／排行榜）打造免維運雲端後端（Firestore + Hosting + Auth）。**完成與否由 Rules 驗證與正式回讀決定，絕不口頭宣稱部署成功。**
> 凡是要「把程式產出的紀錄上 Firebase 給人看」（訓練過程、實驗結果、評估報表、批次結果），**先走階段 0 上雲決策**，使用者選定分級與專案後才進入階段 1–4。

## 觸發詞與負向邊界（Prompt 邊界）
- **適用觸發**：`Firebase`、`Firestore`、`Firebase Hosting`、`Firebase CLI`、`Firebase MCP`、`小工具雲端後端`、`即時排行榜`、`上 Firebase`、`訓練紀錄可視化`、`實驗結果上雲`、`可視的資料庫`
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
5. **盤點不憑單一欄位下結論**：`firebase_get_environment` 顯示 `Active Project: <NONE>` 只代表目前目錄沒綁專案，**必須再跑 `firebase_list_projects`** 才能說帳號有沒有專案；方案查不到（`Billing Enabled: N/A`）且使用者只有一般 Google 帳號時，一律以 **Spark** 額度估算。
6. **私密資料不上雲、共用專案不越界**：使用者自己的真實紀錄、學生資料等私密資料只留本機；上雲只限彙總數字與模擬／條款許可的公開資料樣本，使用者一律重新編號。放進與其他 App 共用的專案時，只能用獨立集合與新建的 Hosting 網站，**不得改既有安全規則、不得部署到既有網站**。專案若有「資料只留本機」紅線或凍結的 `rubric.md`，先走 **`rdq` 修訂**（`revisions` +1）再動工。

---

## 標準作業流程（階段 0 ＋ 四階段）

### 階段 0：上雲決策（要把程式產出的紀錄上 Firebase 時必走，其餘情境略過）
> 細節、估算表、畫圖指令、資料模型與驗收範本見 `references/cloud-upload-decision.md`（需要時才載入）。
1. **唯讀盤點**：登入帳號、帳號底下所有專案、付費方案、既有 Hosting 網站屬於哪個 App、既有安全規則（讀不到就記入 🧪 未驗證）。
2. **實跑估算寫入數**：先跑一次真實流程拿到實際筆數，算出 A（只傳彙總）、C（彙總＋有上限樣本，例如最多 200 題錯題）、B（逐筆）三級的每次寫入數與 Spark 每天可跑次數；不憑空編數字。
3. **用圖片給使用者看**：產出「上傳分級比較」「Firestore 主控台示意」「圖表頁示意」三張圖，**先用讀圖工具（Claude Code `Read`／AntiGravity `read_file`）確認字與數字無切斷或亂碼再送出**（不要只給 Mermaid，遠端與手機常不渲染）。**AntiGravity 專屬**可用內建 Google 生圖模型 **Nano Banana 3**（`image-generator`，達上限時依 `12-draw` Interactions API 階梯自動降級至 `Nano Banana 2.1 → Pro → 2 → 2 Lite`）製作圖形；Claude Code 與其他無 Nano Banana 3 的 Agent 畫直式 SVG 轉 2x PNG 並以對應方式傳送（Claude Code 用 `SendUserFile`，其餘附檔案路徑）。
4. **一次問完四個決定**（互動提問工具：Claude Code `AskUserQuestion`／AntiGravity `ask_question`）：上傳分級、共用或新開專案、呈現方式（只看主控台／靜態圖表頁／要登入的圖表頁）、加選防護（寫入額度保護、本機先存再上傳、先修完既有缺陷）；回答含糊（例如「A、C」）時再追問一次是哪一種用法。
5. **寫回規格**：有 `specs/需求.md` 的專案走 `rdq` 修訂並新增驗收條目（範本見參考檔第 6 節）；使用者確認 `status: confirmed` 前不建專案、不裝套件、不寫入。
6. **預設架構**（使用者沒指定時）：`firebase-admin` 寫入、金鑰由使用者自行產生並放 repo 外、上傳程式隔離在單一模組、先存本機 JSON 再上傳並讀回比對、圖表頁用靜態快照且 `firestore.rules` 全部拒絕。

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
- [ ] （有走階段 0 時）上傳分級、專案歸屬、呈現方式已由使用者選定並寫進 `specs/需求.md`／`rubric.md`；示意圖數字取自實跑；私密資料零上傳、使用者已重新編號；共用專案的既有規則與網站未被改動。
