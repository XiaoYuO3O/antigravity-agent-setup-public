# 上雲決策流程細節（`08-firebase` 階段 0 參考檔）

> 來源：2026-12-10 `ai-learn`（habit-engine）把訓練紀錄上 Firebase 的實際討論。凡是「把程式產出的紀錄（訓練、實驗、評估、批次結果）放上 Firebase 給人看」都照這份走。
> 用法：階段 0 需要時才載入本檔；數字以官方文件為準，動手前用 `developerknowledge_search_documents` 再查一次額度。

---

## 1. 唯讀盤點（不憑單一欄位下結論）

| 要查的事 | 指令／工具 | 常見誤判 |
| :--- | :--- | :--- |
| 登入帳號 | `firebase_get_environment` | — |
| 帳號底下有哪些專案 | `firebase_list_projects` | `Active Project: <NONE>` 只代表目前目錄沒綁專案，**不代表帳號沒有專案** |
| 付費方案 | 問使用者；CLI 常顯示 `Billing Enabled: N/A` | 使用者只有一般 Google 帳號、沒綁信用卡 → 以 **Spark 免費方案**估算 |
| 既有 Hosting 網站屬於誰 | `firebase_get_project`、`firebase_list_apps` | 共用專案裡的網站可能屬於其他 App，**一律不可覆蓋** |
| 既有安全規則 | `firebase_get_security_rules`（要先有作用中專案） | 讀不到就寫進 🧪 未驗證，不要猜 |

Spark 方案 Firestore 每日額度（2026-12 查證，**每個專案各自計算**）：儲存 **1 GiB**、讀取 **50,000** 次／天、寫入 **20,000** 次／天、刪除 **20,000** 次／天、網路流出 **10 GiB**／月。共用專案時，這些額度要和專案裡其他 App 分著用。

---

## 2. 上傳分級：先用實際資料量算寫入數

先跑一次真實流程（或用模擬資料實跑），拿到真實筆數再估，不憑空編數字。

| 分級 | 上傳什麼 | 每次寫入（ai-learn 實例） | Spark 每天可跑 | 隱私 |
| :--- | :--- | :--- | :--- | :--- |
| **A 只傳彙總** | 1 份執行文件（設定、切分筆數、成績、基準線）＋調參紀錄＋每位使用者分數 | 約 **320** 筆 | 約 **60** 次 | 不含逐筆資料 |
| **C 彙總＋樣本** | A ＋**有上限**的樣本（例如最多 **200** 題錯題） | 約 **520** 筆 | 約 **38** 次 | 樣本只限模擬／公開資料 |
| **B 逐筆** | A ＋每一筆原始事件 | 約 **12 萬**筆；首次另傳 60 萬筆要 **30 天** | 每次約 **6 天** | 私密資料一律不可 |

- 估算公式：`每次寫入 ≈ 1 + 調參組數 + 使用者數 + 樣本數`；`每天可跑次數 ≈ 20,000 ÷ 每次寫入`（再扣掉同專案其他 App 的用量）。
- 私密資料（使用者自己的真實紀錄、學生資料）三種分級都**只留本機**；樣本與逐筆只允許模擬或條款許可的公開資料集。

---

## 3. 給使用者看圖（不要只給 Mermaid）

遠端（Remote Control）或手機介面常常不渲染 Mermaid，一律產出圖片檔傳給使用者：

- **AntiGravity（專屬）**：優先運用內建 Google 生圖模型 **Nano Banana 3**（`image-generator`，達上限時依 `12-draw` Interactions API 階梯自動降級至 `Nano Banana 2.1 → Pro → 2 → 2 Lite`）製作以下三張示意圖存至 `outputs/`（須在 `.gitignore` 內），生成後必用 `read_file` 逐張確認實跑數字與中文標籤無亂碼／錯字，再呈現給使用者（若需精準排版亦可走下方 SVG→2x PNG 方案）。
- **Claude Code／其他 Agent（無 Nano Banana 3）**：依以下 SVG 轉 2x PNG 步驟產出。

1. 畫三張直式 SVG（寬 **760**、字級 ≥ **17px**），放專案 `outputs/`（必須在 `.gitignore` 內）：
   - **上傳分級比較**：A／C／B 三欄，各列每次寫入、每天可跑次數、隱私判定。
   - **Firestore 主控台示意**：集合 → 文件 → 欄位 → 子集合，欄位值用實跑數字。
   - **圖表頁示意**：指標卡、引擎 vs 基準線長條圖、每位使用者分數、調參表、樣本清單、歷次紀錄。
2. 轉 PNG（2 倍解析度）：
   - Windows：`"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 --window-size=760,<高> --screenshot=<輸出.png> file:///<檔案.svg>`
   - macOS：把執行檔換成 `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"`，其餘參數相同。
3. 先自己用讀圖工具（Claude Code `Read`／AntiGravity `read_file`）看過圖片（字有沒有被切掉、縮排有沒有跑掉、數字是否正確），再交付使用者（Claude Code 用 `SendUserFile`；AntiGravity 透過 Artifact 或路徑呈現）。
4. 實跑時若發現資料本身的問題（例如模擬資料太規律，12 組參數分數全部相同），照實畫進圖裡並記入 `handoff.md`。

