---
name: 12-draw
description: 在 AntiGravity 2 規劃與產生圖片。使用者說生圖、畫圖、教材插圖或視覺素材時使用。
---

# 生圖工作流（Adapter：Google Antigravity 內建 Nano Banana 2.1）

## 生圖規範
- **生圖方式**：一律使用 **內建 Nano Banana 2.1**（由 Agent 內建 `image-generator` 生圖工具直接呼叫），**無需 API 金鑰**，不走外部 OpenAI / 第三方 API 路線。
- **額度說明**：使用使用者訂閱的生圖配額池（與 Gemini App 每日額度、開發者 API 皆獨立）。
- **指令與輸出對應**：當任務要求「產生一張圖：<描述>」時，由 Agent 內建生圖工具產出，並將圖片儲存至專案的 `output/` 目錄下，回報絕對檔案位置。
- **角色一致性（漫畫 / 繪本）**：
  1. 先產生「**角色三視圖參考表**」（Character turnaround / reference sheet）。
  2. 後續逐格生圖時帶入該參考圖以維持角色外觀一致。
  3. 同一場景內登場角色數量 **≤ 5**。

## 規劃與品管檢查
- 生圖前先確認：用途、尺寸比例、風格、色彩與文字是否後製。
- 圖中若有大量或重要中文文字，建議留白改用後製，避免生圖模型文字錯漏。
- 生成後檢查：尺寸、錯字、人物一致性與數學/教學圖形正確性。

## Skill / Workflow 位置與全域升級流程
- **工作區位置**：`<project>/.agents/skills/12-draw/SKILL.md`（以及 `<project>/.agents/workflows/<name>.md`）
- **全域位置**：`~/.agents/skills/12-draw/SKILL.md`（AntiGravity 2）
- **全域升級流程**：先建立/更新工作區 skill → 測試生圖流程 → 詢問使用者 → 確認後再複製到 `~/.agents/skills/`。
