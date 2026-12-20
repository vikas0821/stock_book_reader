"""Search all the PDF books in books/.

Build or resume the index (scanned pages are read with OCR):
    python tools/book_search.py build
Search it:
    python tools/book_search.py search "price earnings ratio"
"""
import sqlite3
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
BOOKS = ROOT / "books"
DB = ROOT / "data" / "book-index.db"
MIN_WORDS = 5  # a page with fewer words than this is treated as a scan


def connect():
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB)
    db.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS pages "
        "USING fts5(book UNINDEXED, page UNINDEXED, ocr UNINDEXED, text)"
    )
    return db


def ocr_engine():
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

    return RapidOCR(params={
        "Rec.lang_type": LangRec.EN,
        "Rec.ocr_version": OCRVersion.PPOCRV4,
        "Rec.model_type": ModelType.MOBILE,
        "Global.log_level": "error",
    })


def build():
    db = connect()
    done = set(db.execute("SELECT book, page FROM pages"))
    engine = None
    # Books with their own text go first, so search is useful early.
    books = []
    for path in sorted(BOOKS.glob("*.pdf")):
        doc = pymupdf.open(path)
        sample = range(0, len(doc), max(1, len(doc) // 20))
        scanned = sum(len(doc[i].get_text().split()) < MIN_WORDS for i in sample)
        books.append((scanned / len(sample), path.name, path))
    for _, name, path in sorted(books):
        doc = pymupdf.open(path)
        added = 0
        for number, page in enumerate(doc, start=1):
            if (name, number) in done:
                continue
            text, used_ocr = page.get_text(), 0
            if len(text.split()) < MIN_WORDS:
                engine = engine or ocr_engine()
                result = engine(page.get_pixmap(dpi=150).tobytes("png"))
                ocr_text = "\n".join(result.txts or [])
                if len(ocr_text) > len(text):
                    text, used_ocr = ocr_text, 1
            db.execute("INSERT INTO pages VALUES (?, ?, ?, ?)", (name, number, used_ocr, text))
            db.commit()  # saved page by page, so a stopped run can resume
            added += 1
            if added % 50 == 0:
                print(f"{name}: page {number}/{len(doc)}", flush=True)
        print(f"DONE {name}: {added} pages added", flush=True)


def search(query, limit=10):
    # Quote every word so that input such as P/E is not read as query syntax.
    terms = " ".join('"' + w.replace('"', "") + '"' for w in query.split())
    if not DB.exists():
        sys.exit("No index yet. Run: python tools/book_search.py build")
    rows = connect().execute(
        "SELECT book, page, snippet(pages, 3, '[', ']', ' ... ', 30) "
        "FROM pages WHERE pages MATCH ? ORDER BY rank LIMIT ?",
        (terms, limit),
    ).fetchall()
    if not rows:
        print("No matches.")
    for book, page, snippet in rows:
        print(f"{book} | PDF page {page}\n  {' '.join(snippet.split())}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["build"]:
        build()
    elif sys.argv[1:2] == ["search"] and len(sys.argv) > 2:
        search(" ".join(sys.argv[2:]))
    else:
        sys.exit(__doc__)
