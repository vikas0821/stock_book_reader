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

READER = (Path(__file__).resolve().parent / "reader.js").read_text(encoding="utf-8")

NOTES = Path(__file__).resolve().parent.parent / "notes"
SITE = NOTES / "site"
PUBLIC = NOTES.parent / "public"

CSS = """
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; background: var(--bg); color: var(--fg); font-family: var(--ff);
       font-size: calc(18px * var(--scale, 1)); line-height: 1.9; }
.wrap { max-width: 700px; margin: 0 auto; padding: 0 20px 140px; }
.top { position: sticky; top: 0; z-index: 5; margin: 0 -20px; padding: 10px 20px; font-size: .8em;
       background: color-mix(in srgb, var(--bg) 92%, transparent); backdrop-filter: blur(6px);
       border-bottom: 1px solid var(--line); }
a { color: var(--link); text-decoration-thickness: 1px; text-underline-offset: 3px; }
.top a, .toc a, ul.home a { text-decoration: none; }
h1 { font-size: 1.75em; line-height: 1.35; color: var(--accent); margin: 2.4em 0 .7em; padding-top: .9em;
     border-top: 3px solid var(--accent); }
.wrap > h1:first-of-type, .top + h1 { margin-top: .9em; border-top: 0; padding-top: 0; }
h2 { font-size: 1.28em; line-height: 1.5; margin: 2.1em 0 .6em; padding-left: .65em; border-left: 4px solid var(--accent); }
h3 { font-size: 1.1em; color: var(--accent); margin: 1.7em 0 .4em; }
p { margin: 0 0 1.1em; }
li { margin: .35em 0; }
ul, ol { padding-left: 1.3em; }
strong { font-weight: 700; }
blockquote { margin: 1.4em 0; padding: .7em 1.1em; background: var(--card); border-left: 4px solid var(--accent);
             border-radius: 0 10px 10px 0; }
blockquote p:last-child { margin-bottom: 0; }
img { max-width: 100%; height: auto; border: 1px solid var(--line); border-radius: 8px; background: #fff; margin: .4em 0; }
.tablewrap { overflow-x: auto; margin: 1.3em -4px; padding: 0 4px; }
table { border-collapse: separate; border-spacing: 0; font-size: .86em; line-height: 1.6; min-width: 100%;
        border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
th, td { padding: 7px 11px; vertical-align: top; border-bottom: 1px solid var(--line); }
th { background: var(--card); text-align: left; white-space: nowrap; }
tr:last-child td { border-bottom: 0; }
tr:nth-child(even) td { background: var(--shade); }
code { background: var(--card); padding: 1px 5px; border-radius: 4px; font-size: .9em; }
hr { border: 0; height: 1px; margin: 3em 0 0; background: linear-gradient(90deg, transparent, var(--line), transparent); }
.toc { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 10px 18px; margin: 1.2em 0 0; font-size: .92em; }
.toc ol { margin: .4em 0; }
ul.home { list-style: none; padding: 0; }
ul.home li { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 12px 16px; margin: 12px 0; }
ul.home small { color: var(--muted); }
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
            f'<meta name="theme-color" content="#fbf8f1">'
            f'<title>{title}</title><script>{READER}</script><style>{CSS}</style></head><body>'
            f'<div class="wrap"><div class="top"><a href="index.html">← सभी notes</a></div>{toc}{body}</div></body></html>')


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
    (PUBLIC / "index.html").write_text(shell.replace("/*__READER__*/", READER).replace("__SALT__", salt_hex).replace("__ITER__", str(iterations)),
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
