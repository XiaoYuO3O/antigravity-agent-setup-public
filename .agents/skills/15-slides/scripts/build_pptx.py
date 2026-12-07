"""Build editable 16:9 PowerPoint (.pptx) decks and slice icon sprite sheets.

Usage:
    uv run --with python-pptx --with pillow python build_pptx.py slice-grid \
        --input sheet.png --rows 2 --cols 3 --out-dir icons/ --prefix icon

    uv run --with python-pptx --with pillow python build_pptx.py build \
        --spec deck.json --output presentation.pptx
"""

from __future__ import annotations

import argparse
from collections import deque
from io import BytesIO
import json
import math
from pathlib import Path
import re
import sys
from typing import Any
import unicodedata

from PIL import Image, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt


SLIDE_WIDTH_IN = 13.333
SLIDE_HEIGHT_IN = 7.5
DEFAULT_FONT = "Noto Sans TC"

THEMES: dict[str, dict[str, str]] = {
    "sensebar-dark": {
        "bg": "#0F172A",
        "card_bg": "#1E293B",
        "card_border": "#334155",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "accent": "#FB923C",
        "highlight": "#FACC15",
        "pass": "#4ADE80",
        "fail": "#F87171",
        "warn": "#FBBF24",
        "table_header": "#1E3A5F",
        "table_header_text": "#FFFFFF",
        "table_alt": "#162032",
        "table_highlight": "#1E293B",
        "callout_bg": "#1E293B",
        "scrim": "#090D16",
    },
    "clean-light": {
        "bg": "#F8FAFC",
        "card_bg": "#FFFFFF",
        "card_border": "#CBD5E1",
        "text": "#0F172A",
        "muted": "#475569",
        "accent": "#EA580C",
        "highlight": "#0284C7",
        "pass": "#15803D",
        "fail": "#B91C1C",
        "warn": "#C2410C",
        "table_header": "#1E3A8A",
        "table_header_text": "#FFFFFF",
        "table_alt": "#F1F5F9",
        "table_highlight": "#EFF6FF",
        "callout_bg": "#FFF7ED",
        "scrim": "#F8FAFC",
    },
    "exec-report": {
        "bg": "#FFFFFF",
        "card_bg": "#F8FAFC",
        "card_border": "#CBD5E1",
        "text": "#0F172A",
        "muted": "#475569",
        "accent": "#1E3A8A",
        "highlight": "#EA580C",
        "pass": "#15803D",
        "fail": "#B91C1C",
        "warn": "#C2410C",
        "table_header": "#1E3A8A",
        "table_header_text": "#FFFFFF",
        "table_alt": "#F8FAFC",
        "table_highlight": "#EFF6FF",
        "callout_bg": "#FFFBEB",
        "scrim": "#FFFFFF",
    },
    "ocean-tech": {
        "bg": "#0B132B",
        "card_bg": "#1C2541",
        "card_border": "#3A506B",
        "text": "#F1F5F9",
        "muted": "#93C5FD",
        "accent": "#38BDF8",
        "highlight": "#FBBF24",
        "pass": "#34D399",
        "fail": "#FB7185",
        "warn": "#FBBF24",
        "table_header": "#274060",
        "table_header_text": "#FFFFFF",
        "table_alt": "#141D35",
        "table_highlight": "#1E3352",
        "callout_bg": "#1C2541",
        "scrim": "#070D1F",
    },
}

MARKUP_PATTERN = re.compile(
    r"(\*\*.*?\*\*|==.*?==|\[PASS\].*?\[/PASS\]|\[FAIL\].*?\[/FAIL\]|\[WARN\].*?\[/WARN\])"
)
MARKER_STRIP_PATTERN = re.compile(r"\*\*|==|\[/?(?:PASS|FAIL|WARN)\]")

# --- Text-fit estimation (PowerPoint never re-flows python-pptx output, so we estimate) ---
# Natural single-spaced line height measured in PowerPoint renders (Noto Sans TC): ~1.2 em.
LINE_HEIGHT_EM = 1.22
# Wrapping breaks at word/punctuation boundaries, so real lines are slightly wider than glyph sums.
WRAP_SLACK = 1.04
TEXTBOX_MARGIN_X_IN = 0.10  # make_textbox left+right margins
TEXTBOX_MARGIN_Y_IN = 0.06
CELL_MARGIN_X_IN = 0.08
CELL_MARGIN_Y_IN = 0.04


def visible_text(text: Any) -> str:
    return MARKER_STRIP_PATTERN.sub("", str(text))


def _char_em(ch: str) -> float:
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 1.0
    if ch.isupper() or ch.isdigit():
        return 0.58
    if ch == " ":
        return 0.28
    return 0.48


def estimate_lines(text: Any, font_size: float, width_in: float) -> int:
    width_pt = max(width_in, 0.1) * 72.0
    total = 0
    for segment in visible_text(text).split("\n"):
        seg_pt = sum(_char_em(ch) for ch in segment) * font_size * WRAP_SLACK
        total += max(1, math.ceil(seg_pt / width_pt))
    return total


def estimate_height_in(text: Any, font_size: float, width_in: float, line_spacing: float = 1.0) -> float:
    return estimate_lines(text, font_size, width_in) * font_size * LINE_HEIGHT_EM * line_spacing / 72.0


def estimate_paragraphs_height_in(
    items: list[Any], font_size: float, width_in: float, line_spacing: float, space_after_pt: float
) -> float:
    h = sum(estimate_height_in(it, font_size, width_in, line_spacing) for it in items)
    return h + space_after_pt * max(len(items) - 1, 0) / 72.0


def fit_font_size(
    items: list[Any],
    base_size: int,
    min_size: int,
    width_in: float,
    height_in: float,
    line_spacing: float,
    space_after_pt: float = 0.0,
) -> int:
    """Largest font size (<= base_size, >= min_size) whose estimated height fits the box."""
    inner_w = width_in - TEXTBOX_MARGIN_X_IN
    inner_h = height_in - TEXTBOX_MARGIN_Y_IN
    size = base_size
    while size > min_size:
        spacing_scaled = space_after_pt * size / base_size
        if estimate_paragraphs_height_in(items, size, inner_w, line_spacing, spacing_scaled) <= inner_h:
            break
        size -= 1
    if size == min_size:
        need = estimate_paragraphs_height_in(items, size, inner_w, line_spacing, space_after_pt * size / base_size)
        if need > inner_h:
            print(f"[WARN] 文字估計高度 {need:.2f} in 超出框高 {inner_h:.2f} in（已縮至 {min_size}pt），請精簡內容", file=sys.stderr)
    return size


