---
name: 12-draw
description: >-
  在 AntiGravity 2 規劃與產生圖片（優先使用內建 Nano Banana 3 image-generator，觸頂或報錯時透過官方 Gemini Interactions API 依序自動降級至 Nano Banana 2.1 → Nano Banana Pro → Nano Banana 2 → Nano Banana 2 Lite；其他 Agent 依各自方式產圖），
  涵蓋教材插圖、無字簡報底圖、角色三視圖、Sprite Sheet 圖像素材與策略概念圖。
  當使用者說生圖、畫圖、教材插圖或視覺素材時使用。
  Don't use for technical architecture/workflow diagrams (use visual-explain),
  exact quantitative data charts (use Python matplotlib), or full slide decks (use 15-slides).
---

# 生圖工作流（`12-draw`｜Nano Banana 3 優先＋Interactions API 自動降級）

## 觸發詞與負向邊界
- **適用觸發**：`生圖`、`畫圖`、`產生一張圖`、`教材插圖`、`視覺素材`、`角色三視圖`、`無字底圖`
- **不適用情境（負向邊界）**：
  - 系統架構圖、前後對照圖、操作時序圖 → 使用 **`visual-explain`**（依其第四節呈現，不在對話貼 Mermaid）。
  - 精準座標折線圖、K 線量化圖、統計長條圖 → 使用 Python（`matplotlib`）程式繪圖。
  - 完整多頁簡報製作 → 使用 **`15-slides`**（本技能僅作為 `15-slides` 的底圖與圖示素材子步驟）。

---

## 生圖核心規範
1. **生圖引擎與自動降級階梯**：
   - **L0（AntiGravity 專屬首選，免金鑰）**：優先透過內建 `image-generator` 呼叫 **Nano Banana 3**（使用訂閱配額池，無需 API 金鑰），不走外部 OpenAI 或第三方付費生圖 API。
   - **L1–L5（觸頂／報錯自動降級，官方 Gemini Interactions API）**：當內建 `image-generator` 達上限、配額耗盡或實跑失敗時，改執行 `scripts/generate_image.py`（採用官方最新 `google-genai >= 3.8.0` **Interactions API `client.interactions.create()`**，禁用已棄用之 `client.models.generate_content`），依序往下降級：
     1. `gemini-nano-banana-3`（**Nano Banana 3**｜Paid tier only，支援 `1K`–`8K` 與 `v1beta` 透明底）
     2. `gemini-nano-banana-2.1`（**Nano Banana 2.1**｜高效率主力，內建 `image-generator` 觸頂後預設由此接棒）
     3. `gemini-3-pro-image`（**Nano Banana Pro**｜複雜構圖與排版推理）
     4. `gemini-3.1-flash-image`（**Nano Banana 2**｜前代高速高解析模型）
     5. `gemini-3.1-flash-lite-image`（**Nano Banana 2 Lite**｜極速低成本兜底）
     - ⛔ 排除 `gemini-2.5-flash-image`（2027-03-15 停用）與已下線之 `imagen-*`／`*-preview`。
   - **降級執行指令範例**（降級時自動清理不支援的 `8K`→`4K` 與 `v1beta` 欄位）：
     ```bash
     uv run --with "google-genai>=3.8.0" python <skill_dir>/scripts/generate_image.py \
       --start-model gemini-nano-banana-2.1 \
       --prompt "Clean minimalist illustration, no text, no watermark" \
       --aspect-ratio 16:9 --image-size 2K --output output/diagram.png --json
     ```
     （離線預覽階梯可加 `--dry-run --json`。）
   - **透明回報與停損鐵律**：每次發生降級**必須**於回覆明確標示「實際成功模型名稱」與「降級原因」（絕不靜默降級）；若環境未設 `GEMINI_API_KEY` 或 5 級皆達上限／報錯，立即停手回報已嘗試清單與失敗原因並詢問使用者。
   - **其他 Agent（Claude Code／Codex／OpenCode）**：若有 `GEMINI_API_KEY` 可選用同一支 `scripts/generate_image.py`，否則依各自支援方式（SVG／Python 繪圖或既有圖像工具）產圖。
2. **額度說明**：L0 走 AntiGravity 訂閱配額池；L1–L5 走環境變數 `GEMINI_API_KEY`（開發者 API 計費與速率上限相互獨立，遇 `429`/`402`/`403`/`404`/`503` 自動降級，遇 `401` 金鑰錯誤立即停止）。
3. **輸出路徑**：將產出圖片儲存至當前專案的 `output/`（或簡報素材 `assets/`）目錄，完成後回報可點擊之絕對檔案路徑。
4. **無字底圖鐵律（中文防亂碼）**：
   - 凡需搭配簡報或教材排版之背景圖、流程框、海報，Prompt 必須明確指定 **`no text, no watermark, no letters, clean negative space`**，重要中文標題與數值一律改由程式（`python-pptx` / HTML）或後製疊加。
   - 若僅需少量英文標籤，須控制在 1–3 個短詞內並於生成後目視確認無拼字錯誤。
5. **角色一致性（漫畫 / 繪本 / 教學情境）**：
   - 先產生「**角色三視圖參考表**」（Character turnaround / reference sheet）。
   - 後續逐格生圖時帶入該參考圖以維持外觀一致，同一場景登場角色 **≤ 5 位**。
6. **簡報圖示批次策略（搭配 `15-slides`）**：需要多枚同風格小圖示時，優先生成單張乾淨純白／純色背景之 2×2 或 3×3 Sprite Sheet，再以 Python `Pillow` 切割去背，兼顧風格一致與省額度。

---

## 生圖前規劃清單（30 秒對齊）
動手前先確認 5 件事（若使用者已提供則直接執行，不反覆追問）：
1. **用途與尺寸比例**：`16:9`（簡報／教學橫幅）、`1:1`（頭像／圖示／社群）、`9:16`（手機直式海報）或 `4:3`。
2. **視覺風格**：扁平插畫、溫潤日系水彩、低多邊形、3D 黏土、深色科技感、TradingView 深色介面等。
3. **主色與留白區**：是否需為左側／上方／中央保留低干擾留白區供文字排版。
4. **文字處理**：無字純圖（預設推薦）或少量英文標籤。
5. **一致性參考**：是否需沿用既有角色三視圖或既有風格參考圖。

---

## 收尾品管檢核（必做）
- [ ] 已確認圖片實際寫入 `output/`（或指定素材目錄）並回報絕對路徑與**實際使用的生圖模型**（若有降級須明確說明原因與嘗試歷程）。
- [ ] 已檢視生成結果：尺寸比例正確、無多餘亂碼文字／浮水印、無明顯肢體或教學幾何結構錯誤。
- [ ] 若為角色連載或簡報套圖，風格與主色調與前序素材一致；若不合規最多微調 Prompt 重試 2 次即回報使用者微調方向。
