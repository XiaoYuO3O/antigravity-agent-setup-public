# 來源與授權標註（`16-ai-video`）

本技能整併並改寫自以下開源專案，依原授權條款標示來源與修改內容：

## 1. 上游來源
1. **[mathruffian-dot/shanshiba-workflow-pure-flow](https://github.com/mathruffian-dot/shanshiba-workflow-pure-flow)**
   - **程式碼授權**：MIT License（Copyright (c) 2026 山獅霸的多重宇宙 mathruffian-dot），適用 `scripts/` 內源自該專案之工具程式。
   - **文件與流程設計授權**：[創用 CC 姓名標示－非商業性 4.0 國際（CC BY-NC 4.0）](https://creativecommons.org/licenses/by-nc/4.0/deed.zh-hant)，適用源自該專案之流程文件改寫。
2. **[POUND0423/AI-drama-pound](https://github.com/POUND0423/AI-drama-pound)**
   - **授權**：MIT License（Copyright (c) 2026 POUND0423），適用短劇編劇結構與審查邏輯。

## 2. 本版修改與客製化項目
- **架構整併**：將原分散之 `shanshiba-drama`、`flow-video`、`upload-pack` 與審核流程整合為單一漸進式揭露技能 `16-ai-video`（符合 `antigravity-agent-setup` 規範）。
- **去頻道化**：移除原頻道特定之「山獅霸」「阿福」角色設定、固定教室戲規範與金色印章片尾依賴，改為通用角色與頻道自訂架構。
- **跨平台與雙比例升級**：
  - `scripts/assemble_flow.py` 新增 `--aspect 16:9` / `9:16` 雙比例組裝與安全區字幕排版，並補齊 macOS 內建繁體中文字型（`STHeiti Medium.ttc`、`Hiragino Sans GB.ttc`、`PingFang.ttc`、`Arial Unicode.ttf`）支援。
  - `scripts/install_chrome_devtools_mcp.py` 補齊 macOS `/Applications/Google Chrome.app` 版本偵測。
  - 所有 Python 腳本之檔案讀寫與 `subprocess.run(..., text=True)` 均明確補上 `encoding="utf-8"`（及 `errors="replace"`），符合 Windows cp950/cp936 與 macOS 跨平台編碼門禁。
- **五層工程驗收對齊**：將外部 Codex CLI 審查替換為 Antigravity 獨立唯讀審查機制（`rubric-grader` ＋ `references/video-rubric.md`）。

> ⚠️ **非商業性提醒**：源自 CC BY-NC 4.0 文件改寫之說明文字部分，依上游授權不得直接用於商業販售（例如將技能文件包裝成付費課程講義販售）；使用本技能程式碼所製作產出的影片本身不受 CC BY-NC 限制，惟仍須遵守 Google Flow 服務條款與各平台 AI 內容揭露規範。