def set_hanging_bullet(paragraph: Any, char: str, indent_in: float, color_hex: str | None = None) -> None:
    """Native PowerPoint bullet with hanging indent so wrapped lines align with the first text character."""
    pPr = paragraph._p.get_or_add_pPr()
    emu = int(Inches(indent_in))
    pPr.set("marL", str(emu))
    pPr.set("indent", str(-emu))
    for tag in ("a:buClr", "a:buFont", "a:buNone", "a:buChar", "a:buAutoNum"):
        for old in pPr.findall(qn(tag)):
            pPr.remove(old)
    if color_hex:
        bu_clr = OxmlElement("a:buClr")
        srgb = OxmlElement("a:srgbClr")
        srgb.set("val", color_hex.lstrip("#").upper())
        bu_clr.append(srgb)
        pPr.append(bu_clr)
    bu_char = OxmlElement("a:buChar")
    bu_char.set("char", char)
    pPr.append(bu_char)


def add_bullet_paragraphs(
    tf: Any,
    items: list[Any],
    bullet: str,
    font_name: str,
    font_size: int,
    palette: dict[str, str],
    line_spacing: float,
    space_after_pt: float,
    base_color_key: str = "text",
    bullet_color_key: str = "accent",
) -> None:
    indent_in = max(0.22, font_size * 1.25 / 72.0)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after_pt)
        p.line_spacing = line_spacing
        add_formatted_runs(p, str(item), font_name, font_size, palette, base_color_key)
        set_hanging_bullet(p, bullet, indent_in, palette.get(bullet_color_key))


def strip_note_prefix(text: Any) -> str:
    return re.sub(r"^\s*(?:註|注|Note)\s*[:：]\s*", "", str(text))


