---
name: 10-gemini
description: 安全設定 Gemini API 或 Google AI 服務，並依官方 Interactions API（google-genai >= 3.8.0）規範串接最新 Gemini / Nano Banana 模型與遷移舊版 generate_content。使用者說 Gemini API、Google AI Studio、API key 或遷移 Interactions API 時使用。
---

# Gemini API 安全設定與 Interactions API 規範（`10-gemini`）

## 負向邊界
- 純教材／圖解生圖且不需管理金鑰或寫應用程式碼 → 優先使用 **`12-draw`**（AntiGravity 內建 `image-generator` 免金鑰優先，觸頂才走 API 降級）。
- 雲端錄製短劇與分鏡製片 → 使用 **`16-ai-video`**。

---

## 一、金鑰與安全紅線
1. **先確認真的需要 API**：能用內建能力（如 AntiGravity `image-generator`）或現有登入就不索取金鑰。
2. **零硬編碼**：金鑰只放環境變數（`GEMINI_API_KEY`）或被 `.gitignore` 排除的 `.env`；絕不寫入程式碼、Repo、技能檔或對話輸出。
3. **最小測試**：驗證時只列出模型或執行單次最小請求，回報 HTTP 狀態碼與模型名稱，絕不印出金鑰內容。

---

## 二、官方 API 標準：一律採用 Interactions API（禁用舊版 `generate_content`）
- **現行 SDK**：Python `google-genai >= 3.8.0`／JavaScript `@google/genai >= 3.8.0`（嚴禁使用已棄用之 `google-generativeai`／`@google/generative-ai`）。
- **端點與版本**：核心功能使用預設 `v1` Interactions API；進階功能（Managed Agents、Decisions API、Live Interactions、Nano Banana 3 `transparent`/`8K`/`image/png`/`upscale`/`svg_layering`）才透過 `http_options={"api_version": "v1beta"}` 啟用 `v1beta`。

| 項目 | ❌ 舊版（勿再新寫） | ✅ 官方現行（Interactions API） |
| :--- | :--- | :--- |
| **SDK 套件** | `google-generativeai` / `1.x generate_content` | `google-genai >= 3.8.0` / `@google/genai >= 3.8.0` |
| **呼叫方式** | `client.models.generate_content()` | `client.interactions.create()` |
| **取回文字 / 圖片** | `response.text` / `candidates[0]...` | `interaction.output_text` / `interaction.output_image` / `interaction.steps` |
| **多輪對話** | 手動維護歷史陣列或 `chats.create()` | `previous_interaction_id=interaction.id` |
| **串流** | `generate_content_stream()` | `stream=True` + 處理 `step.delta` 事件 |
| **設定結構** | `types.GenerateContentConfig(...)` | 直接傳遞頂層 `response_format` 與 `generation_config` dict |

```python
from google import genai

client = genai.Client()  # 自動讀取環境變數 GEMINI_API_KEY
interaction = client.interactions.create(
    model="gemini-4-hydrogen",
    input="用兩句話確認 Interactions API 連線正常。",
)
print(interaction.output_text)
```

---

## 三、現行模型對照（禁用已棄用 `gemini-1.5-*` / `2.0-*` / `2.5-*` / `imagen-*` / `veo-*`）
- **文字／推理／程式**：`gemini-4-carbon`（深度推理）、`gemini-4-neon`（高智能快速完賽）、`gemini-4-hydrogen`（預設通用主力）、`gemini-3.5-flash-lite`（高吞吐低成本）。
- **生圖與編修（降級階梯見 `12-draw`）**：`gemini-nano-banana-3`（Paid tier、`1K`–`8K`、透明去背）→ `gemini-nano-banana-2.1`（高效率主力）→ `gemini-3-pro-image`（Pro 排版推理）→ `gemini-3.1-flash-image`（NB2）→ `gemini-3.1-flash-lite-image`（極速兜底）。
- **影音與語音**：`gemini-omni-1.2-flash`（影片生成／編修）、`gemini-3.8-flash-tts`（語音合成）、`gemini-3.5-transcribe`（語音轉文字）。

## 收尾檢核
- [ ] 已確認未將 `GEMINI_API_KEY` 硬編碼或納入 Git 追蹤。
- [ ] 新寫或遷移後之程式皆採用 `google-genai >= 3.8.0` + `client.interactions.create()`，無殘留 `generate_content` 或已停用舊模型。
