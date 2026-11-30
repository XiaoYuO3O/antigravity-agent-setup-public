# `antigravity-agent-setup` 專案驗收條件表（Frozen Rubric）

> **狀態**：`FROZEN — 2026-11-27`（審查期間嚴禁私自放寬任何條目）
> **核心鐵律**：所有硬檢核由程式回傳 Exit Code `0` 決定；軟檢核由獨立唯讀子代理（`rubric-grader`）先列路徑行號證據再判 `PASS / FAIL`。

---

## 一、硬檢核（Deterministic — 全部須 Exit Code `0`）

- [ ] **H1（工作區健康與本機防呆）**：執行 `python scripts/workspace_doctor.py --offline` 無任何 `[阻擋]`（專案位於本機硬碟、無殘留 `.lock`、HEAD 正常、無 `.env`/私鑰被 Git 追蹤）。
- [ ] **H2（全部技能 Frontmatter 與結構合規）**：執行 `python scripts/check_skills.py` 回傳 Exit Code `0`——`.agents/skills/` 下每顆技能皆具 `SKILL.md`、合法 YAML frontmatter、`name` 與資料夾名 100% 一致、`description` 非空、行數 ≤ `500`、相對連結至 `references/` 與 `scripts/` 皆實際存在。
- [ ] **H3（五處全域技能內容雜湊 100% 一致）**：執行 `python scripts/check_skills.py --check-sync` 回傳 Exit Code `0`——本專案 `.agents/skills/`、本機四大 Agent 全域技能目錄（`~/.agents/skills`、`~/.gemini/config/skills`、`~/.claude/skills`、`~/.config/opencode/skills`）與 Google Drive 備份目錄內容 SHA-256 完全一致（且保留 `~/.claude/skills/synced` 與 `.trash`）。
- [ ] **H4（五份全域規則檔一致且精簡）**：執行 `python scripts/check_skills.py --check-global-rules` 回傳 Exit Code `0`——`~/.gemini/GEMINI.md`、`~/.claude/CLAUDE.md`、`~/.agents/AGENTS.md`、`~/.codex/AGENTS.md`、`~/.config/opencode/AGENTS.md` 內容 100% 一致且行數皆 ≤ `200` 行。
- [ ] **H5（README 技能清單零飄移）**：執行 `python scripts/check_skills.py --check-readme` 回傳 Exit Code `0`——`README.md` 技能表與 `.agents/skills/` 實際目錄清單 100% 雙向對齊。
- [ ] **H6（範本 JSON／Python 語法與零機密掃描）**：執行 `python scripts/check_skills.py --check-templates --check-security` 回傳 Exit Code `0`——所有範本 JSON 與 Python 腳本編譯無誤、倉庫無硬編碼 API Key／私鑰／`.env` 外洩。
- [ ] **H7（故意放錯測試閉環全綠）**：執行 `python -m unittest discover -s tests -v` 回傳 Exit Code `0`——驗證 `check_skills.py`、`stop_check.py`（含 `stop_hook_active=true` 防死鎖與 `exit 2` 攔截）、`run_loop.py`（四道停止上限與三檔產出）、`check_deck.py`、`check_kb.py` 與 `workspace_doctor.py` 在正例皆 PASS、在故意放錯反例皆能精準抓出缺陷。

---

## 二、軟檢核（Rubric — 由獨立唯讀子代理先列證據後評分）

- [ ] **S1（技能負向邊界與平台分離嚴謹度）**：本次新增與升級的 9 顆核心技能（`rdq`、`start-work`、`end-work`、`init-project`、`11-workspace`、`15-slides`、`paper-research`、`rubric-grader`、`weekly-harness-review`）皆明列「不適用情境（負向邊界）」與「收尾檢核步驟」，且 Claude 專用 `.claude/` 設定僅置於 `templates/` 平台適配層，未污染本 repo 根目錄核心。審查須逐檔引用行號證據。
- [ ] **S2（五層工程核心紅線完整覆蓋）**：`rubric.md` 禁模糊詞規則、`Stop Hook` `stop_hook_active` 防死鎖、`handoff.md` 區分失敗／受阻／未驗證、原生 Windows 無沙箱警語、外來 Skill 資安四判準、教育 App 去識別化紅線皆有明確落實於對應技能與範本。審查須逐條引用檔案與行號證據。