def hex_to_rgb(hex_color: str) -> RGBColor:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")
    return RGBColor(int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def set_shape_alpha(shape: Any, alpha_float: float) -> None:
    """Apply OOXML transparency (0.0 transparent .. 1.0 opaque) to a solid fill shape."""
    alpha_clamped = max(0.0, min(1.0, alpha_float))
    alpha_val = str(int(round(alpha_clamped * 100000)))
    sp_pr = shape._element.spPr
    solid_fill = sp_pr.find(qn("a:solidFill"))
    if solid_fill is None:
        return
    srgb = solid_fill.find(qn("a:srgbClr"))
    if srgb is None:
        return
    existing = srgb.find(qn("a:alpha"))
    if existing is not None:
        srgb.remove(existing)
    alpha_el = OxmlElement("a:alpha")
    alpha_el.set("val", alpha_val)
    srgb.append(alpha_el)


def resolve_theme(spec: dict[str, Any]) -> dict[str, str]:
    theme_name = spec.get("theme", "sensebar-dark")
    if theme_name not in THEMES:
        available = ", ".join(sorted(THEMES))
        raise ValueError(f"Unknown theme '{theme_name}'. Available: {available}")
    palette = dict(THEMES[theme_name])
    overrides = spec.get("colors", {})
    if isinstance(overrides, dict):
        palette.update({k: str(v) for k, v in overrides.items() if k in palette})
    return palette


def resolve_asset_path(raw_path: str | None, base_dir: Path) -> Path | None:
    if not raw_path:
        return None
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    rel = (base_dir / candidate).resolve()
    if rel.exists():
        return rel
    return candidate.resolve()


def prepare_cover_image(image_path: Path, target_w_px: int = 1920, target_h_px: int = 1080) -> BytesIO:
    """Center-crop and resize an image to exact 16:9 widescreen dimensions in memory."""
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        fitted = ImageOps.fit(rgb, (target_w_px, target_h_px), method=Image.Resampling.LANCZOS)
        buf = BytesIO()
        fitted.save(buf, format="PNG")
        buf.seek(0)
        return buf


def add_picture_fit(slide: Any, image_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    """Insert an image preserving aspect ratio, centered inside (left, top, max_w, max_h) inches."""
    with Image.open(image_path) as img:
        w_px, h_px = img.size
    if w_px <= 0 or h_px <= 0:
        return
    box_ratio = max_w / max_h
    img_ratio = w_px / h_px
    if img_ratio >= box_ratio:
        draw_w = max_w
        draw_h = max_w / img_ratio
    else:
        draw_h = max_h
        draw_w = max_h * img_ratio
    draw_x = left + (max_w - draw_w) / 2.0
    draw_y = top + (max_h - draw_h) / 2.0
    slide.shapes.add_picture(str(image_path), Inches(draw_x), Inches(draw_y), Inches(draw_w), Inches(draw_h))


def _parse_token(token: str, palette: dict[str, str], base_rgb: RGBColor, base_bold: bool) -> tuple[str, RGBColor, bool]:
    if token.startswith("**") and token.endswith("**") and len(token) > 4:
        return token[2:-2], hex_to_rgb(palette["accent"]), True
    if token.startswith("==") and token.endswith("==") and len(token) > 4:
        return token[2:-2], hex_to_rgb(palette["highlight"]), True
    if token.startswith("[PASS]") and token.endswith("[/PASS]"):
        return token[6:-7], hex_to_rgb(palette["pass"]), True
    if token.startswith("[FAIL]") and token.endswith("[/FAIL]"):
        return token[6:-7], hex_to_rgb(palette["fail"]), True
    if token.startswith("[WARN]") and token.endswith("[/WARN]"):
        return token[6:-7], hex_to_rgb(palette["warn"]), True
    return token, base_rgb, base_bold


def add_formatted_runs(
    paragraph: Any,
    text: str,
    font_name: str,
    font_size: int,
    palette: dict[str, str],
    base_color_key: str = "text",
    base_bold: bool = False,
) -> None:
    """Parse **accent**, ==highlight==, and [PASS/FAIL/WARN] markers into styled PowerPoint runs."""
    base_rgb = hex_to_rgb(palette[base_color_key])
    tokens = MARKUP_PATTERN.split(str(text))
    wrote_any = False
    for token in tokens:
        if not token:
            continue
        content, color, bold = _parse_token(token, palette, base_rgb, base_bold)
        run = paragraph.add_run()
        run.text = content
        run.font.name = font_name
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = color
        wrote_any = True

    if not wrote_any:
        run = paragraph.add_run()
        run.text = ""


def make_textbox(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
) -> Any:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    return tf


def add_rounded_card(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    palette: dict[str, str],
    fill_key: str = "card_bg",
    border_key: str = "card_border",
) -> Any:
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = hex_to_rgb(palette[fill_key])
    shape.line.color.rgb = hex_to_rgb(palette[border_key])
    shape.line.width = Pt(1.25)
    return shape


def apply_background(slide: Any, slide_spec: dict[str, Any], palette: dict[str, str], base_dir: Path) -> None:
    bg_fill = slide.background.fill
    bg_fill.solid()
    bg_fill.fore_color.rgb = hex_to_rgb(palette["bg"])

    bg_path = resolve_asset_path(slide_spec.get("bg_image") or slide_spec.get("background_image"), base_dir)
    if bg_path and bg_path.exists():
        img_stream = prepare_cover_image(bg_path)
        slide.shapes.add_picture(img_stream, Inches(0), Inches(0), Inches(SLIDE_WIDTH_IN), Inches(SLIDE_HEIGHT_IN))

        overlay_alpha = float(slide_spec.get("bg_overlay_alpha", 0.55))
        if overlay_alpha > 0:
            scrim = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Inches(0),
                Inches(0),
                Inches(SLIDE_WIDTH_IN),
                Inches(SLIDE_HEIGHT_IN),
            )
            scrim.fill.solid()
            scrim.fill.fore_color.rgb = hex_to_rgb(palette["scrim"])
            scrim.line.fill.background()
            set_shape_alpha(scrim, overlay_alpha)


def add_page_number(slide: Any, slide_idx: int, total_slides: int, palette: dict[str, str], font_name: str) -> None:
    tf = make_textbox(slide, 11.4, 7.05, 1.35, 0.32, anchor=MSO_ANCHOR.MIDDLE)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    add_formatted_runs(p, f"{slide_idx} / {total_slides}", font_name, 11, palette, "muted")


def add_header_block(slide: Any, slide_spec: dict[str, Any], palette: dict[str, str], font_name: str) -> float:
    """Render optional eyebrow tag + slide title + accent bar + optional subtitle; return content top Y."""
    tag = slide_spec.get("tag")
    title_top = 0.42
    if tag:
        tf_tag = make_textbox(slide, 0.75, 0.30, 11.8, 0.34)
        add_formatted_runs(tf_tag.paragraphs[0], str(tag), font_name, 13, palette, "accent", base_bold=True)
        title_top = 0.62

    title_text = slide_spec.get("title", "")
    # Keep the title on one line (the accent bar and subtitle sit right under it): shrink 28pt → 22pt.
    title_size = 28
    while title_size > 22 and estimate_lines(title_text, title_size, 11.8 - TEXTBOX_MARGIN_X_IN) > 1:
        title_size -= 1
    if estimate_lines(title_text, title_size, 11.8 - TEXTBOX_MARGIN_X_IN) > 1:
        print(f"[WARN] 標題縮到 {title_size}pt 仍超過一行，請縮短：{visible_text(title_text)}", file=sys.stderr)
    tf_title = make_textbox(slide, 0.75, title_top, 11.8, 0.68, anchor=MSO_ANCHOR.MIDDLE)
    add_formatted_runs(tf_title.paragraphs[0], title_text, font_name, title_size, palette, "text", base_bold=True)

    bar_top = title_top + 0.66
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.75), Inches(bar_top), Inches(1.2), Inches(0.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = hex_to_rgb(palette["accent"])
    bar.line.fill.background()

    next_top = bar_top + 0.18
    subtitle = slide_spec.get("subtitle")
    if subtitle:
        tf_sub = make_textbox(slide, 0.75, next_top, 11.8, 0.45)
        add_formatted_runs(tf_sub.paragraphs[0], str(subtitle), font_name, 15, palette, "muted")
        next_top += 0.50
    else:
        next_top += 0.08
    return next_top


def _populate_table(
    slide: Any,
    left: float,
    top: float,
    width: float,
    max_height: float,
    headers: list[Any],
    rows: list[list[Any]],
    highlight_rows: set[int],
    palette: dict[str, str],
    font_name: str,
    header_size: int = 15,
    cell_size: int = 13,
) -> float:
    """Render a styled native table and return its (estimated) bottom Y coordinate in inches.

    PowerPoint grows rows to fit wrapped text when it opens the file, so a fixed table height
    under-reports the real bottom and later shapes (footnotes) overlap. We size columns by
    content, estimate each row's wrapped height, and shrink fonts until the table fits.
    """
    if not headers:
        return top
    n_rows = 1 + len(rows)
    n_cols = len(headers)
    grid: list[list[str]] = [[str(h) for h in headers]] + [
        [str(row[c]) if c < len(row) else "" for c in range(n_cols)] for row in rows
    ]

    # Column widths proportional to sqrt(content width), with a floor so no column starves.
    weights = []
    for c in range(n_cols):
        col_chars = max(sum(_char_em(ch) for ch in visible_text(grid[r][c])) for r in range(n_rows))
        weights.append(max(col_chars, 4.0) ** 0.5)
    total_w = sum(weights)
    floor = 0.6 / n_cols
    fracs = [max(w / total_w, floor) for w in weights]
    norm = sum(fracs)
    col_widths = [width * f / norm for f in fracs]

    min_row_h = 0.36

    def row_heights(h_size: int, c_size: int) -> list[float]:
        heights = []
        for r in range(n_rows):
            size = h_size if r == 0 else c_size
            cell_hs = [
                estimate_height_in(grid[r][c], size, col_widths[c] - 2 * CELL_MARGIN_X_IN) + 2 * CELL_MARGIN_Y_IN
                for c in range(n_cols)
            ]
            heights.append(max(min_row_h, max(cell_hs)))
        return heights

    # Sparse tables read better with larger type: start up to 17pt and shrink until it fits.
    h_size, c_size = max(header_size, 16), max(cell_size, 17)
    heights = row_heights(h_size, c_size)
    while sum(heights) > max_height and c_size > 10:
        c_size -= 1
        h_size = max(c_size, h_size - 1)
        heights = row_heights(h_size, c_size)
    # Spread spare vertical room so short tables still look airy (capped per row).
    spare = max_height - sum(heights)
    if spare > 0:
        bonus = min(spare / n_rows, 0.30)
        heights = [h + bonus for h in heights]
    if sum(heights) > max_height:
        print(f"[WARN] 表格估計高度 {sum(heights):.2f} in 超出可用 {max_height:.2f} in，請精簡表格文字", file=sys.stderr)
    header_size, cell_size = h_size, c_size
    table_h = sum(heights)

    table_shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(table_h))
    table = table_shape.table
    for c, cw in enumerate(col_widths):
        table.columns[c].width = Inches(cw)
    for r, rh in enumerate(heights):
        table.rows[r].height = Inches(rh)
    for r in range(n_rows):
        for c in range(n_cols):
            cell = table.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(CELL_MARGIN_X_IN)
            cell.margin_top = cell.margin_bottom = Inches(CELL_MARGIN_Y_IN)

    for c_idx, h_text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = hex_to_rgb(palette["table_header"])
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = ""
        add_formatted_runs(p, str(h_text), font_name, header_size, palette, "table_header_text", base_bold=True)

    for r_idx, row in enumerate(rows, start=1):
        data_idx = r_idx - 1
        if data_idx in highlight_rows:
            bg_key = "table_highlight"
        elif r_idx % 2 == 0:
            bg_key = "table_alt"
        else:
            bg_key = "card_bg"
        for c_idx in range(n_cols):
            cell_text = str(row[c_idx]) if c_idx < len(row) else ""
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = hex_to_rgb(palette[bg_key])
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = ""
            add_formatted_runs(p, cell_text, font_name, cell_size, palette, "text", base_bold=(data_idx in highlight_rows and c_idx == 0))

    return top + table_h


