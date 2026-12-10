#!/usr/bin/env python3
"""Deterministic citation and note-schema verifier for paper-research (Python 3.9+ stdlib only).

Checks generated Markdown literature notes (Obsidian Clipping/ and 知識庫/ notes) for:
  1. Required YAML frontmatter keys: project, updated, source_count (positive integer).
  2. Reference entries ([1]..[N]) each contain a verifiable source (http(s)://, doi:, or arXiv:)
     and no fake/placeholder domains (example.com, placeholder, localhost).
  3. Zero orphan in-text citations: every [k] cited in body text exists in the reference list.
  4. Zero ghost placeholders (TBD, TODO, 待補, URL待查, INSERT_URL, etc.) while allowing
     honest missing-data markers like 「原文未載」.
  5. Structured KB checks (auto-enabled when frontmatter tags include 'literature-review',
     or forced via --strict-kb):
       - Must include a Survey / limitations / counter-example section.
       - Every paper card heading (### [k] ...) must include page/section evidence
         (e.g., p.12, Section 3, Table 1, 第3頁) or explicitly state 「原文未載」.
  6. Optional (--check-urls): HTTP HEAD/GET reachability probe to flag 404/410/DNS dead links.
  7. Optional (--json): Machine-readable JSON report for Five-Layer Loop automation.

Exit codes:
  0 = PASS (zero defects)
  1 = FAIL (one or more defects found)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

REQUIRED_FM_KEYS = ("project", "updated", "source_count")

# Matches list/heading reference definitions like:
#   - [1] Title ... https://arxiv.org/abs/...
#   * [2] ...
#   1. [3] ...
#   ### [4] ...
REF_DEF_RE = re.compile(
    r"^\s*(?:[-*]|\d+\.|#{2,4})\s*\[(\d{1,3})\](?!\()\s+(.+)$"
)

# Valid verifiable source patterns inside a reference entry
SOURCE_RE = re.compile(
    r"(https?://[^\s)\]>\"'`]+|\bdoi:\s*10\.\d{4,9}/\S+|\barXiv:\s*\d{4}\.\d{4,5}(?:v\d+)?\b|\b(?:US|EP|WO|TW|CN|JP|KR)\s*[IMD]?\d[\d,/\-]{4,}\s*[A-Z]\d?\b)",
    re.IGNORECASE,
)

FAKE_HOST_RE = re.compile(
    r"https?://(?:www\.)?(?:example\.com|example\.org|placeholder\.|localhost\b|127\.0\.0\.1\b)",
    re.IGNORECASE,
)

# Ghost placeholder tokens that indicate unfinished output
PLACEHOLDER_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("TBD", re.compile(r"\bTBD\b")),
    ("TODO", re.compile(r"\bTODO\b")),
    ("INSERT_URL", re.compile(r"\bINSERT_URL\b", re.IGNORECASE)),
    ("待補", re.compile(r"待補")),
    ("URL待查", re.compile(r"URL\s*待查", re.IGNORECASE)),
    ("待確認連結", re.compile(r"待確認連結")),
    ("xxxx.xxxxx 範例假連結", re.compile(r"arxiv\.org/abs/x{4}\.x{4,5}", re.IGNORECASE)),
    ("10.xxxx 範例假 DOI", re.compile(r"doi\.org/10\.x{4}/", re.IGNORECASE)),
]

# In-text citation [k], excluding markdown links [k](...) and image/wiki brackets
INLINE_CITE_RE = re.compile(r"(?<!\[)\[(\d{1,3})\](?!\(|\]|:)")

# Structured KB checks (Five-Layer Harness: structure + page/section evidence)
SURVEY_HEADING_RE = re.compile(
    r"^\s*#{2,3}\s+.*(?:Survey|綜述|限制|反例)", re.IGNORECASE
)
CARD_HEADING_RE = re.compile(r"^\s*###\s*\[(\d{1,3})\]\s+(.+)$")
EVIDENCE_RE = re.compile(
    r"(?:\bp\.?\s*\d+|\bpp\.?\s*\d+|第\s*\d+\s*頁|\d+\s*頁|\b(?:Section|Sec\.?|Table|Tab\.?|Figure|Fig\.?|Appendix|Algorithm|Claims?)\s*[A-Za-z0-9.]+|表\s*\d+|圖\s*\d+|請求項\s*\d+|第\s*[0-9一二三四五六七八九十]+\s*[章節]|原文未載)",
    re.IGNORECASE,
)


def parse_frontmatter(text: str) -> Tuple[Optional[Dict[str, str]], int, Optional[str]]:
    """Parse minimal YAML frontmatter. Returns (data, body_start_line_idx, error)."""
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
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in raw:
            continue
        k, v = raw.split(":", 1)
        # Strip inline comment unless inside quotes/URL
        v_clean = v.strip()
        if " #" in v_clean and not v_clean.startswith(("http://", "https://")):
            v_clean = v_clean.split(" #", 1)[0].strip()
        if (v_clean.startswith('"') and v_clean.endswith('"')) or (
            v_clean.startswith("'") and v_clean.endswith("'")
        ):
            v_clean = v_clean[1:-1].strip()
        data[k.strip()] = v_clean

    return data, end_idx + 1, None


def strip_code_fences(lines: List[str]) -> List[Tuple[int, str]]:
    """Return (1-based line_no, line) excluding fenced code blocks."""
    result: List[Tuple[int, str]] = []
    in_fence = False
    for idx, line in enumerate(lines, start=1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            result.append((idx, line))
    return result


def probe_url(url: str, timeout: float = 10.0) -> Optional[str]:
    """Return error string if URL appears unreachable/dead, else None."""
    clean_url = url.rstrip(".,;:)")
    headers = {"User-Agent": "paper-research-verifier/1.0 (+https://github.com)"}
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(clean_url, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = getattr(resp, "status", 200)
                if 200 <= status < 400:
                    return None
                return f"HTTP {status}"
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 405, 429) and method == "HEAD":
                continue
            if exc.code in (403, 429):
                # Academic publishers often block automated bots with 403/429; warn only if 404/410
                return None
            return f"HTTP {exc.code}"
        except Exception as exc:
            if method == "HEAD":
                continue
            return f"連線失敗（{exc}）"
    return None


def verify_file(
    path: Path,
    check_urls: bool = False,
    timeout: float = 10.0,
    strict_kb: bool = False,
) -> Tuple[List[str], Dict[str, int]]:
    """Verify a single paper-research Markdown note. Returns (defects, stats)."""
    defects: List[str] = []
    stats = {"refs": 0, "cites": 0, "urls_checked": 0, "cards_checked": 0}

    if not path.is_file():
        return [f"找不到檔案：{path}"], stats

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{path.name}: 無法以 UTF-8 讀取（{exc}）"], stats

    # 1. Frontmatter check
    fm, body_start, fm_err = parse_frontmatter(text)
    if fm_err or fm is None:
        defects.append(f"{path.name}: {fm_err}")
        fm = {}
    else:
        for key in REQUIRED_FM_KEYS:
            if not fm.get(key):
                defects.append(f"{path.name}: YAML frontmatter 缺少必填欄位 '{key}'")

    expected_count: Optional[int] = None
    if fm.get("source_count"):
        try:
            expected_count = int(fm["source_count"])
            if expected_count <= 0:
                defects.append(f"{path.name}: source_count 必須為正整數（目前為 {expected_count}）")
                expected_count = None
        except ValueError:
            defects.append(f"{path.name}: source_count 不是合法整數（目前為 '{fm['source_count']}'）")

    all_lines = text.splitlines()
    body_lines = strip_code_fences(all_lines[body_start:])
    # Adjust line numbers to match 1-based original file line numbers
    body_lines = [(ln + body_start, content) for ln, content in body_lines]

    # 2. Extract reference definitions & verify sources
    # Keep last/best definition per ID if both card heading "### [1]" and ref list "- [1]" exist
    ref_has_source: Dict[int, bool] = {}
    ref_urls: Dict[int, List[str]] = {}
    ref_lines: Dict[int, int] = {}

    for i, (ln, line) in enumerate(body_lines):
        m = REF_DEF_RE.match(line)
        if not m:
            continue
        ref_id = int(m.group(1))
        # Also inspect up to 2 indented/subsequent lines (e.g., "- **出處**：https://...")
        window_text = line
        for offset in (1, 2):
            if i + offset < len(body_lines):
                next_ln, next_line = body_lines[i + offset]
                if next_ln - ln <= offset + 1 and not REF_DEF_RE.match(next_line):
                    window_text += " " + next_line

        sources = SOURCE_RE.findall(window_text)
        has_valid = False
        for src in sources:
            if FAKE_HOST_RE.search(src):
                defects.append(f"{path.name}:{ln}: 引用 [{ref_id}] 使用了範例／假網址：{src}")
            else:
                has_valid = True
                if src.lower().startswith(("http://", "https://")):
                    ref_urls.setdefault(ref_id, []).append(src)

        if ref_id not in ref_has_source:
            ref_has_source[ref_id] = has_valid
            ref_lines[ref_id] = ln
        else:
            ref_has_source[ref_id] = ref_has_source[ref_id] or has_valid

    if not ref_has_source:
        defects.append(
            f"{path.name}: 未偵測到任何編號參考文獻條目（格式應為 `- [1] ... https://...`）"
        )
    else:
        for ref_id in sorted(ref_has_source):
            if not ref_has_source[ref_id]:
                defects.append(
                    f"{path.name}:{ref_lines[ref_id]}: 參考文獻 [{ref_id}] 缺少真實來源（需含 http(s)://、doi:、arXiv: 或專利號）"
                )

    stats["refs"] = len(ref_has_source)
    if expected_count is not None and len(ref_has_source) < expected_count:
        defects.append(
            f"{path.name}: frontmatter 宣告 source_count={expected_count}，但實際僅核實到 {len(ref_has_source)} 筆編號來源"
        )

    # 3. Check in-text citations for orphan numbers
    valid_ids: Set[int] = set(ref_has_source.keys())
    cited_ids: Set[int] = set()
    for ln, line in body_lines:
        for m in INLINE_CITE_RE.finditer(line):
            cid = int(m.group(1))
            cited_ids.add(cid)
            if valid_ids and cid not in valid_ids:
                defects.append(
                    f"{path.name}:{ln}: 內文出現孤兒引用編號 [{cid}]（不在參考清單 {sorted(valid_ids)} 內）"
                )
    stats["cites"] = len(cited_ids)

    # 4. Check ghost placeholders
    for ln, line in body_lines:
        for label, pat in PLACEHOLDER_PATTERNS:
            if pat.search(line):
                defects.append(f"{path.name}:{ln}: 偵測到未完成佔位符 '{label}'")

    # 5. Structured KB checks (auto-enabled for literature-review notes or --strict-kb)
    tags_raw = fm.get("tags", "")
    is_kb_note = strict_kb or ("literature-review" in tags_raw.lower())
    if is_kb_note:
        has_survey_section = any(SURVEY_HEADING_RE.match(line) for _, line in body_lines)
        if not has_survey_section:
            defects.append(
                f"{path.name}: 結構化調研筆記缺少 Survey／綜述／限制與反例章節（需含如 `## 5. Survey 綜述與限制／反例提醒`）"
            )

        # Group each ### [k] paper card block and verify page/section evidence or 「原文未載」
        card_starts: List[Tuple[int, int, str]] = []
        for idx, (ln, line) in enumerate(body_lines):
            m = CARD_HEADING_RE.match(line)
            if m:
                card_starts.append((idx, ln, m.group(1)))

        for c_i, (start_idx, start_ln, ref_id_str) in enumerate(card_starts):
            end_idx = len(body_lines)
            for j in range(start_idx + 1, len(body_lines)):
                _, next_line = body_lines[j]
                if re.match(r"^\s*#{1,3}\s+", next_line):
                    end_idx = j
                    break
            card_block = "\n".join(line for _, line in body_lines[start_idx + 1 : end_idx])
            stats["cards_checked"] += 1
            if not EVIDENCE_RE.search(card_block):
                defects.append(
                    f"{path.name}:{start_ln}: 代表性論文精要卡片 [{ref_id_str}] 缺少頁碼／章節／圖表證據線索（如 p.5、Section 3、Table 1，或標註「原文未載」）"
                )

    # 6. Optional live URL check
    if check_urls and ref_urls:
        seen_urls: Set[str] = set()
        for ref_id in sorted(ref_urls):
            for url in ref_urls[ref_id]:
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                stats["urls_checked"] += 1
                err = probe_url(url, timeout=timeout)
                if err:
                    defects.append(
                        f"{path.name}: 參考文獻 [{ref_id}] URL 無法連線或失效（{err}）：{url}"
                    )

    return defects, stats


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify citations, source URLs, and schema of paper-research Markdown notes."
    )
    parser.add_argument("files", nargs="+", help="One or more Markdown note paths to verify")
    parser.add_argument(
        "--check-urls",
        action="store_true",
        help="Send HTTP HEAD/GET requests to verify source URLs are reachable (flags 404/DNS errors)",
    )
    parser.add_argument(
        "--strict-kb",
        action="store_true",
        help="Force structured KB checks (Survey/limitations section + page/section evidence in paper cards)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output machine-readable JSON report for Five-Layer Loop automation",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="Per-URL timeout in seconds when --check-urls is enabled (default: 10)",
    )
    args = parser.parse_args(argv)

    all_defects: List[str] = []
    file_reports: List[Dict[str, Any]] = []
    for raw_path in args.files:
        p = Path(raw_path).expanduser()
        defects, stats = verify_file(
            p,
            check_urls=args.check_urls,
            timeout=args.timeout,
            strict_kb=args.strict_kb,
        )
        file_reports.append({"file": str(p), "stats": stats, "defects": defects})
        if defects:
            all_defects.extend(defects)
        elif not args.as_json:
            extras: List[str] = []
            if stats["cards_checked"]:
                extras.append(f"精要卡片 {stats['cards_checked']} 張皆含證據")
            if args.check_urls:
                extras.append(f"已網路抽驗 {stats['urls_checked']} 條 URL")
            extra_str = f"（{'、'.join(extras)}）" if extras else ""
            print(
                f"[OK] {p.name}: 核實 {stats['refs']} 筆來源、內文引用 {stats['cites']} 個編號，零孤兒引用、零佔位符{extra_str}"
            )

    if args.as_json:
        payload = {
            "status": "FAIL" if all_defects else "PASS",
            "defect_count": len(all_defects),
            "defects": all_defects,
            "files": file_reports,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if all_defects else 0

    if all_defects:
        print("\n[FAIL] verify_citations 偵測到以下缺陷：", file=sys.stderr)
        for d in all_defects:
            print(f"  - {d}", file=sys.stderr)
        return 1

    print("\n[PASS] verify_citations 全部硬檢核通過")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
