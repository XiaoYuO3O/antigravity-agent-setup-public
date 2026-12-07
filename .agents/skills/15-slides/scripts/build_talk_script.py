#!/usr/bin/env python3
"""Generate the companion speaker script (講稿與名詞解釋 .md) from a talk-mode deck.json.

Talk mode = slides keep only title + key numbers + one-line takeaway; every detail that was
cut from a slide lives in that slide's `notes` (spoken script). This script turns the deck
into one Markdown file the presenter can rehearse from (Python stdlib only).

Optional deck.json fields it reads (build_pptx.py ignores them):
  top level:
    "talk_title":    str                      # heading of the .md (default: "<first title> 講稿")
    "talk_intro":    [str, ...]               # lines shown under the heading
    "feedback_map":  [{"req", "page", "status"}, ...]   # 回饋要求 → 頁碼 對照表
    "talk_cautions": [str, ...]               # 被問到要照實說的地方（估計值、單次實測…）
    "wording_changes": [{"from", "to", "why"}, ...]      # AI 用詞改寫對照
  per slide:
    "notes":       str                        # 講稿本體（\\n 分段）
    "talk_moved":  str | [str, ...]           # 從投影片拿掉、改用講的內容
    "terms":       [{"term", "explain"}, ...] # 名詞白話解釋
    "qa":          [{"q", "a"}, ...]          # 老師／聽眾可能問 + 回答

Usage:
    python build_talk_script.py --spec output/deck.json --output output/講稿.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

MARKUP_RE = re.compile(r"\[/?(?:PASS|FAIL|WARN)\]|==")


def clean(text: Any) -> str:
    return MARKUP_RE.sub("", str(text)).strip()


def as_list(val: Any) -> list[str]:
    if not val:
        return []
    return [val] if isinstance(val, str) else [str(v) for v in val]


def render(spec: dict[str, Any], deck_name: str) -> str:
    slides = spec.get("slides", [])
    first_title = clean(slides[0].get("title", "簡報")) if slides else "簡報"
    out: list[str] = [f"# {spec.get('talk_title') or first_title + '：逐頁講稿與名詞解釋'}", ""]
    out.append(f"> 對應 `{deck_name}`（{len(slides)} 頁）。投影片只留重點，細節照下面的講稿用說的；講稿也已放在 PPT 備忘稿。")
    for line in as_list(spec.get("talk_intro")):
        out.append(f"> {line}")
    out.append("")

    fmap = spec.get("feedback_map") or []
    if fmap:
        out += ["## 0. 回饋要求對到哪一頁", "", "| 要求 | 頁 | 狀態 |", "| :--- | :---: | :--- |"]
        for row in fmap:
            out.append(f"| {clean(row.get('req', ''))} | {clean(row.get('page', ''))} | {clean(row.get('status', ''))} |")
        out.append("")
    cautions = as_list(spec.get("talk_cautions"))
    if cautions:
        out += ["## 被問到要照實說的地方", ""] + [f"- {clean(c)}" for c in cautions] + [""]
    out += ["---", ""]

    for idx, slide in enumerate(slides, start=1):
        title = clean(slide.get("title", "")) or clean(slide.get("tag", "")) or f"第 {idx} 頁"
        out += [f"## 第 {idx} 頁：{title}", ""]
        moved = as_list(slide.get("talk_moved"))
        if moved:
            out.append("- **從投影片拿掉、改用講的**：" + "；".join(clean(m) for m in moved))
            out.append("")
        notes = str(slide.get("notes", "")).strip()
        if notes:
            out += ["**講稿**", ""]
            paras = [p.strip() for p in notes.split("\n") if p.strip()]
            out.append("\n>\n".join(f"> {p}" for p in paras))
            out.append("")
        terms = slide.get("terms") or []
        if terms:
            out += ["**名詞**", ""]
            out += [f"- **{clean(t.get('term', ''))}**：{clean(t.get('explain', ''))}" for t in terms]
            out.append("")
        qa = slide.get("qa") or []
        if qa:
            out += ["**可能被問**", ""]
            for item in qa:
                out.append(f"- **問**：{clean(item.get('q', ''))}")
                out.append(f"  - **答**：{clean(item.get('a', ''))}")
            out.append("")

    changes = spec.get("wording_changes") or []
    if changes:
        out += ["---", "", "## 用詞改寫對照", "", "| 原本 | 改成 | 原因 |", "| :--- | :--- | :--- |"]
        for c in changes:
            out.append(f"| {clean(c.get('from', ''))} | {clean(c.get('to', ''))} | {clean(c.get('why', ''))} |")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Build 講稿 markdown from a talk-mode deck.json")
    ap.add_argument("--spec", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--deck-name", default=None, help="pptx file name shown in the header")
    args = ap.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    missing = [i for i, s in enumerate(spec.get("slides", []), 1)
               if s.get("layout") not in ("title", "section") and not str(s.get("notes", "")).strip()]
    md = render(spec, args.deck_name or args.spec.with_suffix(".pptx").name)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(md, encoding="utf-8")
    print(f"[OK] 講稿 -> {args.output}")
    if missing:
        print(f"[WARN] 這些頁沒有 notes 講稿：{missing}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
