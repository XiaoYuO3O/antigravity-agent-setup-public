#!/usr/bin/env python3
"""Deterministic rubric verifier for antigravity-agent-setup (Python stdlib only).

Checks rubric.md Hard Criteria H2-H6:
  - Default             : H2 (SKILL.md frontmatter, name==folder, non-empty description,
                              <= 500 lines, valid local references/ and scripts/ refs)
  - --check-sync        : H3 (SHA-256 hash parity across .agents/skills and all 5 global
                              skill sync directories, ignoring synced/.trash/__pycache__)
  - --check-global-rules: H4 (all 5 global rule files identical & each <= 200 lines)
  - --check-readme      : H5 (README.md skill table matches .agents/skills/ bidirectionally)
  - --check-templates   : H6a (all JSON files parse cleanly & all .py files compile cleanly)
  - --check-security    : H6b (zero secret leaks & no tracked .env files)
  - --check-encoding    : H6c (subprocess text=True / open / read_text / write_text must set
                              encoding, guarding Windows cp936/cp950 locales)
  - --all               : run all checks above

Exit code:
  0 = PASS (zero defects)
  1 = FAIL (one or more defects found)
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import py_compile
import re
import sys
import tempfile
from pathlib import Path

MAX_SKILL_LINES = 500
MAX_RULE_LINES = 200

IGNORE_DIR_NAMES = {"synced", ".trash", "__pycache__", ".git", ".pytest_cache"}
IGNORE_FILE_NAMES = {".DS_Store", "Thumbs.db"}

# Match backtick-wrapped references to local skill subfiles like `references/styles.md` or `scripts/build_pptx.py`
LOCAL_REF_RE = re.compile(r"`((?:references|scripts)/[A-Za-z0-9_.\-/]+)`")
README_SKILL_ROW_RE = re.compile(r"^\|\s*[^|]+\|\s*`([a-z0-9][a-z0-9\-_]*)`\s*\|", re.MULTILINE)

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("OpenAI/Stripe Secret Key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("GitHub Personal Access Token", re.compile(r"\bghp_[A-Za-z0-9]{20,}")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str | None]:
    """Parse minimal YAML frontmatter supporting single-line and folded/literal multiline values."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "檔案開頭缺少 YAML frontmatter 起始標記 '---'"

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, "YAML frontmatter 缺少結尾標記 '---'"

    data: dict[str, str] = {}
    current_key: str | None = None
    block_lines: list[str] = []

    def _flush() -> None:
        nonlocal current_key, block_lines
        if current_key is not None:
            data[current_key] = " ".join(s.strip() for s in block_lines if s.strip()).strip()
            current_key = None
            block_lines = []

    for raw in lines[1:end_idx]:
        if not raw.strip() and current_key is None:
            continue
        if current_key is not None and (raw.startswith(" ") or raw.startswith("\t")):
            block_lines.append(raw)
            continue
        _flush()
        if ":" not in raw:
            return None, f"YAML frontmatter 語法異常（無冒號）：{raw}"
        k, v = raw.split(":", 1)
        k = k.strip()
        v_stripped = v.strip()
        if v_stripped in (">-", ">", "|-", "|"):
            current_key = k
            block_lines = []
        else:
            if (v_stripped.startswith('"') and v_stripped.endswith('"')) or (
                v_stripped.startswith("'") and v_stripped.endswith("'")
            ):
                v_stripped = v_stripped[1:-1]
            data[k] = v_stripped
    _flush()
    return data, None


