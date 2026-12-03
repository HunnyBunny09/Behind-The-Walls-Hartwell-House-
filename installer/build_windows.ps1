# Builds dist\HartwellHouse-Setup-<version>.exe on Windows.
# Needs: Python 3.12, Node.js 22, Inno Setup 6.  Usage:  .\installer\build_windows.ps1 -Version 1.0.0
param([string]$Version = "1.0.0")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Version = $Version -replace '^v', ''

Write-Host "1/3 Building the page (nuxt generate)"
Push-Location frontend
npm install; if ($LASTEXITCODE) { throw "npm install failed" }
npm run generate; if ($LASTEXITCODE) { throw "nuxt generate failed" }
Pop-Location

Write-Host "2/3 Bundling Python and the backend (PyInstaller)"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller; if ($LASTEXITCODE) { throw "pip failed" }
python -m PyInstaller --noconfirm --clean --distpath build\pyinstaller\dist --workpath build\pyinstaller\work installer\hartwell.spec
if ($LASTEXITCODE) { throw "PyInstaller failed" }

# Safety check: no settings or .env files may end up in the bundle.
$leaks = Get-ChildItem build\pyinstaller\dist -Recurse -File | Where-Object { $_.Name -in @('.env', 'settings.json') }
if ($leaks) { throw "Secret file found in the build: $($leaks.FullName)" }

Write-Host "3/3 Making the installer (Inno Setup)"
$iscc = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"
if (-not (Test-Path $iscc)) { $iscc = (Get-Command iscc.exe -ErrorAction Stop).Source }
& $iscc "/DMyAppVersion=$Version" installer\windows\hartwell.iss
if ($LASTEXITCODE) { throw "Inno Setup failed" }
Write-Host "Done: dist\HartwellHouse-Setup-$Version.exe"