def _add_callout_bar(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    label: str | None,
    text: str,
    tone: str,
    palette: dict[str, str],
    font_name: str,
) -> None:
    tone_key = tone if tone in ("accent", "highlight", "pass", "fail", "warn", "muted") else "warn"
    add_rounded_card(slide, left, top, width, height, palette, fill_key="callout_bg", border_key=tone_key)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(0.1), Inches(height))
    strip.fill.solid()
    strip.fill.fore_color.rgb = hex_to_rgb(palette[tone_key])
    strip.line.fill.background()

    tf = make_textbox(slide, left + 0.22, top + 0.06, width - 0.35, height - 0.12, anchor=MSO_ANCHOR.MIDDLE)
    p = tf.paragraphs[0]
    p.line_spacing = 1.2
    if label:
        add_formatted_runs(p, f"{label}：", font_name, 14, palette, tone_key, base_bold=True)
    add_formatted_runs(p, text, font_name, 14, palette, "text")


def render_title_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    tag = spec.get("tag")
    if tag:
        tf_tag = make_textbox(slide, 1.2, 1.55, 10.9, 0.45)
        p_tag = tf_tag.paragraphs[0]
        p_tag.alignment = PP_ALIGN.CENTER
        add_formatted_runs(p_tag, str(tag), font_name, 16, palette, "accent", base_bold=True)

    tf_title = make_textbox(slide, 1.0, 2.15, 11.333, 1.8, anchor=MSO_ANCHOR.MIDDLE)
    p_title = tf_title.paragraphs[0]
    p_title.alignment = PP_ALIGN.CENTER
    add_formatted_runs(p_title, spec.get("title", "簡報標題"), font_name, 44, palette, "text", base_bold=True)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.66), Inches(4.15), Inches(2.0), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = hex_to_rgb(palette["accent"])
    bar.line.fill.background()

    subtitle = spec.get("subtitle")
    if subtitle:
        tf_sub = make_textbox(slide, 1.4, 4.4, 10.5, 0.9)
        p_sub = tf_sub.paragraphs[0]
        p_sub.alignment = PP_ALIGN.CENTER
        add_formatted_runs(p_sub, subtitle, font_name, 20, palette, "muted")

    footer = spec.get("footer")
    if footer:
        tf_foot = make_textbox(slide, 1.4, 6.45, 10.5, 0.45)
        p_foot = tf_foot.paragraphs[0]
        p_foot.alignment = PP_ALIGN.CENTER
        add_formatted_runs(p_foot, footer, font_name, 14, palette, "muted")


def render_section_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    tag = spec.get("tag")
    if tag:
        tf_tag = make_textbox(slide, 1.0, 2.2, 11.3, 0.45)
        add_formatted_runs(tf_tag.paragraphs[0], str(tag), font_name, 16, palette, "accent", base_bold=True)

    tf_title = make_textbox(slide, 1.0, 2.75, 11.3, 1.5, anchor=MSO_ANCHOR.MIDDLE)
    add_formatted_runs(tf_title.paragraphs[0], spec.get("title", ""), font_name, 40, palette, "text", base_bold=True)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.0), Inches(4.35), Inches(2.2), Inches(0.07))
    bar.fill.solid()
    bar.fill.fore_color.rgb = hex_to_rgb(palette["highlight"])
    bar.line.fill.background()

    subtitle = spec.get("subtitle")
    if subtitle:
        tf_sub = make_textbox(slide, 1.0, 4.65, 10.5, 1.0)
        add_formatted_runs(tf_sub.paragraphs[0], subtitle, font_name, 20, palette, "muted")


def render_bullets_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, base_dir: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    img_path = resolve_asset_path(spec.get("image"), base_dir)
    has_image = bool(img_path and img_path.exists())

    text_width = 7.1 if has_image else 11.8
    items = spec.get("items", [])
    box_h = 6.85 - content_top
    size = fit_font_size(items, 19, 13, text_width - 0.3, box_h, 1.25, 14)
    tf = make_textbox(slide, 0.75, content_top, text_width, box_h)
    add_bullet_paragraphs(tf, items, "▸", font_name, size, palette, 1.25, 14 * size / 19)

    if has_image and img_path is not None:
        add_rounded_card(slide, 8.15, content_top, 4.4, 6.65 - content_top, palette)
        add_picture_fit(slide, img_path, 8.3, content_top + 0.15, 4.1, 6.35 - content_top)