def check_skills_dir(skills_dir: Path) -> list[str]:
    """H2: Verify all skills under skills_dir."""
    defects: list[str] = []
    if not skills_dir.is_dir():
        return [f"H2: 找不到技能目錄：{skills_dir}"]

    skill_folders = sorted(
        p for p in skills_dir.iterdir() if p.is_dir() and p.name not in IGNORE_DIR_NAMES
    )
    if not skill_folders:
        return [f"H2: 技能目錄 {skills_dir} 內沒有任何技能資料夾。"]

    seen_names: set[str] = set()
    for folder in skill_folders:
        skill_md = folder / "SKILL.md"
        if not skill_md.is_file():
            defects.append(f"H2: 技能資料夾 '{folder.name}' 缺少 SKILL.md。")
            continue

        try:
            text = skill_md.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            defects.append(f"H2: 無法以 UTF-8 讀取 {folder.name}/SKILL.md：{exc}")
            continue

        line_count = len(text.splitlines())
        if line_count > MAX_SKILL_LINES:
            defects.append(
                f"H2: {folder.name}/SKILL.md 共 {line_count} 行，超過 Progressive Disclosure 上限 {MAX_SKILL_LINES} 行。"
            )

        fm, err = parse_frontmatter(text)
        if err or fm is None:
            defects.append(f"H2: {folder.name}/SKILL.md {err}")
            continue

        name = fm.get("name", "").strip()
        desc = fm.get("description", "").strip()

        if not name:
            defects.append(f"H2: {folder.name}/SKILL.md frontmatter 缺少 name 欄位。")
        elif name != folder.name:
            defects.append(
                f"H2: {folder.name}/SKILL.md 的 name='{name}' 與資料夾名稱 '{folder.name}' 不一致。"
            )
        elif name in seen_names:
            defects.append(f"H2: 偵測到重複的技能名稱 '{name}'。")
        else:
            seen_names.add(name)

        if not desc:
            defects.append(f"H2: {folder.name}/SKILL.md frontmatter 缺少非空 description 欄位。")

        # Verify local references/ and bundled scripts/ links inside SKILL.md exist
        has_bundled_scripts = (folder / "scripts").is_dir()
        for match in LOCAL_REF_RE.finditer(text):
            rel = match.group(1)
            # Skip glob patterns like scripts/check_*.py
            if "*" in rel or "<" in rel:
                continue
            if rel.startswith("references/"):
                if not (folder / rel).is_file():
                    defects.append(
                        f"H2: {folder.name}/SKILL.md 引用了不存在的本機附檔：{rel}"
                    )
            elif rel.startswith("scripts/") and has_bundled_scripts:
                if not (folder / rel).is_file():
                    defects.append(
                        f"H2: {folder.name}/SKILL.md 引用了不存在的技能腳本：{rel}"
                    )

    return defects


def _hash_skill_tree(base_dir: Path) -> dict[str, str]:
    """Build relative-path -> sha256 map for all skill files, normalized for CRLF/LF."""
    hashes: dict[str, str] = {}
    if not base_dir.is_dir():
        return hashes
    for skill_dir in sorted(base_dir.iterdir()):
        if not skill_dir.is_dir() or skill_dir.name in IGNORE_DIR_NAMES:
            continue
        for fpath in sorted(skill_dir.rglob("*")):
            if not fpath.is_file():
                continue
            if any(part in IGNORE_DIR_NAMES for part in fpath.relative_to(base_dir).parts):
                continue
            if fpath.name in IGNORE_FILE_NAMES:
                continue
            raw = fpath.read_bytes()
            # Normalize CRLF -> LF on text-like files to stay consistent across Win/Mac
            if fpath.suffix.lower() in {".md", ".py", ".json", ".yaml", ".yml", ".ps1", ".sh", ".txt"}:
                raw = raw.replace(b"\r\n", b"\n")
            rel = fpath.relative_to(base_dir).as_posix()
            hashes[rel] = hashlib.sha256(raw).hexdigest()
    return hashes


