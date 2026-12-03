#!/usr/bin/env python3
"""Deterministic verifier for RDQ deliverables: specs/需求.md and rubric.md (Python 3.9+ stdlib only).

Turns RDQ's text-only rules into executable Harness checks (Five-Layer Engineering Ch.3):
  - specs/需求.md:
      1. Valid YAML frontmatter with domain (6 allowed values), project_scale (lightweight|full),
         and status (draft|confirmed; must be confirmed when --require-confirmed is passed).
      2. Concise one-screen length (default <= 60 lines).
      3. Required sections: 一句話任務, 假設, 排除項, 一段式需求規格.
      4. Zero unfinished placeholders or vague back-references (TBD, TODO, 待補, 如上所述, 同前).
  - rubric.md:
      1. Explicit freeze marker (凍結 / FROZEN).
      2. Zero forbidden vague adjectives in acceptance criteria lines
         (良好, 適當, 清楚, 美觀, 穩定, 高效, 完善, 流暢, 合理, 友善, 專業).
      3. At least one deterministic hard check with an executable command / Exit Code criterion.

Exit codes:
  0 = PASS (zero defects)
  1 = FAIL (one or more defects found)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ALLOWED_DOMAINS = {"workshop", "slides", "lesson", "video", "dev", "general"}
ALLOWED_SCALES = {"lightweight", "full"}
ALLOWED_STATUSES = {"draft", "confirmed"}

FORBIDDEN_VAGUE_WORDS = (
    "良好",
    "適當",
    "清楚",
    "美觀",
    "穩定",
    "高效",
    "完善",
    "流暢",
    "合理",
    "友善",
    "專業",
)

SPEC_PLACEHOLDER_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("TBD", re.compile(r"\bTBD\b")),
    ("TODO", re.compile(r"\bTODO\b")),
    ("待補", re.compile(r"待補")),
    ("如上所述", re.compile(r"如上所述")),
    ("同前", re.compile(r"同前")),
]

HARD_CHECK_HEADING_RE = re.compile(r"(?:硬檢核|Deterministic)", re.IGNORECASE)
EXEC_CMD_RE = re.compile(
    r"(?:`[^`\n]*(?:python3?|pytest|unittest|npm|node|bash|sh|check_|workspace_doctor|verify_|git\s)[^`\n]*`|Exit\s*Code\s*`?0`?)",
    re.IGNORECASE,
)
FREEZE_RE = re.compile(r"(?:凍結|FROZEN)", re.IGNORECASE)
RULE_EXPLAIN_RE = re.compile(r"(?:禁用|嚴禁|不得出現|不寫|禁止).*模糊")


def parse_frontmatter(text: str) -> Tuple[Optional[Dict[str, str]], int, Optional[str]]:
    """Parse minimal top-level YAML frontmatter. Returns (data, body_start_idx, error)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, 0, "檔案開頭缺少 YAML frontmatter 起始標記 '---'"

    end_idx: Optional[int] = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, 0, "YAML frontmatter 缺少結尾標記 '---'"

    data: Dict[str, str] = {}
    for raw in lines[1:end_idx]:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or raw.startswith((" ", "\t")):
            continue
        if ":" not in raw:
            continue
        k, v = raw.split(":", 1)
        v_clean = v.strip()
        if " #" in v_clean:
            v_clean = v_clean.split(" #", 1)[0].strip()
        if (v_clean.startswith('"') and v_clean.endswith('"')) or (
            v_clean.startswith("'") and v_clean.endswith("'")
        ):
            v_clean = v_clean[1:-1].strip()
        data[k.strip()] = v_clean

    return data, end_idx + 1, None


def strip_code_fences(lines: List[str], start_line: int = 1) -> List[Tuple[int, str]]:
    """Return (1-based line_no, line) excluding fenced code blocks."""
    out: List[Tuple[int, str]] = []
    in_fence = False
    for idx, line in enumerate(lines, start=start_line):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append((idx, line))
    return out


def check_spec_file(
    path: Path,
    require_confirmed: bool = False,
    max_lines: int = 60,
) -> Tuple[List[str], Dict[str, Any]]:
    """Verify RDQ specs/需求.md. Returns (defects, stats)."""
    defects: List[str] = []
    stats: Dict[str, Any] = {"lines": 0, "status": "", "project_scale": "", "domain": ""}

    if not path.is_file():
        return [f"找不到需求規格檔：{path}"], stats

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{path.name}: 無法以 UTF-8 讀取（{exc}）"], stats

    all_lines = text.splitlines()
    stats["lines"] = len(all_lines)

    if len(all_lines) > max_lines:
        defects.append(
            f"{path.name}: 總行數 {len(all_lines)} 行超過一螢幕上限 {max_lines} 行，請精簡以維持快速掃讀確認"
        )

    fm, body_start, fm_err = parse_frontmatter(text)
    if fm_err or fm is None:
        defects.append(f"{path.name}: {fm_err}")
        fm = {}
    else:
        domain = fm.get("domain", "").lower()
        scale = fm.get("project_scale", "").lower()
        status = fm.get("status", "").lower()
        stats["domain"] = domain
        stats["project_scale"] = scale
        stats["status"] = status

        if domain not in ALLOWED_DOMAINS:
            defects.append(
                f"{path.name}: frontmatter 'domain' 無效（目前為 '{domain}'，須為 {sorted(ALLOWED_DOMAINS)} 之一）"
            )
        if scale not in ALLOWED_SCALES:
            defects.append(
                f"{path.name}: frontmatter 'project_scale' 無效（目前為 '{scale}'，須為 lightweight 或 full）"
            )
        if status not in ALLOWED_STATUSES:
            defects.append(
                f"{path.name}: frontmatter 'status' 無效（目前為 '{status}'，須為 draft 或 confirmed）"
            )
        elif require_confirmed and status != "confirmed":
            defects.append(
                f"{path.name}: 硬停點阻擋——status 仍為 '{status}'，尚未經使用者確認改為 'confirmed'，禁止動工"
            )

    body_lines = strip_code_fences(all_lines[body_start:], start_line=body_start + 1)
    headings = [line for _, line in body_lines if line.lstrip().startswith("#")]

    required_sections = [
        ("一句話任務", re.compile(r"一句話任務")),
        ("假設", re.compile(r"假設")),
        ("排除項", re.compile(r"排除項|Non-Goals", re.IGNORECASE)),
        ("一段式需求規格", re.compile(r"一段式需求規格")),
    ]
    for label, pat in required_sections:
        if not any(pat.search(h) for h in headings):
            defects.append(f"{path.name}: 缺少必填章節標題「{label}」")

    for ln, line in body_lines:
        for label, pat in SPEC_PLACEHOLDER_PATTERNS:
            if pat.search(line):
                defects.append(f"{path.name}:{ln}: 偵測到禁止殘留字眼 '{label}'")

    return defects, stats