def render_cards_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, base_dir: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    cards = spec.get("cards", [])
    if not cards:
        return

    count = min(len(cards), 4)
    total_w = 11.833
    gap = 0.28
    card_w = (total_w - gap * (count - 1)) / count
    card_h = 6.85 - content_top

    for idx, card in enumerate(cards[:4]):
        left = 0.75 + idx * (card_w + gap)
        add_rounded_card(slide, left, content_top, card_w, card_h, palette)

        inner_top = content_top + 0.24
        icon_path = resolve_asset_path(card.get("icon"), base_dir)
        if icon_path and icon_path.exists():
            add_picture_fit(slide, icon_path, left + 0.25, inner_top, 0.85, 0.85)
            inner_top += 1.05

        tf_head = make_textbox(slide, left + 0.22, inner_top, card_w - 0.44, 0.58)
        add_formatted_runs(tf_head.paragraphs[0], card.get("heading", ""), font_name, 19, palette, "text", base_bold=True)

        divider_top = inner_top + 0.60
        div = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(left + 0.22),
            Inches(divider_top),
            Inches(0.75),
            Inches(0.04),
        )
        div.fill.solid()
        div.fill.fore_color.rgb = hex_to_rgb(palette["accent"])
        div.line.fill.background()

        tf_body = make_textbox(slide, left + 0.22, divider_top + 0.16, card_w - 0.44, content_top + card_h - divider_top - 0.32)
        p_body = tf_body.paragraphs[0]
        p_body.line_spacing = 1.3
        add_formatted_runs(p_body, card.get("body", ""), font_name, 15, palette, "muted")


def render_two_column_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    col_w = 5.75
    col_h = 6.85 - content_top
    columns = [
        (0.75, spec.get("left_heading", "左欄"), spec.get("left_items", []), "accent"),
        (6.83, spec.get("right_heading", "右欄"), spec.get("right_items", []), "highlight"),
    ]

    for left, heading, items, accent_key in columns:
        add_rounded_card(slide, left, content_top, col_w, col_h, palette)
        header_bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(left + 0.25),
            Inches(content_top + 0.22),
            Inches(col_w - 0.5),
            Inches(0.06),
        )
        header_bar.fill.solid()
        header_bar.fill.fore_color.rgb = hex_to_rgb(palette[accent_key])
        header_bar.line.fill.background()

        tf_h = make_textbox(slide, left + 0.25, content_top + 0.38, col_w - 0.5, 0.52)
        add_formatted_runs(tf_h.paragraphs[0], heading, font_name, 21, palette, "text", base_bold=True)

        body_h = col_h - 1.15
        size = fit_font_size(items, 16, 11, col_w - 0.5 - 0.25, body_h, 1.25, 11)
        tf_b = make_textbox(slide, left + 0.25, content_top + 0.98, col_w - 0.5, body_h)
        add_bullet_paragraphs(tf_b, items, "•", font_name, size, palette, 1.25, 11 * size / 16, bullet_color_key=accent_key)


def render_stat_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    stats = spec.get("stats", [])
    if not stats:
        return

    count = min(len(stats), 3)
    total_w = 11.833
    gap = 0.35
    card_w = (total_w - gap * (count - 1)) / count
    card_h = min(4.6, 6.75 - content_top)

    for idx, stat in enumerate(stats[:3]):
        left = 0.75 + idx * (card_w + gap)
        add_rounded_card(slide, left, content_top + 0.15, card_w, card_h, palette)

        tf_val = make_textbox(slide, left + 0.25, content_top + 0.55, card_w - 0.5, 1.3, anchor=MSO_ANCHOR.MIDDLE)
        p_val = tf_val.paragraphs[0]
        p_val.alignment = PP_ALIGN.CENTER
        add_formatted_runs(p_val, str(stat.get("value", "")), font_name, 50, palette, "highlight", base_bold=True)

        tf_lbl = make_textbox(slide, left + 0.25, content_top + 1.95, card_w - 0.5, 0.65)
        p_lbl = tf_lbl.paragraphs[0]
        p_lbl.alignment = PP_ALIGN.CENTER
        add_formatted_runs(p_lbl, str(stat.get("label", "")), font_name, 19, palette, "text", base_bold=True)

        detail = stat.get("detail")
        if detail:
            tf_det = make_textbox(slide, left + 0.28, content_top + 2.68, card_w - 0.56, card_h - 2.8)
            p_det = tf_det.paragraphs[0]
            p_det.alignment = PP_ALIGN.CENTER
            p_det.line_spacing = 1.25
            add_formatted_runs(p_det, str(detail), font_name, 15, palette, "muted")


def render_table_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    footnote = strip_note_prefix(spec["footnote"]) if spec.get("footnote") else None
    max_h = (6.0 - content_top) if footnote else (6.75 - content_top)
    hl_rows = {int(i) for i in spec.get("highlight_rows", [])}
    bottom_y = _populate_table(
        slide,
        0.75,
        content_top,
        11.833,
        max_h,
        spec.get("headers", []),
        spec.get("rows", []),
        hl_rows,
        palette,
        font_name,
    )
    if footnote:
        note_top = min(bottom_y + 0.16, 6.25)
        _add_callout_bar(slide, 0.75, note_top, 11.833, 0.68, "補充說明", str(footnote), "accent", palette, font_name)


def render_exec_summary_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    kpis = spec.get("kpis", [])
    cur_top = content_top

    if kpis:
        count = min(len(kpis), 4)
        total_w = 11.833
        gap = 0.25
        card_w = (total_w - gap * (count - 1)) / count
        kpi_h = 2.05
        for idx, kpi in enumerate(kpis[:4]):
            left = 0.75 + idx * (card_w + gap)
            add_rounded_card(slide, left, cur_top, card_w, kpi_h, palette)

            tf_v = make_textbox(slide, left + 0.2, cur_top + 0.18, card_w - 0.4, 0.72, anchor=MSO_ANCHOR.MIDDLE)
            add_formatted_runs(tf_v.paragraphs[0], str(kpi.get("value", "")), font_name, 34, palette, "highlight", base_bold=True)

            inner_w = card_w - 0.4
            label = str(kpi.get("label", ""))
            # Prefer a one-line label: shrink to 12pt before allowing a wrap.
            label_size = 15
            while label_size > 12 and estimate_lines(label, label_size, inner_w - TEXTBOX_MARGIN_X_IN) > 1:
                label_size -= 1
            label_h = estimate_height_in(label, label_size, inner_w - TEXTBOX_MARGIN_X_IN) + TEXTBOX_MARGIN_Y_IN
            label_top = cur_top + 0.92
            tf_l = make_textbox(slide, left + 0.2, label_top, inner_w, label_h)
            add_formatted_runs(tf_l.paragraphs[0], label, font_name, label_size, palette, "text", base_bold=True)

            detail = kpi.get("detail")
            if detail:
                detail_top = label_top + label_h + 0.04
                detail_h = cur_top + kpi_h - 0.10 - detail_top
                detail_size = fit_font_size([detail], 13, 11, inner_w, detail_h, 1.15)
                tf_d = make_textbox(slide, left + 0.2, detail_top, inner_w, detail_h)
                p_d = tf_d.paragraphs[0]
                p_d.line_spacing = 1.15
                add_formatted_runs(p_d, str(detail), font_name, detail_size, palette, "muted")
        cur_top += kpi_h + 0.25

    summary_items = spec.get("summary_items", [])
    if summary_items:
        box_h = 6.90 - cur_top
        add_rounded_card(slide, 0.75, cur_top, 11.833, box_h, palette, fill_key="callout_bg", border_key="accent")
        heading = spec.get("summary_heading", "一句話重點結論")
        tf_h = make_textbox(slide, 1.0, cur_top + 0.14, 11.3, 0.42)
        add_formatted_runs(tf_h.paragraphs[0], heading, font_name, 17, palette, "accent", base_bold=True)

        body_h = box_h - 0.7
        size = fit_font_size(summary_items, 19, 11, 11.3 - 0.3, body_h, 1.25, 10)
        tf_b = make_textbox(slide, 1.0, cur_top + 0.58, 11.3, body_h)
        add_bullet_paragraphs(tf_b, summary_items, "▸", font_name, size, palette, 1.25, 10 * size / 19)


