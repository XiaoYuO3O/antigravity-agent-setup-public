# 視覺風格與配色預設集（`15-slides`）

`scripts/build_pptx.py` 內建四套經高對比可讀性調校的配色主題，亦可於 `deck.json` 頂層透過 `"colors": {...}` 覆寫任一色碼。

---

## 1. `sensebar-dark`（教學投影預設｜高對比認知科學深色風）
最適合投影教學、研習簡報與深色護眼簡報：
- **背景底色**：`#0F172A`（深炭藍黑）｜**卡片底色**：`#1E293B`（邊框 `#334155`）
- **主文字色**：`#F8FAFC`｜**次要文字**：`#94A3B8`
- **橘色關鍵字（`**文字**`）**：`#FB923C`｜**黃色重點字（`==文字==`）**：`#FACC15`

---

## 2. `clean-light`（明亮簡約教育／講義風）
最適合日間教室、課程說明與需列印之講義型簡報：
- **背景底色**：`#F8FAFC`（柔和米白灰）｜**卡片底色**：`#FFFFFF`（邊框 `#CBD5E1`）
- **主文字色**：`#0F172A`｜**次要文字**：`#475569`
- **橘色關鍵字（`**文字**`）**：`#EA580C`｜**海藍重點（`==文字==`）**：`#0284C7`

---

## 3. `exec-report`（進度／實驗匯報專用｜極簡商務白話風）
最適合實驗對比、研究報告、專案週會（清爽無背景干擾、語意色明確）：
- **背景底色**：`#FFFFFF`（純淨白）｜**卡片底色**：`#F8FAFC`（邊框 `#E2E8F0`）
- **主文字色**：`#0F172A`（深石板黑）｜**次要文字**：`#475569`
- **強調色（`**文字**`）**：`#1E3A8A`（穩重深海藍）｜**高亮（`==文字==`）**：`#EA580C`（暖橘重點）
- **語意狀態色**：通過綠 `#15803D`（`[PASS]...[/PASS]`）、未達紅 `#B91C1C`（`[FAIL]...[/FAIL]`）、提醒橘 `#C2410C`（`[WARN]...[/WARN]`）
- **表頭與基準列**：深藍表頭 `#1E3A8A`、偶數列 `#F8FAFC`、基準／強調列 `#EFF6FF`

---

## 4. `ocean-tech`（科技與 AI 主題演講風）
最適合 AI 工具介紹、專題成果展示與公開分享：
- **背景底色**：`#0B132B`（深海午夜藍）｜**卡片底色**：`#1C2541`（邊框 `#3A506B`）
- **主文字色**：`#F1F5F9`｜**次要文字**：`#93C5FD`
- **霓虹青藍（`**文字**`）**：`#38BDF8`｜**琥珀金（`==文字==`）**：`#FBBF24`

---

## 生圖 Prompt 搭配建議（搭配 `12-draw`）
> [!NOTE]
> 僅在「教學型簡報（`sensebar-dark` / `clean-light` / `ocean-tech`）」使用生圖；`exec-report` 匯報型簡報預設不加背景圖與裝飾圖標。

- **深色背景底圖**：
  `Minimalist dark slate navy abstract geometric background, subtle glowing warm amber gradient at edges, 16:9 widescreen, clean dark center area for text overlay, no text, no words, no letters, no watermark`
- **淺色背景底圖**：
  `Clean minimalist off-white paper texture background with soft pastel blue and warm orange organic shapes at corners, generous blank center space, 16:9, no text, no words, no letters`
- **圖標總表（2x3 格線）**：
  `6 flat vector minimalist education and AI icons arranged cleanly in a 2x3 grid on solid pure white #FFFFFF background, consistent line weight, modern teal and orange palette, generous whitespace around each icon, no text, no labels`