def check_rubric_file(path: Path) -> Tuple[List[str], Dict[str, Any]]:
    """Verify frozen binary rubric.md. Returns (defects, stats)."""
    defects: List[str] = []
    stats: Dict[str, Any] = {"lines": 0, "vague_hits": 0, "has_hard_check": False}

    if not path.is_file():
        return [f"找不到驗收標準檔：{path}"], stats

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{path.name}: 無法以 UTF-8 讀取（{exc}）"], stats

    all_lines = text.splitlines()
    stats["lines"] = len(all_lines)
    body_lines = strip_code_fences(all_lines, start_line=1)

    if not FREEZE_RE.search(text):
        defects.append(f"{path.name}: 未標註「凍結」或「FROZEN」聲明，審查期間有被私自放寬門檻的風險")

    has_hard_heading = any(HARD_CHECK_HEADING_RE.search(line) for _, line in body_lines)
    has_exec_cmd = any(EXEC_CMD_RE.search(line) for _, line in body_lines)
    stats["has_hard_check"] = has_hard_heading and has_exec_cmd
    if not has_hard_heading:
        defects.append(f"{path.name}: 缺少「硬檢核（Deterministic）」分區")
    if not has_exec_cmd:
        defects.append(f"{path.name}: 未偵測到可執行驗證指令或 Exit Code 0 判定條件")

    for ln, line in body_lines:
        stripped = line.strip()
        # Skip blockquotes or meta-instructions explaining the ban on vague words
        if stripped.startswith(">") or RULE_EXPLAIN_RE.search(stripped):
            continue
        # Only inspect actual criteria lines (bullet items, numbered items, or markdown table rows)
        if not (
            re.match(r"^(?:[-*]|\d+\.)\s+", stripped)
            or (stripped.startswith("|") and not re.match(r"^\|[\s:|-]+\|$", stripped))
        ):
            continue
        # Strip inline code spans so command flags or identifiers aren't falsely matched
        prose = re.sub(r"`[^`]*`", "", stripped)
        for word in FORBIDDEN_VAGUE_WORDS:
            if word in prose:
                stats["vague_hits"] += 1
                defects.append(
                    f"{path.name}:{ln}: 驗收條目含禁止之模糊形容詞「{word}」，請改寫為可二元判定之具體數值、檔案路徑或程式指令"
                )

    return defects, stats


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic verifier for RDQ specs/需求.md and frozen rubric.md."
    )
    parser.add_argument("--spec", type=str, help="Path to RDQ specs/需求.md")
    parser.add_argument("--rubric", type=str, help="Path to frozen rubric.md")
    parser.add_argument(
        "--require-confirmed",
        action="store_true",
        help="Fail if specs/需求.md status is still 'draft' (pre-build gate)",
    )
    parser.add_argument(
        "--max-spec-lines",
        type=int,
        default=60,
        help="Maximum allowed line count for specs/需求.md (default: 60)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output machine-readable JSON report for Five-Layer Loop automation",
    )
    args = parser.parse_args(argv)

    if not args.spec and not args.rubric:
        parser.error("至少須指定 --spec 或 --rubric 其中之一")

    all_defects: List[str] = []
    report: Dict[str, Any] = {}

    if args.spec:
        sp = Path(args.spec).expanduser()
        d_spec, s_spec = check_spec_file(
            sp,
            require_confirmed=args.require_confirmed,
            max_lines=args.max_spec_lines,
        )
        report["spec"] = {"file": str(sp), "stats": s_spec, "defects": d_spec}
        all_defects.extend(d_spec)
        if not d_spec and not args.as_json:
            print(
                f"[OK] {sp.name}: {s_spec['lines']} 行、domain={s_spec['domain']}、scale={s_spec['project_scale']}、status={s_spec['status']}"
            )

    if args.rubric:
        rp = Path(args.rubric).expanduser()
        d_rubric, s_rubric = check_rubric_file(rp)
        report["rubric"] = {"file": str(rp), "stats": s_rubric, "defects": d_rubric}
        all_defects.extend(d_rubric)
        if not d_rubric and not args.as_json:
            print(f"[OK] {rp.name}: 已標註凍結、含可執行硬檢核、零模糊形容詞")

    if args.as_json:
        payload = {
            "status": "FAIL" if all_defects else "PASS",
            "defect_count": len(all_defects),
            "defects": all_defects,
            "details": report,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if all_defects else 0

    if all_defects:
        print("\n[FAIL] check_rdq 偵測到以下缺陷：", file=sys.stderr)
        for d in all_defects:
            print(f"  - {d}", file=sys.stderr)
        return 1

    print("\n[PASS] check_rdq 全部硬檢核通過")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
