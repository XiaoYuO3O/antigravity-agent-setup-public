---
name: 16-ai-video
description: >-
  Pure-cloud AI short video production workflow powered by Google Flow (flow.google.com) via
  official chrome-devtools MCP and ffmpeg post-production. Covers channel-agnostic short drama/explainer
  scripting (1-3 min, 4s shots, <= 12 Chinese chars/shot), Google Flow character + @Voice creation,
  Nano Banana Pro keyframes (0 credits, locked x 1), Omni 1.2 Flash / Veo 3.1 - Lite video generation,
  16:9 and 9:16 ffmpeg assembly with macOS/Windows/Linux Chinese subtitles, independent rubric-grader
  review via references/video-rubric.md, and YouTube/social upload packaging via scripts/check_pack.py.
  Use when the user asks to make an AI video, short drama, YouTube/Shorts clip, script/storyboard,
  or upload pack ("做影片", "AI 短片", "寫短劇劇本", "排鏡表", "Google Flow 拍片", "做上架包").
  Don't use for slide decks (use 15-slides), standalone images without video (use 12-draw), or
  full software engineering projects (use rdq).
---

# 純雲端 Google Flow AI 短片製片全流程（`16-ai-video`）

透過官方 `chrome-devtools` MCP 操作 `https://flow.google.com/` 完成角色定妝、首尾幀圖片、影片與原生聲音生成，並以純 `ffmpeg` 完成跨平台（macOS / Windows / Linux）`16:9` 橫式或 `9:16` 直式成片組裝、獨立驗收與上架交付包。**預設全面停用本機 ComfyUI 與本機 GPU 配音工具**。

## 觸發詞與邊界

- **適用觸發**：`做影片`、`AI 短片`、`寫短劇劇本`、`排鏡表`、`Google Flow 拍片`、`剪輯組裝`、`做上架包`
- **負向邊界**：
  - 製作簡報或講稿 → 使用 `15-slides`
  - 僅生成單張教材插圖或素材圖 → 使用 `12-draw`
  - 規劃大型軟體／網站系統架構 → 使用 `rdq`

---

## 0. 安全與點數紅線（必守）

1. **未獲得使用者明確授權扣點前，絕不點擊「核准」或「一律核准」**；送件前依 Flow 介面顯示的預估點數先回報使用者。
2. **遇 reCAPTCHA、帳號驗證或風控提示立刻停手**：由使用者於專用 Chrome 視窗親自完成，嚴禁任何繞過動作。
3. **循序低併發送件**：一次只送 1 張圖或 1 鏡影片，等生成完、檢查並下載歸檔後再送下一項。
4. **圖片與影片強制鎖定 `x 1`**：每次切換模式務必確認結果數量為 **`x 1`**（Flow 圖像模式預設常為 `x 2`），避免多扣點數。

---

## 1. 動工前快速對齊（Fast Align）

收到製片需求後，若條件已齊全則直接進入對應階段；若資訊尚缺，先用 **3 題極簡確認**（將推薦項放第一位）：
1. **片型與長度**：1–3 分鐘故事短劇 / 知識解說短片 / 教學實作短片
2. **畫面比例與平台**：`16:9` 橫式（YouTube 主頻道） / `9:16` 直式（Shorts / Reels）
3. **執行範圍**：從頭做到成片＋上架包 / 只做劇本與鏡表 / 已有素材直接剪輯組裝或做上架包

> **頻道與角色設定原則**：本技能不綁定特定頻道名稱、固定角色或專屬片尾。動工前先讀取專案內的角色設定檔或與使用者確認主角外觀與聲音氣質。

---

## 2. 四階段作業流程

### 階段一：編劇、鏡表與台詞預檢（詳見 `references/script-drama.md`）
1. 依目標片長與比例建立節拍表、場次或直接鏡表（推薦單鏡 **4 秒**，台詞控制於 **10–12 個中文字以內**）。
2. 確認「視覺先於台詞、因果鏈明確、反轉有前文線索」，並依比例規劃構圖（`9:16` 避開下方 UI 與右側按鈕；`16:9` 可用寬景敘事）。
3. 將分鏡輸出為 `shots.json` 並執行台詞長度檢查（建議優先使用專案 `.venv/bin/python`）：
   ```bash
   python scripts/flow_stage.py check-lines <shots.json>
   ```

