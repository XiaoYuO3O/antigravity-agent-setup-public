---
name: 17-media-transcribe
description: >-
  Local offline video and audio transcription skill powered by faster-whisper (RTX CUDA or CPU
  fallback), OpenCC s2twp Traditional Chinese conversion, and ffmpeg. Processes single files
  (including 1-3h recordings) or whole folders with resume-safe skip logic to produce both
  timestamped .srt subtitles and Agent-friendly .md transcripts without modifying source media,
  plus optional soft/hard subtitle embedding and optional Groq API fallback.
  Use when the user asks to transcribe video/audio, generate subtitles or transcripts for an Agent
  to scan, batch-process recordings, or burn/mux subtitles ("轉字幕", "產生字幕", "配字幕",
  "上字幕", "影音轉逐字稿", "影片轉文字", "讓 agent 掃影片", "音檔轉文字", "batch transcribe").
  Don't use for AI short video generation (use 16-ai-video), slide decks (use 15-slides), or
  fetching existing YouTube captions directly (use yt-dlp).
---

# 本機離線影音轉字幕與逐字稿（`17-media-transcribe`）

> **核心目標**：在個人電腦離線（優先 NVIDIA CUDA，無獨顯可自動降級 CPU 或選用 Groq API）將單支影音檔（含 1–3 小時長檔）或整個資料夾，轉為繁體中文 **`.srt` 字幕**與 **`.md` 逐字稿**（供 AI Agent 高效掃描），嚴格不覆蓋原檔，並支援按需壓入軟／硬字幕與可選的第二階段 Agent 清字校對。

## 觸發詞與負向邊界

- **適用觸發**：`轉字幕`、`產生字幕`、`配字幕`、`上字幕`、`影音轉逐字稿`、`影片轉文字`、`讓 agent 掃影片`、`音檔轉文字`、`batch transcribe`
- **負向邊界（不適用情境）**：
  - 生成 AI 短片、寫短劇劇本、Google Flow 製片 → 使用 `16-ai-video`
  - 製作簡報或講稿 → 使用 `15-slides`
  - 下載已有字幕的 YouTube 公開影片字幕 → 優先直接用 `yt-dlp`

---

## 1. 首次建置本機隔離環境（不進專案 Git、不進雲端）

透過 `uv` 在本機使用者目錄（Windows：`%LOCALAPPDATA%\media-transcribe-venv`；macOS/Linux：`~/.local/share/media-transcribe-venv`）建立隔離環境；程式會自動偵測 NVIDIA GPU 並安裝 `faster-whisper`、`opencc-python-reimplemented` 與 CUDA 12 依賴：

```powershell
python "$env:USERPROFILE\.gemini\config\skills\17-media-transcribe\scripts\setup_env.py"
```

macOS / Linux 或純 CPU 電腦亦直接執行同一支腳本（會自動改裝 CPU 版），或強制指定 `--mode cpu`：

```sh
python3 ~/.gemini/config/skills/17-media-transcribe/scripts/setup_env.py --mode cpu
```

> 需求條件：系統已安裝 `uv` 與 `ffmpeg` / `ffprobe`。模型權重由 `faster-whisper` 自動下載至本機 HuggingFace 快取，嚴禁複製進專案 Git Repo。

---

## 2. 常用執行指令

統一透過 `scripts/run.py` 呼叫（會自動啟動上述隔離 venv）：

```powershell
# 1) 單檔轉錄（預設：large-v3-turbo、自動 CUDA/CPU、zh + OpenCC s2twp，只出 .srt 與 .md，不動原檔）
python "$env:USERPROFILE\.gemini\config\skills\17-media-transcribe\scripts\run.py" "D:\videos\lesson01.mp4"

# 2) 整批資料夾掃描（加 --recursive 含子目錄；同名 .srt 與 .md 已存在會自動跳過，支援斷點續跑）
python "$env:USERPROFILE\.gemini\config\skills\17-media-transcribe\scripts\run.py" "D:\videos\course" --recursive

# 3) 強制覆寫重跑
python "$env:USERPROFILE\.gemini\config\skills\17-media-transcribe\scripts\run.py" "D:\videos\lesson01.mp4" --overwrite

# 4) 按需壓字幕進新影片（輸出 <stem>_sub_soft.mp4 或 _sub_hard.mp4，原檔保持不變）
python "$env:USERPROFILE\.gemini\config\skills\17-media-transcribe\scripts\run.py" "D:\videos\lesson01.mp4" --embed soft
python "$env:USERPROFILE\.gemini\config\skills\17-media-transcribe\scripts\run.py" "D:\videos\lesson01.mp4" --embed hard

# 5) 跨機降級備援：強制 CPU 或走 Groq API（需先設定環境變數 GROQ_API_KEY）
python "$env:USERPROFILE\.gemini\config\skills\17-media-transcribe\scripts\run.py" "D:\audio\meeting.mp3" --device cpu --model medium
python "$env:USERPROFILE\.gemini\config\skills\17-media-transcribe\scripts\run.py" "D:\audio\meeting.mp3" --backend groq
```

