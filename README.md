# Stock market notes

- `books/` source PDFs (never uploaded)
- `notes/` markdown notes + `charts/` figure images + `pdf/` generated PDFs
- `tools/` build scripts (`build_site.py`, `build_pdf.py`, `book_search.py`)
- `public/` generated, encrypted site: the only folder Vercel serves (rebuilt by `deploy.ps1`)
- `vercel.json`, `.vercelignore` Vercel settings

Local phone preview: `.\.venv\Scripts\python.exe -I tools\build_site.py serve`
Publish: `.\deploy.ps1` (preview) or `.\deploy.ps1 -Prod`

## Login (client side)
`public/` is encrypted (AES-256-GCM, key from your password via PBKDF2). `public/index.html` is only the
login page; it decrypts pages, charts and PDFs in the browser. No password is stored anywhere.
Forgetting the password means re-running `deploy.ps1` with a new one. `tools/site.salt` is not secret.
