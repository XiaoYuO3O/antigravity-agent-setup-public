# 需求規格卡模板（融合 RDQ × 五層工程）

> **硬限制：一個螢幕讀完（約 40 行內）**——超過就失去「掃一眼確認、推翻假設」的價值。
> **存檔位置（單一真理來源）**：專案內統一寫入 `specs/需求.md`（若專案尚未建立，先完整貼在對話中，待 `init-project` 時落盤）。

---

## 逐字模板（寫入 `specs/需求.md`）

```markdown
---
rdq_version: 2
task: <一句話任務，≤30 字>
domain: <workshop|slides|lesson|video|dev|general>
project_scale: <lightweight|full>   # lightweight=輕量專案 / full=完整八步＋五層工程
date: <YYYY-MM-DD>
status: draft                       # draft → confirmed（硬停點閘門，未 confirmed 不得動工）
telemetry:
  mode: <lite|full>
  rounds: <訪談輪數>
  questions: <總題數>
  q4_adopted: <Ⅳ 菜單採納條數>
  revisions: 0                      # 確認後每次修改 +1
downstream: <init-project | paper-research | 15-slides | self>
---

# RDQ 需求規格：<任務名>

## 一句話任務
<把整件事濃縮成一句，這句要能單獨看懂>

## 📐 專案規模與判定理由
- **規模級別**：`<輕量專案（lightweight） / 完整八步＋五層工程（full）>`（供 `init-project` 決定骨架深度）
- **判定理由**：<一句話說明為何選此級別>

## ✅ 已確認
- <需求>（Ⅰ）
- <技術取捨>（Ⅱ）
- <訪談挖出之事實>（Ⅲ）

## ❓ 假設（未確認，已採預設值，隨時可推翻）
- <假設項目> → 預設採 **<預設值>**

## ➕ 已採納（象限 Ⅳ 建議菜單）
- <已勾選的防護／建議>

## ❌ 排除項（Non-Goals — 明確不做）
- <未勾選的 Ⅳ 建議或第一版明確排除範圍，防下游自作主張加回>

## 📋 一段式需求規格（交棒下游唯一載體）
<一段可獨立看懂的完整散文，關鍵詞如人名、日期、數字、路徑、檔名一律用**粗體**標示，作為語音輸入同音錯字的最後一道目視安全網。不可出現「如上所述」「同前」。>

## ✔ 對應驗收條件
- 所有可判定 `PASS / FAIL` 之硬檢核與軟檢核條目，統一凍結於根目錄 `rubric.md`（禁用模糊形容詞）。
```

---

## 欄位規則摘要

1. **`status` 閘門**：`draft`（尚未確認，任何 Agent 讀到都必須停下不得動工）→ 使用者確認後改為 `confirmed` 才可執行或交棒。
2. **`project_scale` 閘門**：由 `rdq` 判定後交給 `init-project` 直接對應建立輕量或完整八步＋五層工程骨架。
3. **寫作要求**：繁體中文、關鍵詞粗體、沒問到的一律列在 `❓ 假設`（漏列比多列危險）、空段落可省略。
