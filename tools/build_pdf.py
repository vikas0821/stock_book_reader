"""Make a PDF (with pictures) from one markdown note, for reading on a phone.

    python tools/build_pdf.py notes/technical-analysis-murphy-notes.md
Output: notes/pdf/<name>.pdf
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

import markdown
import pymupdf

FONTS = Path("C:/Windows/Fonts")
CSS = """
@font-face { font-family: nirmala; src: url(Nirmala.ttc); }
body { font-family: nirmala; font-size: 11pt; line-height: 1.4; }
h1 { font-size: 17pt; } h2 { font-size: 14pt; } h3 { font-size: 12pt; }
table { border-collapse: collapse; } td, th { border: 1px solid #888; padding: 3px; }
img { max-width: 100%; }
"""


def main(path):
    src = Path(path).resolve()
    notes = src.parent
    out = notes / "pdf" / (src.stem + ".pdf")
    out.parent.mkdir(exist_ok=True)
    html = markdown.markdown(src.read_text(encoding="utf-8"), extensions=["tables", "sane_lists"])
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(FONTS / "Nirmala.ttc", tmp)
        archive = pymupdf.Archive(tmp)
        archive.add(pymupdf.Archive(str(notes)))
        story = pymupdf.Story(html=html, user_css=CSS, archive=archive)
        writer = pymupdf.DocumentWriter(str(out))
        page = pymupdf.paper_rect("a5")  # small pages read well on a phone
        where = page + (28, 28, -28, -28)
        more = True
        while more:
            dev = writer.begin_page(page)
            more, _ = story.place(where)
            story.draw(dev)
            writer.end_page()
        writer.close()
    print(out, pymupdf.open(out).page_count, "pages")


if __name__ == "__main__":
    main(sys.argv[1])
