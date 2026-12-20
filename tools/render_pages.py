"""Render pages of a PDF book to PNG images.

Full pages:  render_pages.py BOOK.pdf OUT_DIR page 167 168
Overview:    render_pages.py BOOK.pdf OUT_DIR sheet 163 198
"""
import os
import sys

import pymupdf
from PIL import Image, ImageDraw


def page_image(doc, number, dpi):
    pix = doc[number - 1].get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def main():
    if len(sys.argv) < 5 or sys.argv[3] not in ("page", "sheet"):
        sys.exit(__doc__)
    pdf, out, mode = sys.argv[1:4]
    numbers = [int(a) for a in sys.argv[4:]]
    os.makedirs(out, exist_ok=True)
    doc = pymupdf.open(pdf)

    if mode == "page":
        for n in numbers:
            page_image(doc, n, 110).save(os.path.join(out, f"p{n}.png"))
        return

    first, last = numbers
    width, height, cols = 260, 410, 6
    pages = range(first, last + 1)
    rows = (len(pages) + cols - 1) // cols
    sheet = Image.new("RGB", (width * cols, height * rows), "white")
    draw = ImageDraw.Draw(sheet)
    for i, n in enumerate(pages):
        im = page_image(doc, n, 45)
        im.thumbnail((width - 6, height - 18))
        x, y = (i % cols) * width, (i // cols) * height
        sheet.paste(im, (x + 3, y + 16))
        draw.text((x + 3, y + 3), f"PDF {n}", fill="red")
    sheet.save(os.path.join(out, f"sheet_{first}_{last}.png"))


if __name__ == "__main__":
    main()
