# Build the standalone executable and the Windows installer.
# Usage:  powershell -ExecutionPolicy Bypass -File packaging\build.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "==> Cleaning build/dist"
if (Test-Path build) { Remove-Item -Recurse -Force build }
if (Test-Path dist) { Remove-Item -Recurse -Force dist }

$version = [regex]::Match((Get-Content -Raw h4gen\__init__.py), '__version__ = "([^"]+)"').Groups[1].Value
if (-not $version) { throw "No version in h4gen\__init__.py" }

Write-Host "==> Building h4gen.exe with PyInstaller"
python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name h4gen `
    --icon "assets\icon.ico" `
    --add-data "assets;assets" `
    --paths "." `
    "run_gui.py"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$iscc = Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $iscc)) {
    $iscc = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
}
if (-not (Test-Path $iscc)) {
    throw "Inno Setup (ISCC.exe) was not found. Install it with: winget install JRSoftware.InnoSetup"
}

Write-Host "==> Building installer"
& $iscc "/DAppVersion=$version" "packaging\h4gen.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

Write-Host "==> Checksums (SHA-256)"
Get-ChildItem dist -File | ForEach-Object {
    $hash = (Get-FileHash -Algorithm SHA256 $_.FullName).Hash.ToLower()
    "$hash  $($_.Name)"
} | Set-Content -Encoding ASCII "dist\SHA256SUMS.txt"
Get-Content "dist\SHA256SUMS.txt"

Write-Host "==> Done. Installer and checksums are in dist\"