def default_sync_targets() -> list[Path]:
    home = Path.home()
    targets = [
        home / ".agents" / "skills",
        home / ".gemini" / "config" / "skills",
        home / ".claude" / "skills",
        home / ".config" / "opencode" / "skills",
    ]
    gd: Path | None = None
    if sys.platform == "win32":
        for cand in (
            Path(r"g:\我的雲端硬碟\Ai agent\.agents\skills"),
            Path(r"g:\My Drive\Ai agent\.agents\skills"),
        ):
            if cand.parent.exists():
                gd = cand
                break
    else:
        cloud_root = home / "Library" / "CloudStorage"
        if cloud_root.is_dir():
            for gd_dir in sorted(cloud_root.glob("GoogleDrive-*")):
                for drive_name in ("My Drive", "我的雲端硬碟"):
                    cand = gd_dir / drive_name / "Ai agent" / ".agents" / "skills"
                    if cand.parent.exists():
                        gd = cand
                        break
                if gd is not None:
                    break
    if gd is not None:
        targets.append(gd)
    else:
        print(
            "[提醒] 未偵測到 Google Drive 掛載目錄（Ai agent/.agents），本次僅比對 4 處本機全域技能目錄。",
            file=sys.stderr,
        )
    return targets


def check_sync_parity(source_skills_dir: Path, targets: list[Path]) -> list[str]:
    """H3: Verify SHA-256 parity between source skills dir and all target directories."""
    defects: list[str] = []
    src_map = _hash_skill_tree(source_skills_dir)
    if not src_map:
        return [f"H3: 來源技能目錄為空：{source_skills_dir}"]

    for target in targets:
        if not target.is_dir():
            defects.append(f"H3: 同步目標目錄不存在：{target}")
            continue
        dst_map = _hash_skill_tree(target)
        missing = sorted(set(src_map) - set(dst_map))
        extra = sorted(set(dst_map) - set(src_map))
        changed = sorted(k for k in (set(src_map) & set(dst_map)) if src_map[k] != dst_map[k])

        if missing:
            defects.append(
                f"H3: {target} 缺少 {len(missing)} 個檔案（例：{', '.join(missing[:3])}）"
            )
        if extra:
            defects.append(
                f"H3: {target} 多出 {len(extra)} 個未納管檔案（例：{', '.join(extra[:3])}）"
            )
        if changed:
            defects.append(
                f"H3: {target} 有 {len(changed)} 個檔案內容與來源不一致（例：{', '.join(changed[:3])}）"
            )

    return defects


def default_global_rule_files() -> list[Path]:
    home = Path.home()
    return [
        home / ".gemini" / "GEMINI.md",
        home / ".claude" / "CLAUDE.md",
        home / ".agents" / "AGENTS.md",
        home / ".codex" / "AGENTS.md",
        home / ".config" / "opencode" / "AGENTS.md",
    ]


def check_global_rules(rule_files: list[Path]) -> list[str]:
    """H4: Verify all 5 global rule files exist, are identical, and each <= 200 lines."""
    defects: list[str] = []
    baseline_text: str | None = None
    baseline_path: Path | None = None

    for fpath in rule_files:
        if not fpath.is_file():
            defects.append(f"H4: 全域規則檔不存在：{fpath}")
            continue
        raw = fpath.read_text(encoding="utf-8").replace("\r\n", "\n")
        line_count = len(raw.splitlines())
        if line_count > MAX_RULE_LINES:
            defects.append(
                f"H4: 全域規則檔 {fpath} 共 {line_count} 行，超過官方建議上限 {MAX_RULE_LINES} 行。"
            )
        if baseline_text is None:
            baseline_text = raw
            baseline_path = fpath
        elif raw != baseline_text:
            defects.append(f"H4: 全域規則檔 {fpath} 與 {baseline_path} 內容飄移不一致。")

    return defects


def check_readme_skills(root: Path) -> list[str]:
    """H5: Verify README.md skill table matches .agents/skills/ bidirectionally."""
    defects: list[str] = []
    readme = root / "README.md"
    skills_dir = root / ".agents" / "skills"
    if not readme.is_file():
        return [f"H5: 找不到 README.md：{readme}"]
    if not skills_dir.is_dir():
        return [f"H5: 找不到 .agents/skills：{skills_dir}"]

    actual = {
        p.name for p in skills_dir.iterdir() if p.is_dir() and p.name not in IGNORE_DIR_NAMES
    }
    text = readme.read_text(encoding="utf-8")
    listed = set(README_SKILL_ROW_RE.findall(text))

    missing_in_readme = sorted(actual - listed)
    ghost_in_readme = sorted(listed - actual)

    if missing_in_readme:
        defects.append(
            f"H5: README.md 技能總表遺漏以下技能：{', '.join(missing_in_readme)}"
        )
    if ghost_in_readme:
        defects.append(
            f"H5: README.md 技能總表列出了不存在的技能：{', '.join(ghost_in_readme)}"
        )
    return defects


