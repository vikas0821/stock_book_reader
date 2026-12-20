# Rebuild the encrypted site and push it; Vercel (connected to the GitHub repo) deploys on push.
#   .\publish.ps1 "chapter 8 added"
# Asks for the site password (same one every time; never saved).
param([string]$Message = "Update notes")
$ErrorActionPreference = "Stop"
$py = ".\.venv\Scripts\python.exe"
foreach ($md in Get-ChildItem notes\*.md) { & $py -I tools\build_pdf.py $md.FullName }
$secure = Read-Host "Site password (12+ characters)" -AsSecureString
$env:SITE_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
try { & $py -I tools\build_site.py public } finally { Remove-Item Env:SITE_PASSWORD }
git add -A
git commit -m $Message
git push
