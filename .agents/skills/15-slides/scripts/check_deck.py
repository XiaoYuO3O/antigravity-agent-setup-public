#!/usr/bin/env python3
"""Deterministic rubric checker for 15-slides deck.json specs (Python stdlib only).

Checks slides-rubric.md Hard Criteria H1-H7 so completion is decided by code
rather than self-claim.

Usage:
    python check_deck.py --spec output/deck.json
    python check_deck.py --spec output/deck.json --json
    python check_deck.py --spec output/deck.json --edu-mode
    python check_deck.py --spec output/deck.json --talk-mode   # 精簡投影片＋講稿

Exit code:
    0 = PASS (zero defects)
    1 = FAIL (one or more defects found)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

VALID_THEMES = {"sensebar-dark", "clean-light", "ocean-tech", "exec-report"}
VALID_LAYOUTS = {
    "title",
    "section",
    "bullets",
    "content",
    "cards",
    "two_column",
    "compare",
    "stat",
    "table",
    "exec_summary",
    "table_analysis",
    "process_caveat",
    "decision_summary",
    "full_image",
    "diagram",
}

TAG_NAMES = ("PASS", "FAIL", "WARN")
MARKUP_STRIP_RE = re.compile(
    r"\*\*|==|\[/?(?:PASS|FAIL|WARN)\]"
)
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("OpenAI/Stripe Secret Key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("GitHub Personal Access Token", re.compile(r"\bghp_[A-Za-z0-9]{20,}")),
    ("Private Key Block", re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY")),
]
PLACEHOLDER_RE = re.compile(r"(?:\bLorem ipsum\b|\bTBD\b|\bTODO\b|範例佔位文字|範例文字)", re.IGNORECASE)
EDU_PII_RE = re.compile(
    r"(?:\bstudent_name\b|\bstudentName\b|\breal_name\b|\brealName\b|"
    r"請輸入(?:學生)?真實姓名|收集(?:學生)?真實姓名|學生姓名\s*[:：]|真實姓名\s*[:：])",
    re.IGNORECASE,
)


def _iter_strings(obj: Any, path: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(obj, str):
        found.append((path, obj))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            found.extend(_iter_strings(item, f"{path}[{i}]"))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{path}.{k}" if path else str(k)
            found.extend(_iter_strings(v, sub))
    return found


def _check_balanced_tags(text: str) -> list[str]:
    issues: list[str] = []
    for tag in TAG_NAMES:
        opens = len(re.findall(rf"\[{tag}\]", text))
        closes = len(re.findall(rf"\[/{tag}\]", text))
        if opens != closes:
            issues.append(f"[{tag}] 標籤未成對閉合（開 {opens} / 關 {closes}）")
    return issues


def _strip_markup(text: str) -> str:
    return MARKUP_STRIP_RE.sub("", text).replace("\n", " ").strip()


# Talk mode (精簡投影片＋講稿): on-slide text budgets in visible characters.
# Calibrated on a deck the user approved (v7.4 professor briefing). Details belong in `notes`.
TALK_LIMITS = {
    "subtitle": 30,
    "footnote": 50,
    "callout_text": 40,
    "summary_items": 70,
    "conclusion_items": 32,
    "limit_items": 32,
    "decision_items": 32,
    "table_cell": 36,
    "table_cols": 5,
    "insights": 2,
    "insight_heading": 14,
    "insight_body": 40,
    "step_heading": 12,
    "step_body": 36,
    "kpi_label": 10,
    "kpi_detail": 14,
    "notes_min": 60,
}
# T7: the eyebrow tag names the topic only; "which feedback point this answers" lives in the talk script.
TAG_META_RE = re.compile(r"第\s*[0-9一二三四五六七八九十]+\s*點|老師細節|老師說|回應(?:老師|第)|審查意見")


def _check_talk_mode(prefix: str, layout: str, slide: dict[str, Any]) -> list[str]:
    """T1-T7: keep slides sparse and push the detail into speaker notes."""
    out: list[str] = []
    L = TALK_LIMITS

    def n(text: Any) -> int:
        return len(_strip_markup(str(text)))

    if layout not in ("title", "section", "full_image"):
        notes = slide.get("notes")
        if not isinstance(notes, str) or n(notes) < L["notes_min"]:
            out.append(f"T1: {prefix} 講者備忘稿 notes 少於 {L['notes_min']} 字；投影片拿掉的細節要寫進 notes。")
    for key in ("subtitle", "footnote", "callout_text"):
        if slide.get(key) and n(slide[key]) > L[key]:
            out.append(f"T2: {prefix} {key} {n(slide[key])} 字 > {L[key]}；縮成一句或移到 notes。")
    for key in ("summary_items", "conclusion_items", "limit_items", "decision_items"):
        for i, item in enumerate(slide.get(key) or [], start=1):
            if n(item) > L[key]:
                out.append(f"T3: {prefix} {key}[{i}] {n(item)} 字 > {L[key]}；只留結論，細節移到 notes。")
    rows = slide.get("rows") or []
    if rows and not slide.get("dense_table"):
        if len(slide.get("headers") or []) > L["table_cols"]:
            out.append(f"T4: {prefix} 表格 {len(slide['headers'])} 欄 > {L['table_cols']}；拿掉次要欄位。")
        for r, row in enumerate(rows, start=1):
            for c, cell in enumerate(row, start=1):
                if n(cell) > L["table_cell"]:
                    out.append(f"T4: {prefix} 表格第 {r} 列第 {c} 欄 {n(cell)} 字 > {L['table_cell']}；只留數字或短詞（必須完整列出時設 dense_table: true）。")
    insights = slide.get("insights") or []
    if len(insights) > L["insights"]:
        out.append(f"T5: {prefix} 解讀卡 {len(insights)} 張 > {L['insights']}；只留最重要的。")
    for i, ins in enumerate(insights, start=1):
        if n(ins.get("heading", "")) > L["insight_heading"]:
            out.append(f"T5: {prefix} insights[{i}].heading 超過 {L['insight_heading']} 字。")
        if n(ins.get("body", "")) > L["insight_body"]:
            out.append(f"T5: {prefix} insights[{i}].body 超過 {L['insight_body']} 字。")
    for i, st in enumerate(slide.get("steps") or [], start=1):
        if n(st.get("heading", "")) > L["step_heading"]:
            out.append(f"T6: {prefix} steps[{i}].heading 超過 {L['step_heading']} 字。")
        if n(st.get("body", "")) > L["step_body"]:
            out.append(f"T6: {prefix} steps[{i}].body 超過 {L['step_body']} 字。")
    tag = slide.get("tag")
    if isinstance(tag, str) and TAG_META_RE.search(tag):
        out.append(f"T7: {prefix} tag「{tag}」含回饋對照標記；tag 只寫主題，對照寫在講稿 feedback_map。")
    for i, k in enumerate(slide.get("kpis") or [], start=1):
        if n(k.get("label", "")) > L["kpi_label"]:
            out.append(f"T6: {prefix} kpis[{i}].label 超過 {L['kpi_label']} 字。")
        if n(k.get("detail", "")) > L["kpi_detail"]:
            out.append(f"T6: {prefix} kpis[{i}].detail 超過 {L['kpi_detail']} 字。")
    return out


def _resolve_asset(rel_or_abs: str, base_dir: Path) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (base_dir / p)


def check_deck_spec(
    spec_path: Path,
    max_title_len: int = 45,
    edu_mode: bool = False,
    talk_mode: bool = False,
) -> list[str]:
    """Return a list of human-readable defects. Empty list means PASS."""
    defects: list[str] = []

    if not spec_path.is_file():
        return [f"H1: 找不到簡報規格檔：{spec_path}"]

    try:
        raw = spec_path.read_text(encoding="utf-8")
        spec = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"H1: 無法解析 UTF-8 JSON：{exc}"]

    if not isinstance(spec, dict):
        return ["H1: deck.json 頂層必須是 JSON 物件（object）。"]

    # H1: theme & slides
    theme = spec.get("theme", "sensebar-dark")
    if not isinstance(theme, str) or theme not in VALID_THEMES:
        defects.append(
            f"H1: theme='{theme}' 不在允許清單 {sorted(VALID_THEMES)} 內。"
        )

    slides = spec.get("slides")
    if not isinstance(slides, list) or len(slides) == 0:
        defects.append("H1: 'slides' 必須為非空陣列。")
        return defects

    # H5: exec-report requires page_numbers = true
    if theme == "exec-report" and spec.get("page_numbers") is not True:
        defects.append("H5: theme 為 'exec-report' 時，頂層必須設定 \"page_numbers\": true。")

    base_dir = spec_path.parent.resolve()

    for idx, slide in enumerate(slides, start=1):
        prefix = f"第 {idx} 頁"
        if not isinstance(slide, dict):
            defects.append(f"H2: {prefix} 不是合法 JSON 物件。")
            continue

        layout = str(slide.get("layout", "bullets")).lower()
        if layout not in VALID_LAYOUTS:
            defects.append(f"H2: {prefix} layout='{layout}' 不受 build_pptx.py 支援。")
            continue

        # Title presence & length check (H2, H6)
        title = slide.get("title")
        if layout != "full_image":
            if not isinstance(title, str) or not title.strip():
                defects.append(f"H2: {prefix}（{layout}）缺少非空 title。")
            elif layout != "title":
                clean_title = _strip_markup(title)
                if len(clean_title) > max_title_len:
                    defects.append(
                        f"H6: {prefix} 標題過長（{len(clean_title)} 字 > 上限 {max_title_len} 字）：「{clean_title}」"
                    )

        # Layout-specific required fields & overflow checks (H2, H5, H6)
        if layout in ("bullets", "content"):
            items = slide.get("bullets") if "bullets" in slide else slide.get("items")
            if not isinstance(items, list) or len(items) == 0:
                defects.append(f"H2: {prefix}（{layout}）缺少非空 bullets/items 清單。")
            elif len(items) > 7:
                defects.append(f"H6: {prefix} bullets 數量過多（{len(items)} 條 > 上限 7 條）。")

        elif layout == "cards":
            cards = slide.get("cards")
            if not isinstance(cards, list) or len(cards) == 0:
                defects.append(f"H2: {prefix}（cards）缺少非空 cards 清單。")
            else:
                if len(cards) > 6:
                    defects.append(f"H6: {prefix} 卡片數過多（{len(cards)} 張 > 上限 6 張）。")
                for c_idx, card in enumerate(cards, start=1):
                    if not isinstance(card, dict) or not (card.get("heading") or card.get("title") or card.get("body")):
                        defects.append(f"H2: {prefix} 第 {c_idx} 張卡片缺少 heading/body。")
                    elif isinstance(card.get("icon"), str) and card["icon"].strip():
                        icon_path = _resolve_asset(card["icon"], base_dir)
                        if not icon_path.is_file():
                            defects.append(f"H3: {prefix} 第 {c_idx} 張卡片圖標檔不存在：{card['icon']}")

        elif layout in ("two_column", "compare"):
            left_items = slide.get("left_items") or (
                slide.get("left", {}).get("items") if isinstance(slide.get("left"), dict) else None
            )
            right_items = slide.get("right_items") or (
                slide.get("right", {}).get("items") if isinstance(slide.get("right"), dict) else None
            )
            if not (isinstance(left_items, list) and len(left_items) > 0):
                defects.append(f"H2: {prefix}（{layout}）缺少非空左欄內容（left_items / left.items）。")
            if not (isinstance(right_items, list) and len(right_items) > 0):
                defects.append(f"H2: {prefix}（{layout}）缺少非空右欄內容（right_items / right.items）。")

        elif layout == "stat":
            stats = slide.get("stats")
            if not isinstance(stats, list) or len(stats) == 0:
                defects.append(f"H2: {prefix}（stat）缺少非空 stats 清單。")
            elif len(stats) > 4:
                defects.append(f"H6: {prefix} stat 指標數過多（{len(stats)} 個 > 上限 4 個）。")

        elif layout in ("table", "table_analysis"):
            headers = slide.get("headers")
            rows = slide.get("rows")
            if not isinstance(headers, list) or len(headers) == 0:
                defects.append(f"H2: {prefix}（{layout}）缺少非空 headers。")
            elif len(headers) > 6:
                defects.append(f"H6: {prefix} 表格欄數過多（{len(headers)} 欄 > 上限 6 欄）。")
            if not isinstance(rows, list) or len(rows) == 0:
                defects.append(f"H2: {prefix}（{layout}）缺少非空 rows。")
            else:
                if len(rows) > 8:
                    defects.append(f"H6: {prefix} 表格列數過多（{len(rows)} 列 > 上限 8 列）。")
                if isinstance(headers, list) and len(headers) > 0:
                    for r_idx, row in enumerate(rows, start=1):
                        if not isinstance(row, list) or len(row) != len(headers):
                            defects.append(
                                f"H2: {prefix} 表格第 {r_idx} 列欄數（{len(row) if isinstance(row, list) else 'N/A'}）與表頭（{len(headers)}）不一致。"
                            )
                h_rows = slide.get("highlight_rows")
                if h_rows is not None:
                    if not isinstance(h_rows, list) or any(
                        not isinstance(r, int) or r < 0 or r >= len(rows) for r in h_rows
                    ):
                        defects.append(
                            f"H5: {prefix} highlight_rows={h_rows} 索引越界（合法範圍 0..{len(rows) - 1}）。"
                        )
            if layout == "table_analysis":
                insights = slide.get("insights")
                if not isinstance(insights, list) or len(insights) == 0:
                    defects.append(f"H2: {prefix}（table_analysis）缺少右側非空 insights 解讀卡。")

        elif layout == "exec_summary":
            kpis = slide.get("kpis")
            summary_items = slide.get("summary_items")
            if not isinstance(kpis, list) or len(kpis) == 0:
                defects.append(f"H2: {prefix}（exec_summary）缺少非空 kpis。")
            elif len(kpis) > 4:
                defects.append(f"H6: {prefix} exec_summary KPI 過多（{len(kpis)} 顆 > 上限 4 顆）。")
            if not isinstance(summary_items, list) or len(summary_items) == 0:
                defects.append(f"H2: {prefix}（exec_summary）缺少非空 summary_items。")

        elif layout == "process_caveat":
            steps = slide.get("steps")
            if not isinstance(steps, list) or len(steps) == 0:
                defects.append(f"H2: {prefix}（process_caveat）缺少非空 steps。")
            elif len(steps) > 5:
                defects.append(f"H6: {prefix} process_caveat 步驟過多（{len(steps)} 步 > 上限 5 步）。")

        elif layout == "decision_summary":
            has_any = any(
                isinstance(slide.get(k), list) and len(slide.get(k)) > 0
                for k in ("conclusion_items", "limit_items", "decision_items")
            )
            if not has_any:
                defects.append(
                    f"H2: {prefix}（decision_summary）至少須有一組非空 conclusion_items / limit_items / decision_items。"
                )

        elif layout in ("full_image", "diagram"):
            img = slide.get("image")
            if not isinstance(img, str) or not img.strip():
                defects.append(f"H2: {prefix}（{layout}）缺少 image 路徑。")

        if talk_mode:
            defects.extend(_check_talk_mode(prefix, layout, slide))

        # H3: Check slide-level image references
        for img_key in ("bg_image", "background_image", "image"):
            val = slide.get(img_key)
            if isinstance(val, str) and val.strip():
                asset_path = _resolve_asset(val, base_dir)
                if not asset_path.is_file():
                    defects.append(f"H3: {prefix} 參考圖片不存在（{img_key}）：{val}")

    # H4, H7: String-wide tag balance, secret scan, placeholder & edu PII scan
    for field_path, text in _iter_strings(spec):
        for tag_issue in _check_balanced_tags(text):
            defects.append(f"H4: 欄位 {field_path} {tag_issue}")
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                defects.append(f"H7: 欄位 {field_path} 疑含敏感機密（{label}），嚴禁寫入簡報。")
        if PLACEHOLDER_RE.search(text):
            defects.append(f"H2/S4: 欄位 {field_path} 殘留未替換佔位文字（TODO/TBD/Lorem ipsum）。")
        if edu_mode and EDU_PII_RE.search(text):
            defects.append(
                f"H7: 欄位 {field_path} 違反教育去識別化紅線（含學生真實姓名欄位），應改為班級＋座號。"
            )

    return defects


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Deterministic rubric checker for 15-slides deck.json")
    parser.add_argument("--spec", required=True, type=Path, help="Path to deck.json")
    parser.add_argument("--max-title-len", type=int, default=45, help="Max non-cover title length (default: 45)")
    parser.add_argument("--edu-mode", action="store_true", help="Enable strict student de-identification check")
    parser.add_argument("--talk-mode", action="store_true", help="精簡投影片＋講稿模式：檢查每頁字數預算、notes 與 tag（T1–T7）")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    defects = check_deck_spec(
        args.spec, max_title_len=args.max_title_len, edu_mode=args.edu_mode, talk_mode=args.talk_mode
    )
    passed = len(defects) == 0

    if args.json:
        print(json.dumps({"spec": str(args.spec), "passed": passed, "defects": defects}, ensure_ascii=False, indent=2))
    else:
        if passed:
            print(f"[PASS] {args.spec} 通過 15-slides 全部硬檢核（0 項缺陷）。")
        else:
            print(f"[FAIL] {args.spec} 檢出 {len(defects)} 項缺陷：")
            for i, d in enumerate(defects, start=1):
                print(f"  {i}. {d}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
