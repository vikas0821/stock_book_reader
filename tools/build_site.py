"""Turn the markdown notes into phone-friendly HTML pages.

    python tools/build_site.py          build notes/site/*.html
    python tools/build_site.py serve    build, then serve notes/ on the local network (port 8000)
    python tools/build_site.py public   build the encrypted Vercel folder public/ (asks for the password)
"""
import functools
import http.server
import re
import shutil
import socket
import sys
from pathlib import Path

import markdown

NOTES = Path(__file__).resolve().parent.parent / "notes"
SITE = NOTES / "site"
PUBLIC = NOTES.parent / "public"

CSS = """
:root { color-scheme: light dark; }
body { font-family: "Nirmala UI", "Noto Sans Devanagari", system-ui, sans-serif; line-height: 1.7;
       max-width: 820px; margin: 0 auto; padding: 12px 14px 80px; font-size: 17px; }
h1 { font-size: 1.5em; border-bottom: 2px solid #8884; padding-bottom: .2em; margin-top: 2em; }
h2 { font-size: 1.28em; margin-top: 1.6em; } h3 { font-size: 1.12em; }
img { max-width: 100%; height: auto; border: 1px solid #8886; border-radius: 4px; background: #fff; }
.tablewrap { overflow-x: auto; margin: 1em 0; }
table { border-collapse: collapse; font-size: .92em; }
th, td { border: 1px solid #8887; padding: 6px 9px; vertical-align: top; }
th { background: #8882; }
blockquote { margin: 1em 0; padding: .1em 1em; border-left: 4px solid #4a90d9; background: #4a90d91a; }
code { background: #8882; padding: 1px 4px; border-radius: 3px; }
hr { border: 0; border-top: 1px solid #8886; margin: 2em 0; }
.toc { background: #8881; border: 1px solid #8884; border-radius: 6px; padding: 8px 14px; margin: 1em 0; }
.toc a, .home a { text-decoration: none; }
.top { position: sticky; top: 0; background: Canvas; padding: 6px 0; border-bottom: 1px solid #8884; z-index: 5; }
"""


def fix_links(html, up="../"):
    # local: pages live in notes/site/, pictures in notes/charts/ (one folder up).
    # public: pages, charts/ and pdf/ sit side by side (no folder up).
    html = re.sub(r'(src|href)="charts/', rf'\1="{up}charts/', html)
    html = re.sub(r'<table>', '<div class="tablewrap"><table>', html)
    html = html.replace('</table>', '</table></div>')
    # tapping a picture opens it full size, where pinch-zoom works
    html = re.sub(r'(<img [^>]*src="([^"]+)"[^>]*>)', r'<a href="\2">\1</a>', html)
    return html


def page(title, body, toc=""):
    return (f'<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title}</title><style>{CSS}</style></head><body>'
            f'<div class="top"><a href="index.html">← सभी notes</a></div>{toc}{body}</body></html>')


def build(site=SITE, up="../"):
    site.mkdir(exist_ok=True)
    entries = []
    for md in sorted(NOTES.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        title = (re.search(r"^#\s+(.+)$", text, re.M) or [None, md.stem])[1]
        converter = markdown.Markdown(extensions=["tables", "sane_lists", "toc"],
                                      extension_configs={"toc": {"toc_depth": "1"}})
        body = fix_links(converter.convert(text), up)
        chapters = re.findall(r'<h1 id="([^"]+)">(.+?)</h1>', body)
        toc = ""
        if len(chapters) > 1:
            items = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in chapters)
            toc = f'<div class="toc"><b>अध्याय</b><ol>{items}</ol></div>'
        out = site / (md.stem + ".html")
        out.write_text(page(title, body, toc), encoding="utf-8")
        entries.append((md.stem, title))
    def pdf_link(stem):
        has_pdf = (NOTES / "pdf" / f"{stem}.pdf").exists()
        return f' · <a href="{up}pdf/{stem}.pdf{version(NOTES / "pdf" / f"{stem}.pdf")}">PDF</a>' if has_pdf else ""

    def version(path):
        # a new address after every change, so the phone does not show its saved copy
        return f"?v={int(path.stat().st_mtime)}" if path.exists() else ""

    links = "".join(f'<li><a href="{s}.html{version(site / (s + '.html'))}">{t}</a>{pdf_link(s)}<br><small>{s}.md</small></li>'
                    for s, t in entries)
    (site / "index.html").write_text(
        page("Notes", f'<h1>📚 Stock market notes</h1><ul class="home">{links}</ul>'), encoding="utf-8")
    print(f"built {len(entries)} pages in {site}")


def build_public():
    """The Vercel folder. Everything except the login page is AES-256-GCM encrypted here, and
    decrypted in the browser with the password. Password: env SITE_PASSWORD, else asked."""
    import getpass
    import os
    import secrets
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    pw = os.environ.get("SITE_PASSWORD") or getpass.getpass("Site password: ")
    if len(pw) < 12:
        sys.exit("Use a password of at least 12 characters (a passphrase): it is the only protection.")
    iterations = 250_000
    salt_file = Path(__file__).resolve().parent / "site.salt"  # not secret; keeps saved logins valid across deploys
    if not salt_file.exists():
        salt_file.write_text(secrets.token_hex(16))
    salt_hex = salt_file.read_text().strip()
    key = AESGCM(__import__("hashlib").pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), iterations, 32))

    plain = NOTES.parent / "_plain"
    for folder in (PUBLIC, plain):
        if folder.exists():
            shutil.rmtree(folder)
    build(plain, up="")
    enc = PUBLIC / "enc"

    def put(src, rel):
        dest = enc / (rel + ".enc")
        dest.parent.mkdir(parents=True, exist_ok=True)
        iv = secrets.token_bytes(12)
        dest.write_bytes(iv + key.encrypt(iv, src.read_bytes(), None))

    for f in plain.glob("*.html"):
        put(f, f.name)
    for folder in ("charts", "pdf"):
        for f in (NOTES / folder).glob("*"):
            if f.is_file():
                put(f, f"{folder}/{f.name}")
    shutil.rmtree(plain)
    shell = (Path(__file__).resolve().parent / "login_shell.html").read_text(encoding="utf-8")
    (PUBLIC / "index.html").write_text(shell.replace("__SALT__", salt_hex).replace("__ITER__", str(iterations)),
                                       encoding="utf-8")
    size = sum(f.stat().st_size for f in PUBLIC.rglob("*") if f.is_file()) / 1e6
    print(f"public/ ready (encrypted), {size:.0f} MB")


def lan_address():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent; this only picks the local interface
        return s.getsockname()[0]
    finally:
        s.close()


def serve(port=8000):
    build()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(NOTES))
    print(f"Open on the phone:  http://{lan_address()}:{port}/site/", flush=True)
    http.server.ThreadingHTTPServer(("0.0.0.0", port), handler).serve_forever()


if __name__ == "__main__":
    arg = sys.argv[1:]
    serve() if arg == ["serve"] else build_public() if arg == ["public"] else build()
