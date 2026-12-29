# Build the standalone executable and the Windows installer.
# Usage:  powershell -ExecutionPolicy Bypass -File packaging\build.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

# Everything is made in build\out; dist keeps the last app until the new one is ready.
$out = "build\out"
if (Test-Path $out) { Remove-Item -Recurse -Force $out }

Write-Host "==> Building h4gen.exe with PyInstaller"
python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name h4gen `
    --distpath $out `
    --icon "assets\icon.ico" `
    --version-file "packaging\about.txt" `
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
& $iscc "packaging\h4gen.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

Write-Host "==> Checksums (SHA-256)"
$sums = Get-ChildItem $out -File | ForEach-Object {
    $hash = (Get-FileHash -Algorithm SHA256 $_.FullName).Hash.ToLower()
    "$hash  $($_.Name)"
}
$sums | Set-Content -Encoding ASCII "$out\SHA256SUMS.txt"
$sums

Write-Host "==> Replacing the files in dist"
New-Item -ItemType Directory -Force dist | Out-Null
Get-ChildItem build -Filter "old-*" | Remove-Item -Force -ErrorAction SilentlyContinue
Get-ChildItem $out -File | ForEach-Object {
    $target = "dist\$($_.Name)"
    # A running program cannot be overwritten, but it can be moved aside.
    if (Test-Path $target) { Move-Item $target "build\old-$(Get-Date -Format yyyyMMddHHmmssfff)-$($_.Name)" }
    Copy-Item $_.FullName $target
}

Write-Host "==> Done. The app, the installer and checksums are in dist\"
