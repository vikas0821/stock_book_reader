# Stock market notes

Study notes (Hindi, technical words in English) for the books in `books/`, published as a private,
password-protected reading site on Vercel: https://github.com/vikas0821/stock_book_reader

## Folder map

| Path | What it is | In git? |
|---|---|---|
| `books/` | source book PDFs | no (copyright) |
| `data/` | book search index (SQLite) | no |
| `.venv/` | Python environment for the tools | no |
| `notes/*.md` | the notes: `*-explanation.md` (full teaching) and `*-notes.md` (key points) | yes |
| `notes/charts/` | figure images cut from the books | no (copyright) |
| `notes/pdf/`, `notes/site/` | generated PDFs and local HTML pages | no |
| `tools/` | build scripts, login page (`login_shell.html`), reading theme (`reader.js`), `site.salt` | yes |
| `public/` | generated, **encrypted** site; the only folder Vercel serves | yes |
| `vercel.json`, `.vercelignore` | Vercel settings (output dir `public`, `noindex` header) | yes |
| `publish.ps1` | rebuild, encrypt, commit, push | yes |
| `deploy.ps1` | older: deploy straight with the Vercel CLI (not needed now) | yes |

## Everyday steps (new chapter)

1. In Claude Code: "chapter N .... Phle chapter pdho and then teach me only according to book".
   Claude reads the chapter, saves the figure images to `notes/charts/`, and appends the chapter to
   `notes/<book>-explanation.md` and `notes/<book>-notes.md`.
2. Publish from the VS Code terminal (PowerShell), in the project folder:
   ```powershell
   .\publish.ps1 "chapter N added"
   ```
   - It rebuilds the PDFs, asks for the **site password** (12+ characters, the same every time), encrypts
     everything into `public/`, then runs `git add -A`, `git commit`, `git push`.
   - Vercel is connected to the GitHub repo and deploys by itself in about a minute.
3. Open the Vercel address on the phone, **reload** the page, enter the password.

If PowerShell says "running scripts is disabled": `Set-ExecutionPolicy -Scope Process Bypass`, then retry.

## Reading on the site

- **Aa** button (bottom right): text size, theme (Paper / Sepia / Dark), font (सरल / Serif). Saved on the device.
- Thin bar at the top shows reading progress.
- Tap a **Figure** link: the picture opens under the paragraph. Tap the picture to zoom, tap the link again to close.
- **Logout** (bottom left) forgets the saved login on that device.
- PDF links: wait for "PDF खोलें", then tap it.

## Local preview (no login, same Wi-Fi or hotspot)

```powershell
.\.venv\Scripts\python.exe -I tools\build_site.py serve
```
Open the printed address (for example `http://10.125.33.128:8000/site/`) on the phone. The address changes if the
laptop's network changes. It runs only while that terminal stays open. Plain rebuild without serving:
`.\.venv\Scripts\python.exe -I tools\build_site.py`

## Other tools (all through `.\.venv\Scripts\python.exe -I`)

- `tools\build_pdf.py notes\<name>.md` builds `notes\pdf\<name>.pdf` (A5, Nirmala font).
- `tools\book_search.py build` / `search "words"` full-text search in all books (OCR index).
- `tools\render_pages.py` renders book pages or contact sheets to images.
- Install packages into the project venv only: `.\.venv\Scripts\python.exe -m pip install <pkg>` and add it to `requirements.txt`.

## How the login works (client side)

`public/` is encrypted with AES-256-GCM; the key comes from your password via PBKDF2 (250,000 rounds, salt in
`tools/site.salt`, which is not secret). `public/index.html` is only the login page: it decrypts pages, figure
images and PDFs inside the browser. The password is never stored; "remember" keeps only the derived key on that device.

- The password is the only protection, so use a long passphrase. Forgotten password: run `publish.ps1` again with a new one.
- Changing the password makes every device ask for it once.
- Works on https (Vercel) or localhost only.

## First-time setup (already done, for a new machine)

1. Install Python, Node, Git. Create the venv: `python -m venv .venv`, then `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
2. `git clone https://github.com/vikas0821/stock_book_reader.git`; copy `books/`, `data/` and `notes/charts/` over (they are not in git).
3. Vercel project: import the GitHub repo, Application Preset **Other**, Output Directory **public**, no build or install
   command, no environment variables.
4. Optional: Vercel dashboard, Settings, Deployment Protection, "Vercel Authentication" as a second layer.