---

## 4. 一次問完的四個決定（互動提問工具：`AskUserQuestion`／`ask_question`，每題自帶背景）

| 題目 | 選項 | 不問會怎樣 |
| :--- | :--- | :--- |
| 上傳哪一級？ | A ／ 每次都 C ／ 預設 A、需要時開 C | 使用者回「A、C」這種複選時要再問清楚是哪一種 |
| 放哪個專案？ | 既有專案另開集合（共用額度與規則）／ 新開專案（額度、規則獨立） | 共用專案改錯規則或部署錯網站，會弄壞別的 App |
| 怎麼看？ | 只看主控台 ／ 靜態圖表頁、有網址就能看 ／ 圖表頁要登入 | 要登入就得做 Auth 與安全規則，約多半天 |
| 加選防護（複選） | 寫入額度保護 ／ 本機先存一份再上傳 ／ 先修完既有缺陷再上雲 ／ 先這樣，直接開始 | 沒勾的寫進 `❌ 排除項`，下游不得自行加回 |

專案若有 `specs/需求.md` 與凍結的 `rubric.md`（尤其有「資料只留本機」紅線），答案要走 **`rdq` 修訂**：`status` 改 `draft`、`revisions` +1、新增驗收條目，使用者確認後才動工。

---

## 5. 預設架構（使用者沒指定時）

- **寫入端**：Python `firebase-admin`（Node 專案用 Admin SDK）。服務帳戶金鑰由**使用者在主控台自行產生**，放在 repo 外，路徑用環境變數指定；Agent 不代為產生、不貼進對話。
- **網路程式隔離**：上傳程式集中在單一模組（例如 `<套件>/publish/`），隱私檢查腳本限制只有該模組可以 import `firebase_admin`、`google.cloud`；核心與本機儲存層不得 import 任何網路函式庫。
- **上傳順序**：① 結果先寫本機 JSON（`outputs/runs/`，不進 Git）→ ② 資料集標記白名單檢查（不在白名單寫入 0 筆）→ ③ 估算寫入筆數，超過上限（例如 **1,000**）寫入 0 筆並報錯 → ④ 批次寫入 → ⑤ 唯讀讀回，與本機 JSON 比對。
- **去識別化**：雲端與網頁上的使用者一律重新編號（例如 `u001`），不放資料集原始 ID；教學 App 另守「只收班級＋座號」。
- **圖表頁**：**靜態快照**，部署時把彙總資料打包進頁面；新專案的 `firestore.rules` 維持全部拒絕（`allow read, write: if false;`），網頁不直接讀資料庫。要即時更新或要登入時，才改規則並走階段 3 驗證。
- **共用專案時**：獨立集合（例如 `<專案名>Runs`）、另建 Hosting 網站（`firebase hosting:sites:create <新網站 ID>`），不改既有規則、不部署到既有網站。

### Firestore 資料模型範本

```text
<專案名>Runs/{日期_資料集_種子}          ← 每次訓練一份文件
  dataset, seed, split, status
  config   {參數…}
  counts   {users, events, train, val, test}
  test     {acc1, acc3, mrr3, …}
  baseline {acc1, acc3, mrr3}
  trials/{參數組代號}    ← 驗證集上試過的每組參數
  users/{u001…}          ← 每位使用者的分數（只有代號）
  mistakes/{001…}        ← 有上限的樣本（C 才有）
```

---

## 6. 可直接改寫的驗收條目範本（放進專案 `rubric.md`）

1. **上傳內容、筆數與白名單**：`python3 -m pytest -q tests/test_publish.py` → Exit Code `0`（不連網，以假的寫入端測試）。規則：本機 JSON 先寫入才呼叫寫入端；單次超過上限時寫入 **0** 筆並報錯；樣本 ≤ 上限；資料集不在白名單時寫入 **0** 筆並報錯；使用者代號全部符合 `u\d{3}`；沒有逐筆事件集合。
2. **金鑰與網路程式邊界**：`python3 scripts/check_privacy.py` → Exit Code `0`。規則：`firebase_admin`、`google.cloud` 只在上傳模組內 import；`git ls-files` 不列出 `outputs/` 底下的檔案，也不列出內容含 `"private_key"` 或檔名含 `adminsdk`、`service_account` 的檔案。
3. **讀得回來、只寫在指定專案**：`python3 scripts/publish_run.py --verify latest` → Exit Code `0`。規則：讀回的欄位與子集合筆數和本機 JSON 相同；`.firebaserc` 與上傳目標的專案 ID 不是共用專案的 ID（若選新開專案）；`firestore.rules` 為全部拒絕。
4. **（軟檢核）圖表頁數字與本機紀錄相同**：部署後整頁截圖＋本機 JSON，由 `rubric-grader` 逐項比對到小數第 3 位，且頁面上沒有原始使用者 ID。

---

## 7. 需要使用者動手或明確同意的動作（不可代做）

建立新專案、建立 Firestore 資料庫、產生服務帳戶金鑰、安裝 `firebase-admin` 等套件、建立 Hosting 網站、`firebase deploy`、修改安全規則、對正式專案寫入資料。每一項都先摘要「目標專案 ID、會動到什麼、能不能復原」，取得同意後才做。
