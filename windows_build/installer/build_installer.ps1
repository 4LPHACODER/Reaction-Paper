# Compile Inno Setup installer from the verified onedir build.
$ErrorActionPreference = "Stop"

if (-not $IsWindows -and $env:OS -ne "Windows_NT") {
    Write-Host "ERROR: Installer compilation requires Windows + Inno Setup."
    exit 2
}

$WindowsBuildRoot = Split-Path -Parent $PSScriptRoot
$ProjectRoot = Split-Path -Parent $WindowsBuildRoot
$VenvPython = Join-Path $WindowsBuildRoot ".venv\Scripts\python.exe"

$OnedirExe = Get-ChildItem -Path (Join-Path $WindowsBuildRoot "dist\onedir") -Recurse -Filter "ReactionPaper.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $OnedirExe) {
    Write-Host "ERROR: onedir ReactionPaper.exe not found. Run build.ps1 -Mode Onedir first."
    exit 1
}

$Version = "1.2.0"
if (Test-Path $VenvPython) {
    $Version = & $VenvPython -c "from src.core.version import __version__; print(__version__)"
}

$Iss = Join-Path $PSScriptRoot "ReactionPaper.iss"
$IssText = Get-Content $Iss -Raw
$IssText = [regex]::Replace($IssText, '#define MyAppVersion ".*?"', "#define MyAppVersion `"$Version`"")
Set-Content -Path $Iss -Value $IssText -Encoding UTF8

$Iscc = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles}\Inno Setup 6\ISCC.exe",
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $Iscc) {
    Write-Host "Inno Setup Compiler (ISCC.exe) not found."
    Write-Host "Install from: https://jrsoftware.org/isinfo.php"
    Write-Host "Then re-run this script. Installer was NOT created."
    exit 3
}

& $Iscc $Iss
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$Setup = Get-ChildItem -Path (Join-Path $WindowsBuildRoot "releases") -Filter "ReactionPaper-Setup-x64*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $Setup) {
    Write-Host "ERROR: installer output missing under windows_build/releases"
    exit 1
}

if (Test-Path $VenvPython) {
    & $VenvPython (Join-Path $WindowsBuildRoot "scripts\generate_checksums.py") (Join-Path $WindowsBuildRoot "releases")
}

Write-Host "Installer ready: $($Setup.FullName)"
exit 0
