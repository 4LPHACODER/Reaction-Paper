# Verify existing Windows build outputs.
$ErrorActionPreference = "Stop"

if (-not $IsWindows -and $env:OS -ne "Windows_NT") {
    Write-Host "ERROR: verify_build.ps1 expects a Windows host with built .exe files."
    exit 2
}

$WindowsBuildRoot = $PSScriptRoot
$ProjectRoot = Split-Path -Parent $WindowsBuildRoot
$VenvPython = Join-Path $WindowsBuildRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "ERROR: missing windows_build/.venv — run setup.ps1 first"
    exit 1
}

$exe = Get-ChildItem -Path (Join-Path $WindowsBuildRoot "dist") -Recurse -Filter "ReactionPaper.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $exe) {
    Write-Host "ERROR: no ReactionPaper.exe under windows_build/dist"
    exit 1
}

& $VenvPython (Join-Path $WindowsBuildRoot "scripts\verify_executable.py") $exe.FullName --expect-name ReactionPaper.exe --onedir-root $exe.Directory.FullName
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $VenvPython (Join-Path $WindowsBuildRoot "scripts\smoke_test.py") $exe.FullName
exit $LASTEXITCODE