def render_table_analysis_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    insights = spec.get("insights", [])
    ins_chars = sum(len(visible_text(f"{i.get('heading', '')}{i.get('body', '')}")) for i in insights[:3])
    # Short takeaways get a narrower side column so the table can breathe.
    right_w = 3.60 if ins_chars <= 70 else 4.633
    right_left = 0.75 + 11.833 - right_w
    left_w = right_left - 0.75 - 0.35

    footnote = strip_note_prefix(spec["footnote"]) if spec.get("footnote") else None
    fn_size = 11
    fn_h = 0.0
    if footnote:
        fn_h = estimate_height_in(f"註：{footnote}", fn_size, left_w - TEXTBOX_MARGIN_X_IN, 1.15) + TEXTBOX_MARGIN_Y_IN
    content_bottom = 6.90
    max_table_h = (content_bottom - content_top - fn_h - 0.12) if footnote else (content_bottom - content_top)
    hl_rows = {int(i) for i in spec.get("highlight_rows", [])}
    bottom_y = _populate_table(
        slide,
        0.75,
        content_top,
        left_w,
        max_table_h,
        spec.get("headers", []),
        spec.get("rows", []),
        hl_rows,
        palette,
        font_name,
        header_size=14,
        cell_size=13,
    )
    if footnote:
        note_top = bottom_y + 0.12
        tf_fn = make_textbox(slide, 0.75, note_top, left_w, fn_h)
        p_fn = tf_fn.paragraphs[0]
        p_fn.line_spacing = 1.15
        add_formatted_runs(p_fn, f"註：{footnote}", font_name, fn_size, palette, "muted")

    if not insights:
        return
    n_ins = min(len(insights), 3)
    avail_h = content_bottom - content_top
    gap = 0.20
    ins_h = (avail_h - gap * (n_ins - 1)) / n_ins

    top = content_top
    for ins in insights[:3]:
        tone = str(ins.get("tone", "accent"))
        border_key = tone if tone in ("accent", "highlight", "pass", "fail", "warn", "muted") else "accent"
        heading = ins.get("heading", "")
        body = ins.get("body", "")
        inner = right_w - 0.4
        head_size = fit_font_size([heading], 18, 14, inner, 0.80, 1.0)
        head_h = estimate_height_in(heading, head_size, inner - TEXTBOX_MARGIN_X_IN) + TEXTBOX_MARGIN_Y_IN
        fixed_h = 0.16 + (0.30 if ins.get("badge") else 0) + head_h + 0.06 + 0.16
        body_size = fit_font_size([body], 16, 11, inner, ins_h - fixed_h, 1.25)
        body_need = estimate_height_in(body, body_size, inner - TEXTBOX_MARGIN_X_IN, 1.25) + TEXTBOX_MARGIN_Y_IN
        # Card hugs its content (no tall empty boxes), but never exceeds its share of the column.
        card_h = min(ins_h, fixed_h + body_need + 0.10)
        add_rounded_card(slide, right_left, top, right_w, card_h, palette, border_key=border_key)

        cur_y = top + 0.16
        badge = ins.get("badge")
        if badge:
            tf_b = make_textbox(slide, right_left + 0.2, cur_y, right_w - 0.4, 0.30)
            add_formatted_runs(tf_b.paragraphs[0], str(badge), font_name, 12, palette, border_key, base_bold=True)
            cur_y += 0.30

        tf_h = make_textbox(slide, right_left + 0.2, cur_y, right_w - 0.4, head_h)
        add_formatted_runs(tf_h.paragraphs[0], heading, font_name, head_size, palette, "text", base_bold=True)
        cur_y += head_h + 0.06

        body_h = top + card_h - cur_y - 0.12
        tf_body = make_textbox(slide, right_left + 0.2, cur_y, right_w - 0.4, body_h)
        p_body = tf_body.paragraphs[0]
        p_body.line_spacing = 1.25
        add_formatted_runs(p_body, body, font_name, body_size, palette, "muted")
        top += card_h + gap


