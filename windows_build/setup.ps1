# Setup Windows build virtualenv for Reaction Paper.
$ErrorActionPreference = "Stop"

if (-not $IsWindows -and $env:OS -ne "Windows_NT") {
    Write-Host "ERROR: windows_build/setup.ps1 requires Windows."
    Write-Host "On Fedora/Linux prepare configs only; run this script on Windows or GitHub Actions."
    exit 2
}

$WindowsBuildRoot = $PSScriptRoot
$ProjectRoot = Split-Path -Parent $WindowsBuildRoot
Set-Location $ProjectRoot

Write-Host "Project root: $ProjectRoot"
$Arch = [Environment]::Is64BitOperatingSystem
if (-not $Arch) {
    Write-Host "ERROR: 64-bit Windows required."
    exit 1
}

$Python = Get-Command python -ErrorAction SilentlyContinue
if (-not $Python) {
    Write-Host "ERROR: Python not found on PATH. Install Python 3.11 x64."
    exit 1
}

$Ver = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($Ver -ne "3.11") {
    Write-Host "WARNING: Detected Python $Ver — recommended is 3.11 x64."
}

$VenvDir = Join-Path $WindowsBuildRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating venv at $VenvDir"
    & python -m venv $VenvDir
}

& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r (Join-Path $WindowsBuildRoot "requirements-build.txt")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $VenvPython (Join-Path $WindowsBuildRoot "scripts\check_environment.py")
& $VenvPython (Join-Path $WindowsBuildRoot "scripts\check_dependencies.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$Model = Join-Path $ProjectRoot "models\face_landmarker.task"
if (-not (Test-Path $Model)) {
    Write-Host "Downloading Face Landmarker model..."
    & $VenvPython (Join-Path $ProjectRoot "scripts\download_models.py")
}
& $VenvPython (Join-Path $WindowsBuildRoot "scripts\verify_model.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $VenvPython (Join-Path $WindowsBuildRoot "scripts\prepare_assets.py")
& $VenvPython (Join-Path $WindowsBuildRoot "scripts\generate_version_info.py")

foreach ($d in @("build", "dist", "releases", "logs")) {
    $p = Join-Path $WindowsBuildRoot $d
    New-Item -ItemType Directory -Force -Path $p | Out-Null
    $keep = Join-Path $p ".gitkeep"
    if (-not (Test-Path $keep)) { New-Item -ItemType File -Path $keep | Out-Null }
}

Write-Host "Setup complete. Next: .\windows_build\build.ps1 -Mode Onedir"
exit 0
