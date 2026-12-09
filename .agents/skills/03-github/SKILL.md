---
name: 03-github
description: 在 AntiGravity 2 連接與驗證 GitHub CLI。使用者說連接 GitHub、建立 repo、commit 或 push 時使用。
---

# 連接 GitHub

1. 檢查 `git --version`、`gh --version`、`gh auth status`。
2. 登入需使用者在瀏覽器完成；不顯示 token。
3. 先在指定專案讀取 status、remote 與 diff。
4. 建 repo 預設私有；公開、commit、push 前列出目標與檔案並確認，**確認 `.gitignore` 與暫存區不含 `.safetensors`、`.gguf`、`.pt`、`.onnx`、`.db`、`.sqlite`、`data/`、`models/`（非私密大檔改存 Google Drive 對應專案資料夾以保證專案完整）**。
5. push 後以 `gh repo view` 與遠端 commit 回讀驗證。