def render_process_caveat_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    steps = spec.get("steps", [])
    callout_text = spec.get("callout_text")
    max_steps_h = (5.75 - content_top) if callout_text else (6.80 - content_top)
    steps_h = max_steps_h
    callout_top = 5.95

    if steps:
        count = min(len(steps), 4)
        total_w = 11.833
        gap = 0.24
        card_w = (total_w - gap * (count - 1)) / count
        inner_w0 = card_w - 0.44 - TEXTBOX_MARGIN_X_IN
        avail_body = max_steps_h - 0.80 - 0.54 - 0.14
        # One body size for every card (largest that fits all), then shrink cards to the tallest content.
        body_size = min(fit_font_size([st.get("body", "")], 19, 11, card_w - 0.44, avail_body, 1.3) for st in steps[:4])
        need = 0.0
        for st in steps[:4]:
            hh = max(estimate_height_in(st.get("heading", ""), 18, inner_w0) + TEXTBOX_MARGIN_Y_IN, 0.48)
            bh = estimate_height_in(st.get("body", ""), body_size, inner_w0, 1.3) + TEXTBOX_MARGIN_Y_IN
            need = max(need, 0.80 + hh + 0.06 + bh + 0.30)
        steps_h = min(max_steps_h, max(need, 3.0))
        callout_top = content_top + steps_h + 0.25
        for idx, st in enumerate(steps[:4]):
            left = 0.75 + idx * (card_w + gap)
            add_rounded_card(slide, left, content_top, card_w, steps_h, palette)

            badge_num = str(st.get("step", idx + 1))
            circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(left + 0.22), Inches(content_top + 0.22), Inches(0.46), Inches(0.46))
            circle.fill.solid()
            circle.fill.fore_color.rgb = hex_to_rgb(palette["accent"])
            circle.line.fill.background()
            tf_num = circle.text_frame
            tf_num.vertical_anchor = MSO_ANCHOR.MIDDLE
            p_num = tf_num.paragraphs[0]
            p_num.alignment = PP_ALIGN.CENTER
            add_formatted_runs(p_num, badge_num, font_name, 15, palette, "table_header_text", base_bold=True)

            heading = st.get("heading", "")
            inner_w = card_w - 0.44 - TEXTBOX_MARGIN_X_IN
            head_size = 18
            while head_size > 15 and estimate_lines(heading, head_size, inner_w) > 1:
                head_size -= 1
            head_h = estimate_height_in(heading, head_size, inner_w) + TEXTBOX_MARGIN_Y_IN
            tf_h = make_textbox(slide, left + 0.22, content_top + 0.80, card_w - 0.44, head_h)
            add_formatted_runs(tf_h.paragraphs[0], heading, font_name, head_size, palette, "text", base_bold=True)

            body = st.get("body", "")
            body_top = content_top + 0.80 + max(head_h, 0.48) + 0.06
            body_h = content_top + steps_h - 0.14 - body_top
            tf_b = make_textbox(slide, left + 0.22, body_top, card_w - 0.44, body_h)
            p_b = tf_b.paragraphs[0]
            p_b.line_spacing = 1.3
            add_formatted_runs(p_b, body, font_name, body_size, palette, "muted")

    if callout_text:
        _add_callout_bar(
            slide,
            0.75,
            callout_top,
            11.833,
            0.95,
            spec.get("callout_label", "提醒與限制"),
            str(callout_text),
            str(spec.get("callout_tone", "warn")),
            palette,
            font_name,
        )


def render_decision_summary_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, _: Path) -> None:
    content_top = add_header_block(slide, spec, palette, font_name)
    col_w = 3.76
    gap = 0.275
    col_h = 6.85 - content_top

    panels = [
        (0.75, spec.get("conclusion_heading", "結論"), spec.get("conclusion_items", []), "pass"),
        (0.75 + col_w + gap, spec.get("limit_heading", "目前限制"), spec.get("limit_items", []), "warn"),
        (0.75 + 2 * (col_w + gap), spec.get("decision_heading", "請決定與下一步"), spec.get("decision_items", []), "accent"),
    ]

    for left, heading, items, tone_key in panels:
        add_rounded_card(slide, left, content_top, col_w, col_h, palette, border_key=tone_key)
        top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.2), Inches(content_top + 0.2), Inches(col_w - 0.4), Inches(0.06))
        top_bar.fill.solid()
        top_bar.fill.fore_color.rgb = hex_to_rgb(palette[tone_key])
        top_bar.line.fill.background()

        tf_h = make_textbox(slide, left + 0.2, content_top + 0.34, col_w - 0.4, 0.48)
        add_formatted_runs(tf_h.paragraphs[0], heading, font_name, 19, palette, tone_key, base_bold=True)

        body_h = col_h - 1.04
        size = fit_font_size(items, 18, 10, col_w - 0.4 - 0.22, body_h, 1.25, 12)
        tf_b = make_textbox(slide, left + 0.2, content_top + 0.88, col_w - 0.4, body_h)
        add_bullet_paragraphs(tf_b, items, "•", font_name, size, palette, 1.25, 12 * size / 18, bullet_color_key=tone_key)


def render_full_image_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, base_dir: Path) -> None:
    img_path = resolve_asset_path(spec.get("image"), base_dir)
    if img_path and img_path.exists():
        stream = prepare_cover_image(img_path)
        slide.shapes.add_picture(stream, Inches(0), Inches(0), Inches(SLIDE_WIDTH_IN), Inches(SLIDE_HEIGHT_IN))
    caption = spec.get("caption")
    if caption:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(6.75), Inches(SLIDE_WIDTH_IN), Inches(0.75))
        bar.fill.solid()
        bar.fill.fore_color.rgb = hex_to_rgb(palette["scrim"])
        bar.line.fill.background()
        set_shape_alpha(bar, 0.75)
        tf = make_textbox(slide, 0.75, 6.82, 11.8, 0.6, anchor=MSO_ANCHOR.MIDDLE)
        add_formatted_runs(tf.paragraphs[0], str(caption), font_name, 16, palette, "text")


def render_diagram_slide(slide: Any, spec: dict[str, Any], palette: dict[str, str], font_name: str, base_dir: Path) -> None:
    """Header + one large diagram image (e.g. system architecture) + optional footnote."""
    content_top = add_header_block(slide, spec, palette, font_name)
    footnote = strip_note_prefix(spec["footnote"]) if spec.get("footnote") else None
    bottom = 6.90
    fn_size = 11
    fn_h = 0.0
    if footnote:
        fn_h = estimate_height_in(f"註：{footnote}", fn_size, 11.833 - TEXTBOX_MARGIN_X_IN, 1.15) + TEXTBOX_MARGIN_Y_IN
    img_h = bottom - content_top - (fn_h + 0.08 if footnote else 0)
    img_path = resolve_asset_path(spec.get("image"), base_dir)
    if img_path and img_path.exists():
        add_picture_fit(slide, img_path, 0.75, content_top, 11.833, img_h)
    if footnote:
        tf_fn = make_textbox(slide, 0.75, bottom - fn_h, 11.833, fn_h)
        p_fn = tf_fn.paragraphs[0]
        p_fn.line_spacing = 1.15
        add_formatted_runs(p_fn, f"註：{footnote}", font_name, fn_size, palette, "muted")


RENDERERS = {
    "title": render_title_slide,
    "section": render_section_slide,
    "bullets": render_bullets_slide,
    "content": render_bullets_slide,
    "cards": render_cards_slide,
    "two_column": render_two_column_slide,
    "compare": render_two_column_slide,
    "stat": render_stat_slide,
    "table": render_table_slide,
    "exec_summary": render_exec_summary_slide,
    "table_analysis": render_table_analysis_slide,
    "process_caveat": render_process_caveat_slide,
    "decision_summary": render_decision_summary_slide,
    "full_image": render_full_image_slide,
    "diagram": render_diagram_slide,
}


