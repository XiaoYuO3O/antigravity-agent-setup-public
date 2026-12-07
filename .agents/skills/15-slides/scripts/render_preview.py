#!/usr/bin/env python3
"""Render a .pptx to per-page PNGs plus contact sheets so every slide can be eyeballed.

Estimating text size in python-pptx is never exact (PowerPoint grows table rows, wraps a
lone "）" or "。" onto its own line…), so after every build look at the real rendering.

Converter, in order of preference:
  1. macOS + Microsoft PowerPoint (AppleScript "save as PDF"; uses the sandbox container
     folder because PowerPoint cannot write to /tmp)
  2. LibreOffice `soffice --headless --convert-to pdf` (Windows / Linux / macOS fallback)

Usage (needs pymupdf + pillow):
    uv run --no-project --with "pymupdf<2" --with pillow python render_preview.py \
        --pptx output/presentation.pptx --out-dir output/preview [--dpi 80] [--per-sheet 6]
Outputs: <out-dir>/<stem>_NN.png for every page and <out-dir>/<stem>_sheetK.png (2 columns).
"""

from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path


def pptx_to_pdf_powerpoint(pptx: Path, pdf: Path) -> bool:
    if platform.system() != "Darwin" or not Path("/Applications/Microsoft PowerPoint.app").exists():
        return False
    container = Path.home() / "Library/Containers/com.microsoft.Powerpoint/Data/Documents"
    container.mkdir(parents=True, exist_ok=True)
    tmp_pptx, tmp_pdf = container / pptx.name, container / pdf.name
    shutil.copy2(pptx, tmp_pptx)
    tmp_pdf.unlink(missing_ok=True)
    subprocess.run(["open", "-g", "-a", "Microsoft PowerPoint"], check=False)
    time.sleep(6)  # avoid AppleScript "Connection is invalid (-609)" right after launch
    script = f'''tell application "Microsoft PowerPoint"
open POSIX file "{tmp_pptx}"
delay 5
save active presentation in POSIX file "{tmp_pdf}" as save as PDF
delay 3
close active presentation saving no
end tell'''
    res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, encoding="utf-8", errors="replace")
    ok = res.returncode == 0 and tmp_pdf.exists()
    if ok:
        shutil.copy2(tmp_pdf, pdf)
    else:
        print(f"[WARN] PowerPoint 轉 PDF 失敗：{res.stderr.strip()}", file=sys.stderr)
    tmp_pptx.unlink(missing_ok=True)
    tmp_pdf.unlink(missing_ok=True)
    return ok


def pptx_to_pdf_soffice(pptx: Path, pdf: Path) -> bool:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return False
    res = subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(pdf.parent), str(pptx)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    produced = pdf.parent / (pptx.stem + ".pdf")
    if produced != pdf and produced.exists():
        produced.replace(pdf)
    return res.returncode == 0 and pdf.exists()


def main() -> int:
    ap = argparse.ArgumentParser(description="pptx -> PDF -> PNG pages + contact sheets")
    ap.add_argument("--pptx", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--dpi", type=int, default=80)
    ap.add_argument("--per-sheet", type=int, default=6)
    args = ap.parse_args()

    import pymupdf  # noqa: PLC0415
    from PIL import Image  # noqa: PLC0415

    pptx = args.pptx.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    pdf = out / (pptx.stem + ".pdf")
    if not (pptx_to_pdf_powerpoint(pptx, pdf) or pptx_to_pdf_soffice(pptx, pdf)):
        print("[FAIL] 找不到可用的轉檔器（Microsoft PowerPoint for Mac 或 LibreOffice soffice）。", file=sys.stderr)
        return 2

    pages: list[Path] = []
    with pymupdf.open(pdf) as doc:
        for i, page in enumerate(doc, start=1):
            png = out / f"{pptx.stem}_{i:02d}.png"
            page.get_pixmap(dpi=args.dpi).save(png)
            pages.append(png)

    ims = [Image.open(p) for p in pages]
    w, h = ims[0].size
    W, H = w // 2, h // 2
    for k in range(0, len(ims), args.per_sheet):
        chunk = ims[k:k + args.per_sheet]
        rows = (len(chunk) + 1) // 2
        sheet = Image.new("RGB", (W * 2, H * rows), "white")
        for j, im in enumerate(chunk):
            sheet.paste(im.resize((W, H)), ((j % 2) * W, (j // 2) * H))
        sheet.save(out / f"{pptx.stem}_sheet{k // args.per_sheet + 1}.png")
    print(f"[OK] {len(pages)} 頁 -> {out}（逐頁 PNG 與總覽圖 {pptx.stem}_sheet*.png）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
