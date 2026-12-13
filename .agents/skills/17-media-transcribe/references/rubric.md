# 驗收標準（FROZEN / 凍結）— `17-media-transcribe`

> **凍結聲明**：本驗收清單已進入**凍結（FROZEN）**狀態，實作與審查期間嚴禁私自放寬門檻或刪減條目。

## 【硬檢核（Deterministic）】— 以程式化指令 Exit Code `0` 判定

- **H1｜技能結構與腳本語法**：確認 `17-media-transcribe/SKILL.md` 含合法 YAML frontmatter（`name`、`description`），且腳本通過語法與說明檢查：
  - 指令：`python -m py_compile scripts/setup_env.py scripts/run.py scripts/transcribe_media.py` 與 `python scripts/run.py --help` 皆回傳 Exit Code `0`。
- **H2｜單檔雙格式輸出、繁體轉換與不覆蓋原檔**：對至少 1 支含語音之實測影音檔執行預設模式：
  - 判定：Exit Code `0`；原檔 SHA-256 雜湊值前後一致；目標目錄產出 UTF-8 編碼且大小 > 0 bytes 之 `<stem>.srt`（符合 `HH:MM:SS,mmm --> HH:MM:SS,mmm` 格式）與 `<stem>.md`（含來源檔名、時長、引擎資訊與分段文字），且 `OpenCC s2twp` 轉換模組已於流程中實際執行。
- **H3｜資料夾批次掃描與斷點續跑跳過**：對含 2 個以上影音檔之測試資料夾連續執行批次模式：
  - 判定：第 1 次兩檔皆產出 `.srt` 與 `.md`（Exit Code `0`）；第 2 次未加 `--overwrite` 時跳過既有檔（Exit Code `0` 且既有 `.srt` 的 `LastWriteTimeUtc` 不變）；加上 `--overwrite` 則更新檔案（Exit Code `0`）。
- **H4｜按需軟字幕與硬字幕輸出**：對實測 `.mp4` 影片分別執行 `--embed soft` 與 `--embed hard`：
  - 判定：兩次皆回傳 Exit Code `0` 且原影片 SHA-256 未變；以 `ffprobe -show_streams` 檢查 `<stem>_sub_soft.mp4` 存在 `codec_type=subtitle` 串流，`<stem>_sub_hard.mp4` 存在有效 `video` 與 `audio` 串流且檔案大小 > 0 bytes。
- **H5｜跨機降級路徑、五處同步與資安紅線**：
  - 判定：執行 `--device cpu` 實測通過（Exit Code `0`）；未設 `GROQ_API_KEY` 時執行 `--backend groq` 回傳非 0 錯誤碼並輸出缺 Key 提示文字（無未捕捉 Python Traceback）；`git status` 與掃描確認零 `.env`、零硬編碼 API Key、零模型權重檔（`.bin`/`.safetensors`/`.pt`）進入倉庫；執行 `python scripts/sync_skills.py --apply` 回傳 Exit Code `0` 且 5 處目標目錄皆存在 `17-media-transcribe/SKILL.md`。

## 【軟檢核（Rubric）】— 由乾淨視窗唯讀子代理審查，實作 Agent 不可自評

- **S1｜`.md` 掃描結構與 `SKILL.md` 觸發邊界**：檢視實測產出之 `<stem>.md` 與 `SKILL.md` 原文——`.md` 須包含檔案來源、總時長、使用引擎與按時間區段排列的純文字段落（非整坨無換行或雜亂序號），且 `SKILL.md` 明確記載第二階段 Agent 清字校對 SOP、負向觸發邊界（區隔 `16-ai-video` 與 `15-slides`）與實測指令範例。
