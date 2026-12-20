# Rebuild the pages and PDFs from notes/*.md, encrypt them with your password, publish to Vercel.
#   .\deploy.ps1            preview deployment (a test URL)
#   .\deploy.ps1 -Prod      production deployment (your main URL)
# The password is asked every time and never saved. Use the SAME one each time, or phones
# that saved the login will have to enter the new password once.
param([switch]$Prod)
$ErrorActionPreference = "Stop"
$py = ".\.venv\Scripts\python.exe"
foreach ($md in Get-ChildItem notes\*.md) { & $py -I tools\build_pdf.py $md.FullName }
$secure = Read-Host "Site password (12+ characters)" -AsSecureString
$env:SITE_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
try { & $py -I tools\build_site.py public } finally { Remove-Item Env:SITE_PASSWORD }
if ($Prod) { npx vercel deploy --prod } else { npx vercel deploy }