### 階段二：Google Flow 雲端生圖、生片與歸檔（詳見 `references/flow-production.md`）
1. **環境註冊（首次）**：若尚未設定 `chrome-devtools` MCP，先執行 `scripts/install_chrome_devtools_mcp.py --dry-run` 檢查再寫入，並在專用 Chrome 設定檔開啟 `chrome://inspect/#remote-debugging` 登入 `https://flow.google.com/`。
2. **建立角色與固定語音（0 點）**：在 Flow 建立角色定妝照（建議 `Nano Banana Pro`，鎖定 `x 1`、暖色大光圈電影感）並綁定「選取語音 → 自訂風格」。
3. **生成首尾幀（0 點）**：切換至「圖片」模式（`16:9` 或 `9:16`、鎖 `x 1`）生成各鏡首幀／尾幀；若需上傳本地圖表或參考圖，先用 `scripts/flow_stage.py stage <本地圖片>` 複製到系統暫存目錄再上傳。
4. **依分鏡二擇一生成影片**：
   - **開口講話／固定旁白** → `Omni 1.2 Flash`「影片 → 素材」模式（掛載 `@角色`＋`@語音`）。
   - **純畫面控制／首尾轉場（無對話）** → 「影片 → 影格」模式（放開始／結束幀，寫明環境音且 `nobody speaks`）。
   - 送出後用 `schedule`（每次 30–45 秒，**禁止使用 shell sleep**）等待完成。
5. **串行下載與原子歸檔**：依序下載 MP4（`Omni 1.2 Flash` 可升 1080p；`Veo 3.1 - Lite` 原生 720p），並驗證視訊與音軌數（需有聲音者確認 `audio_streams >= 1` 且人工聽審）：
   ```bash
   python scripts/flow_stage.py collect --file <下載MP4路徑> --out <work_dir>/<shot_id>/flow_raw.mp4
   python scripts/flow_stage.py clean
   ```

### 階段三：純 `ffmpeg` 雙比例組裝與獨立驗收
1. 執行跨平台組裝腳本（自動偵測 macOS / Windows / Linux 繁中粗黑體、統一 24fps、−16 LUFS 響度正規化、燒錄字幕並輸出 `1080p` / `phone` 預覽 / `review_1fps.jpg`）：
   ```bash
   # 橫式 16:9（預設 1920x1080）
   python scripts/assemble_flow.py <shots.json> --work-dir <work_dir> --out-dir <out_dir> --aspect 16:9

   # 直式 9:16（Shorts / Reels 1080x1920，字幕自動避開底部 UI）
   python scripts/assemble_flow.py <shots.json> --work-dir <work_dir> --out-dir <out_dir> --aspect 9:16
   ```
2. **獨立唯讀驗收**：交付前不自評，委派 `rubric-grader` 對照 `references/video-rubric.md` 逐項檢核成片規格、`review_1fps.jpg` 連戲與字幕安全區。

### 階段四：上架交付包（詳見 `references/upload-pack.md`）
1. 在 `<片>/youtube/` 產出 3 張 Google Flow 封面候選（鎖 `x 1`）、10 個標題、≤300 字說明欄（含必填 AI 生成聲明）、15–20 個 SEO 關鍵字、標準 `.srt` 字幕與社群貼文草稿，整理進 `metadata.md`。
2. 執行程式化自查取得 Exit Code `0`，並由使用者目視確認檢查表列出的「要人看」項目：
   ```bash
   python scripts/check_pack.py <片>/youtube
   ```

---

## 3. 常見工具指令速查

| 用途 | 指令（macOS 建議使用專案 `.venv/bin/python`） |
|---|---|
| 檢查 4 秒鏡台詞字數 | `python scripts/flow_stage.py check-lines <shots.json>` |
| 中轉本地圖至暫存區 | `python scripts/flow_stage.py stage <image_path>` |
| 驗證並原子歸檔 MP4 | `python scripts/flow_stage.py collect --file <src.mp4> --out <shot_dir>/flow_raw.mp4` |
| 確認本機配音為暫停 | `python scripts/flow_stage.py dub`（應回傳 `[paused]`） |
| 組裝橫式 / 直式成片 | `python scripts/assemble_flow.py <shots.json> --work-dir <dir> --out-dir <out> --aspect 16:9\|9:16` |
| 檢查上架包完整性 | `python scripts/check_pack.py <片>/youtube` |
