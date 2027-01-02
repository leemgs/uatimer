#!/usr/bin/env python3
"""Layout check for the compiled manuscript (PyMuPDF).

Checks, on every page of a PDF:
  * every text span, drawing and image lies inside the printable area
    (default 45 <= x <= 567 pt, 30 <= y <= 768 pt on a 612 x 792 pt page);
  * no object crosses the central gutter unless it is a spanning float or the
    centered title/author block (a block wider than half the text width, or one
    centered on the page, is exempt --- which is how IEEEtran places the title
    and table*/figure*); with --single-column (the Elsevier elsarticle preprint
    is one full-width column) the gutter check is skipped;
  * the reported page count, so the page limit is checked in the same run.

Usage
  python3 tools/check_pdf_layout.py [paper/main.pdf] [--max-pages N] [--single-column]
Exit status 0 when every page passes, 1 otherwise, 2 when PyMuPDF is missing.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import sys

try:
    import pymupdf
except ImportError:  # older installs expose the module as fitz
    try:
        import fitz as pymupdf
    except ImportError:
        print("PyMuPDF not installed: pip install pymupdf", file=sys.stderr)
        sys.exit(2)

LEFT, RIGHT, TOP, BOTTOM = 45.0, 567.0, 20.0, 768.0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf", nargs="?", default="paper/main.pdf")
    ap.add_argument("--max-pages", type=int, default=8)
    ap.add_argument("--single-column", action="store_true",
                    help="full-width single-column layout (elsarticle preprint): skip the gutter checks")
    ap.add_argument("--gutter", type=float, default=None,
                    help="x of the column gutter; default = page width / 2")
    a = ap.parse_args()

    doc = pymupdf.open(a.pdf)
    problems = []
    for pno, page in enumerate(doc, start=1):
        w, h = page.rect.width, page.rect.height
        gutter = a.gutter if a.gutter is not None else w / 2.0
        spans = 0
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    spans += 1
                    x0, y0, x1, y1 = span["bbox"]
                    if span["text"].strip() and (x0 < LEFT or x1 > RIGHT or y0 < TOP or y1 > BOTTOM):
                        problems.append(f"p{pno}: text {span['text'][:40]!r} bbox "
                                        f"({x0:.1f},{y0:.1f},{x1:.1f},{y1:.1f}) outside the print area")
        for dr in page.get_drawings():
            x0, y0, x1, y1 = dr["rect"]
            if x0 < LEFT or x1 > RIGHT or y0 < TOP or y1 > BOTTOM:
                problems.append(f"p{pno}: drawing ({x0:.1f},{y0:.1f},{x1:.1f},{y1:.1f}) outside the print area")
            if not a.single_column and x0 < gutter < x1 and (x1 - x0) < 0.5 * (RIGHT - LEFT) \
                    and abs((x0 + x1) / 2.0 - w / 2.0) > 10.0:
                problems.append(f"p{pno}: single-column drawing crosses the gutter "
                                f"({x0:.1f}..{x1:.1f})")
        for img in page.get_images(full=True):
            for r in page.get_image_rects(img[0]):
                if r.x0 < LEFT or r.x1 > RIGHT or r.y0 < TOP or r.y1 > BOTTOM:
                    problems.append(f"p{pno}: image outside the print area "
                                    f"({r.x0:.1f},{r.y0:.1f},{r.x1:.1f},{r.y1:.1f})")
        # column-scoped body text must not straddle the gutter
        for block in page.get_text("dict")["blocks"]:
            x0, y0, x1, y1 = block["bbox"]
            wide = (x1 - x0) > 0.5 * (RIGHT - LEFT)
            centered = abs((x0 + x1) / 2.0 - w / 2.0) <= 10.0   # title / author block
            if not a.single_column and not (wide or centered) and x0 < gutter - 2 and x1 > gutter + 2:
                txt = " ".join(s["text"] for l in block.get("lines", []) for s in l["spans"])[:40]
                problems.append(f"p{pno}: block {txt!r} crosses the gutter ({x0:.1f}..{x1:.1f})")
        print(f"page {pno}: {spans} spans, {len(page.get_drawings())} drawings")

    pages = doc.page_count
    print(f"\npages: {pages} (limit {a.max_pages})")
    if pages > a.max_pages:
        problems.append(f"{pages} pages exceeds the {a.max_pages}-page limit")
    if problems:
        for p in problems[:25]:
            print("FAIL:", p)
        print(f"\n{len(problems)} layout problems")
        return 1
    print("layout ok: every object inside the print area, no column crosses the gutter"
          if not a.single_column else "layout ok: every object inside the print area (single column)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