### 主要參數速查

| 參數 | 預設值 | 說明 |
| :--- | :--- | :--- |
| `input` | 必填 | 單一影音檔或資料夾路徑（支援 `.mp4/.mkv/.mov/.mp3/.wav/.m4a` 等） |
| `--out-dir` | 原檔目錄 | 指定統一輸出目錄 |
| `--recursive` | 關閉 | 資料夾模式下遞迴掃描子目錄（自動排除 `*_sub_soft.mp4` / `*_sub_hard.mp4`） |
| `--overwrite` | 關閉 | 強制重新轉錄並覆寫既有 `.srt` / `.md` / 配字幕影片 |
| `--backend` | `auto` | `auto` / `local`（本機 `faster-whisper`）或 `groq`（讀取 `GROQ_API_KEY`） |
| `--model` | `large-v3-turbo` | 可改 `medium`、`small`、`tiny`、`large-v3` 等 |
| `--lang` | `zh` | 語言代碼（如 `zh`、`en`、`ja`）或 `auto` |
| `--device` | `auto` | `auto`（偵測 CUDA 失敗自動降級 CPU）、`cuda`、`cpu` |
| `--no-opencc` | 關閉 | 停用 `OpenCC s2twp` 簡轉台灣繁體中文 |
| `--embed` | `none` | `none`（不動影片）、`soft`（無損軟字幕）、`hard`（燒錄硬字幕） |
| `--font` | `Microsoft JhengHei` | `--embed hard` 使用字型（macOS 預設 `PingFang TC`、Linux `Noto Sans CJK TC`） |

---

## 3. 輸出檔案規範（Agent 掃描專用）

每次轉錄完成會在目標目錄產出兩個 UTF-8 檔案，**嚴格不修改原始影音檔**：
1. **`<原檔名>.srt`**：標準時間軸字幕檔，可用於播放器外掛、YouTube 上傳或後續 `--embed` 壓入影片。
2. **`<原檔名>.md`**：專為 AI Agent 掃描設計的結構化 Markdown 逐字稿，開頭包含來源檔案、總時長、轉錄時間、引擎／模型／裝置、語言／OpenCC 狀態與對應 `.srt` 檔名，內文依停頓與時間窗口分段並附 `[MM:SS]` / `[HH:MM:SS]` 時間標記。

---

## 4. 第二階段：Agent 清字校對 SOP（可選）

當影片包含課程專有名詞、英文術語（如 `Agent`、`RAG`、`Claude Code`、`Obsidian`）或同音錯字時，依下列順序執行二次校對：

1. **先掃 `.md` 建立錯字對照表**：讓 Agent 讀取 `<stem>.md` 識別高頻錯字與專有名詞誤辨，提出「錯誤詞 → 正確詞」清單。
2. **同步修正 `.md` 與 `.srt`**：
   - 修改 `<stem>.srt` 時**嚴禁改動序號行與 `HH:MM:SS,mmm --> HH:MM:SS,mmm` 時間碼行**，僅替換字幕文字內容。
   - 若之後需要燒錄硬字幕，**務必先完成 `.srt` 清字校對**，再執行 `--embed hard`（既有 `.srt` 已存在會自動跳過重轉錄，直接用校對後的 `.srt` 壓入新影片 `_sub_hard.mp4`）。
3. **安全紅線**：絕不將 `.env`、`GROQ_API_KEY`、私密錄音檔或模型權重提交至公開 Git 倉庫。

---

## 5. 附屬規格與驗收參考

- 需求規格：`references/需求.md`
- 凍結驗收標準：`references/rubric.md`