def build_presentation(spec_path: Path, output_path: Path) -> None:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base_dir = spec_path.parent.resolve()
    palette = resolve_theme(spec)
    font_name = str(spec.get("font_family", DEFAULT_FONT))
    show_page_numbers = bool(spec.get("page_numbers", False))

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_WIDTH_IN)
    prs.slide_height = Inches(SLIDE_HEIGHT_IN)
    blank_layout = prs.slide_layouts[6]

    slides_spec = spec.get("slides", [])
    if not slides_spec:
        raise ValueError("Deck spec must include at least one item in 'slides'.")

    total_slides = len(slides_spec)
    for idx, slide_spec in enumerate(slides_spec, start=1):
        layout_name = str(slide_spec.get("layout", "bullets")).lower()
        renderer = RENDERERS.get(layout_name)
        if renderer is None:
            raise ValueError(f"Slide {idx}: unsupported layout '{layout_name}'.")

        slide = prs.slides.add_slide(blank_layout)
        apply_background(slide, slide_spec, palette, base_dir)
        renderer(slide, slide_spec, palette, font_name, base_dir)

        if show_page_numbers and layout_name != "title":
            add_page_number(slide, idx, total_slides, palette, font_name)

        notes = slide_spec.get("notes")
        if notes:
            slide.notes_slide.notes_text_frame.text = str(notes)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f"[OK] Built {total_slides} slides -> {output_path.resolve()}")


def _estimate_border_color(img: Image.Image) -> tuple[int, int, int]:
    w, h = img.size
    samples = []
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (0, h // 2)]:
        r, g, b, _ = img.getpixel((x, y))
        samples.append((r, g, b))
    return (
        sum(c[0] for c in samples) // len(samples),
        sum(c[1] for c in samples) // len(samples),
        sum(c[2] for c in samples) // len(samples),
    )


def remove_border_background(cell_img: Image.Image, tolerance: int = 38) -> Image.Image:
    """Flood-fill remove background starting from cell edges to preserve interior light details."""
    rgba = cell_img.convert("RGBA")
    w, h = rgba.size
    if w == 0 or h == 0:
        return rgba

    bg_r, bg_g, bg_b = _estimate_border_color(rgba)
    pixels = rgba.load()
    visited = [[False] * w for _ in range(h)]
    queue: deque[tuple[int, int]] = deque()

    def color_dist(r: int, g: int, b: int) -> float:
        return ((r - bg_r) ** 2 + (g - bg_g) ** 2 + (b - bg_b) ** 2) ** 0.5

    for x in range(w):
        queue.append((x, 0))
        queue.append((x, h - 1))
    for y in range(h):
        queue.append((0, y))
        queue.append((w - 1, y))

    soft_limit = tolerance * 1.45
    while queue:
        cx, cy = queue.popleft()
        if visited[cy][cx]:
            continue
        visited[cy][cx] = True
        r, g, b, a = pixels[cx, cy]
        dist = color_dist(r, g, b)
        if dist <= tolerance:
            pixels[cx, cy] = (r, g, b, 0)
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx]:
                    queue.append((nx, ny))
        elif dist <= soft_limit:
            ratio = (dist - tolerance) / max(1.0, (soft_limit - tolerance))
            pixels[cx, cy] = (r, g, b, int(a * ratio))

    bbox = rgba.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    return rgba


def slice_sprite_grid(
    input_path: Path,
    rows: int,
    cols: int,
    out_dir: Path,
    prefix: str,
    inset_pct: float,
    tolerance: int,
    skip_rembg: bool,
) -> None:
    if rows <= 0 or cols <= 0:
        raise ValueError("rows and cols must be positive integers.")
    out_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(input_path) as src:
        rgba = src.convert("RGBA")
        w, h = rgba.size
        cell_w = w / cols
        cell_h = h / rows

        saved: list[Path] = []
        idx = 1
        for r in range(rows):
            for c in range(cols):
                x0 = int(round(c * cell_w + cell_w * inset_pct))
                y0 = int(round(r * cell_h + cell_h * inset_pct))
                x1 = int(round((c + 1) * cell_w - cell_w * inset_pct))
                y1 = int(round((r + 1) * cell_h - cell_h * inset_pct))
                cell = rgba.crop((max(0, x0), max(0, y0), min(w, x1), min(h, y1)))
                if not skip_rembg:
                    cell = remove_border_background(cell, tolerance=tolerance)
                out_file = out_dir / f"{prefix}_{idx:02d}.png"
                cell.save(out_file, format="PNG")
                saved.append(out_file)
                idx += 1

    print(f"[OK] Sliced {len(saved)} icons -> {out_dir.resolve()}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="15-slides PPTX builder and sprite-sheet slicer")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_p = subparsers.add_parser("build", help="Build .pptx from JSON spec")
    build_p.add_argument("--spec", required=True, type=Path, help="Path to deck.json")
    build_p.add_argument("--output", required=True, type=Path, help="Output .pptx path")

    slice_p = subparsers.add_parser("slice-grid", help="Slice a grid icon sheet and remove background")
    slice_p.add_argument("--input", required=True, type=Path, help="Input sprite sheet image")
    slice_p.add_argument("--rows", required=True, type=int, help="Number of grid rows")
    slice_p.add_argument("--cols", required=True, type=int, help="Number of grid columns")
    slice_p.add_argument("--out-dir", required=True, type=Path, help="Output directory for icons")
    slice_p.add_argument("--prefix", default="icon", help="Output filename prefix")
    slice_p.add_argument("--inset", default=0.03, type=float, help="Border inset fraction per cell (default 0.03)")
    slice_p.add_argument("--tolerance", default=38, type=int, help="Background color distance tolerance")
    slice_p.add_argument("--no-rembg", action="store_true", help="Skip background removal")

    args = parser.parse_args()
    if args.command == "build":
        build_presentation(args.spec, args.output)
    elif args.command == "slice-grid":
        slice_sprite_grid(
            input_path=args.input,
            rows=args.rows,
            cols=args.cols,
            out_dir=args.out_dir,
            prefix=args.prefix,
            inset_pct=args.inset,
            tolerance=args.tolerance,
            skip_rembg=args.no_rembg,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