def check_templates_and_scripts(root: Path) -> list[str]:
    """H6a: Validate JSON syntax and Python compilation across scripts/, templates/, .agents/skills/."""
    defects: list[str] = []
    scan_dirs = [root / "scripts", root / "templates", root / ".agents" / "skills", root / "tests"]

    with tempfile.TemporaryDirectory(prefix="pycompile_check_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        for d in scan_dirs:
            if not d.is_dir():
                continue
            for fpath in sorted(d.rglob("*")):
                if not fpath.is_file():
                    continue
                if any(part in IGNORE_DIR_NAMES for part in fpath.parts):
                    continue
                if fpath.suffix.lower() == ".json":
                    try:
                        json.loads(fpath.read_text(encoding="utf-8"))
                    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                        defects.append(f"H6: JSON 語法錯誤 {fpath.relative_to(root).as_posix()}：{exc}")
                elif fpath.suffix.lower() == ".py":
                    try:
                        out_pyc = tmp_path / (hashlib.md5(str(fpath).encode()).hexdigest() + ".pyc")
                        py_compile.compile(str(fpath), cfile=str(out_pyc), doraise=True)
                    except py_compile.PyCompileError as exc:
                        defects.append(f"H6: Python 語法錯誤 {fpath.relative_to(root).as_posix()}：{exc}")
    return defects


SUBPROCESS_FUNCS = {"run", "check_output", "check_call", "call", "Popen"}


def _kw(call: ast.Call, name: str) -> ast.expr | None:
    for kw in call.keywords:
        if kw.arg == name:
            return kw.value
    return None


def _is_true(node: ast.expr | None) -> bool:
    return isinstance(node, ast.Constant) and node.value is True


def find_encoding_risks(source: str) -> list[tuple[int, str]]:
    """H6c 核心：回傳 (行號, 說明)。Windows 中文語系（cp936/cp950）下未指定 encoding 的文字 I/O 會亂碼或讓 stdout 變 None。"""
    risks: list[tuple[int, str]] = []
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else (func.id if isinstance(func, ast.Name) else "")
        has_enc = _kw(node, "encoding") is not None
        # 1) subprocess.*(text=True / universal_newlines=True) 未指定 encoding
        if (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id == "subprocess"
            and name in SUBPROCESS_FUNCS
            and (_is_true(_kw(node, "text")) or _is_true(_kw(node, "universal_newlines")))
            and not has_enc
        ):
            risks.append((node.lineno, f"subprocess.{name}(text=True) 未指定 encoding"))
        # 2) Path.read_text() / write_text() 未指定 encoding
        elif isinstance(func, ast.Attribute) and name in {"read_text", "write_text"} and not has_enc:
            positional_ok = name == "read_text" and len(node.args) >= 1
            positional_ok = positional_ok or (name == "write_text" and len(node.args) >= 2)
            if not positional_ok:
                risks.append((node.lineno, f".{name}() 未指定 encoding"))
        # 3) 內建 open() 文字模式未指定 encoding
        elif isinstance(func, ast.Name) and name == "open" and not has_enc:
            mode_node = node.args[1] if len(node.args) >= 2 else _kw(node, "mode")
            mode = mode_node.value if isinstance(mode_node, ast.Constant) and isinstance(mode_node.value, str) else "r"
            if "b" not in mode and len(node.args) < 4:
                risks.append((node.lineno, f"open(mode={mode!r}) 未指定 encoding"))
    return risks


def check_encoding(root: Path) -> list[str]:
    """H6c: 跨平台編碼防呆（Windows cp936/cp950 語系），掃描 scripts/、templates/、.agents/skills/、tests/。"""
    defects: list[str] = []
    for d in [root / "scripts", root / "templates", root / ".agents" / "skills", root / "tests"]:
        if not d.is_dir():
            continue
        for fpath in sorted(d.rglob("*.py")):
            if any(part in IGNORE_DIR_NAMES for part in fpath.parts):
                continue
            try:
                risks = find_encoding_risks(fpath.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, SyntaxError):
                continue  # 語法錯誤由 H6a 回報
            for lineno, msg in risks:
                defects.append(f"H6: 編碼風險 {fpath.relative_to(root).as_posix()}:{lineno}：{msg}")
    return defects


def check_security(root: Path) -> list[str]:
    """H6b: Scan repository text files for secret leaks or unignored .env files."""
    defects: list[str] = []
    for fpath in sorted(root.rglob("*")):
        if not fpath.is_file():
            continue
        rel_parts = fpath.relative_to(root).parts
        if any(part in IGNORE_DIR_NAMES for part in rel_parts):
            continue
        # Exclude tests/test_harness_verification.py which intentionally constructs split test fixtures
        if rel_parts[0] == "tests":
            continue
        if fpath.name == ".env" or (fpath.name.startswith(".env.") and fpath.name != ".env.example"):
            defects.append(f"H6: 工作區偵測到敏感環境檔：{fpath.relative_to(root).as_posix()}")
            continue
        if fpath.suffix.lower() not in {".md", ".py", ".json", ".yaml", ".yml", ".ps1", ".sh", ".txt"}:
            continue
        try:
            content = fpath.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for label, pat in SECRET_PATTERNS:
            if pat.search(content):
                defects.append(
                    f"H6: 檔案疑含敏感機密（{label}）：{fpath.relative_to(root).as_posix()}"
                )
    return defects


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Deterministic rubric verifier for antigravity-agent-setup")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root directory",
    )
    parser.add_argument("--check-sync", action="store_true", help="Check SHA-256 parity across 5 global skill dirs")
    parser.add_argument("--check-global-rules", action="store_true", help="Check 5 global rule files parity & <=200 lines")
    parser.add_argument("--check-readme", action="store_true", help="Check README.md skill table matches .agents/skills")
    parser.add_argument("--check-templates", action="store_true", help="Check JSON & Python syntax across repo")
    parser.add_argument("--check-security", action="store_true", help="Check for secret patterns and .env files")
    parser.add_argument("--check-encoding", action="store_true", help="Check text I/O and subprocess calls specify encoding")
    parser.add_argument("--all", action="store_true", help="Run all checks (H2-H6)")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    root = args.root.resolve()
    defects: list[str] = []

    # Always run H2
    defects.extend(check_skills_dir(root / ".agents" / "skills"))

    if args.all or args.check_sync:
        defects.extend(check_sync_parity(root / ".agents" / "skills", default_sync_targets()))
    if args.all or args.check_global_rules:
        defects.extend(check_global_rules(default_global_rule_files()))
    if args.all or args.check_readme:
        defects.extend(check_readme_skills(root))
    if args.all or args.check_templates:
        defects.extend(check_templates_and_scripts(root))
    if args.all or args.check_security:
        defects.extend(check_security(root))
    if args.all or args.check_encoding:
        defects.extend(check_encoding(root))

    passed = len(defects) == 0
    if args.json:
        print(json.dumps({"root": str(root), "passed": passed, "defects": defects}, ensure_ascii=False, indent=2))
    else:
        if passed:
            print(f"[PASS] {root} 通過全部指定檢核（0 項缺陷）。")
        else:
            print(f"[FAIL] {root} 檢出 {len(defects)} 項缺陷：")
            for i, d in enumerate(defects, start=1):
                print(f"  {i}. {d}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
