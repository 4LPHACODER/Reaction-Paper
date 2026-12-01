# Build Reaction Paper Windows executables with PyInstaller.
[CmdletBinding()]
param(
    [ValidateSet("Onedir", "Onefile", "Debug", "All")]
    [string]$Mode = "Onedir",
    [switch]$Clean,
    [switch]$SkipTests,
    [switch]$CreateInstaller
)

$ErrorActionPreference = "Stop"

if (-not $IsWindows -and $env:OS -ne "Windows_NT") {
    Write-Host "ERROR: windows_build/build.ps1 requires Windows (cannot cross-compile from Linux)."
    exit 2
}

$WindowsBuildRoot = $PSScriptRoot
$ProjectRoot = Split-Path -Parent $WindowsBuildRoot
Set-Location $ProjectRoot

$VenvPython = Join-Path $WindowsBuildRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Venv missing — running setup.ps1"
    & (Join-Path $WindowsBuildRoot "setup.ps1")
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$LogDir = Join-Path $WindowsBuildRoot "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$LogFile = Join-Path $LogDir "build-$Stamp.log"
function Log([string]$Msg) {
    $line = "[{0}] {1}" -f (Get-Date -Format o), $Msg
    Write-Host $line
    Add-Content -Path $LogFile -Value $line
}

$Version = & $VenvPython -c "from src.core.version import __version__; print(__version__)"
Log "Building Reaction Paper v$Version mode=$Mode"

if ($Clean) {
    & (Join-Path $WindowsBuildRoot "clean.ps1")
}

& $VenvPython (Join-Path $WindowsBuildRoot "scripts\check_dependencies.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $VenvPython (Join-Path $WindowsBuildRoot "scripts\verify_model.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $VenvPython (Join-Path $WindowsBuildRoot "scripts\prepare_assets.py")
& $VenvPython (Join-Path $WindowsBuildRoot "scripts\generate_version_info.py")

$TestsSkipped = $false
if ($SkipTests) {
    Log "Tests SKIPPED by -SkipTests"
    $TestsSkipped = $true
} else {
    $env:QT_QPA_PLATFORM = "offscreen"
    & $VenvPython -m pytest tests/test_round_timeout_progression.py tests/ -q --tb=line
    if ($LASTEXITCODE -ne 0) {
        Log "ERROR: pytest failed"
        exit $LASTEXITCODE
    }
}

$env:RP_EXCLUDE_MUSIC = "1"
$WorkPath = Join-Path $WindowsBuildRoot "build"
$modes = @()
if ($Mode -eq "All") { $modes = @("Onedir", "Onefile", "Debug") } else { $modes = @($Mode) }

foreach ($m in $modes) {
    switch ($m) {
        "Onedir" {
            $spec = Join-Path $WindowsBuildRoot "specs\reaction_paper_onedir.spec"
            $dist = Join-Path $WindowsBuildRoot "dist\onedir"
            $name = "ReactionPaper.exe"
        }
        "Onefile" {
            $spec = Join-Path $WindowsBuildRoot "specs\reaction_paper_onefile.spec"
            $dist = Join-Path $WindowsBuildRoot "dist\onefile"
            $name = "ReactionPaper.exe"
        }
        "Debug" {
            $spec = Join-Path $WindowsBuildRoot "specs\reaction_paper_debug.spec"
            $dist = Join-Path $WindowsBuildRoot "dist\debug"
            $name = "ReactionPaper_Debug.exe"
        }
    }
    New-Item -ItemType Directory -Force -Path $dist | Out-Null
    Log "PyInstaller $m -> $dist"
    & $VenvPython -m PyInstaller --noconfirm --clean --workpath $WorkPath --distpath $dist $spec
    if ($LASTEXITCODE -ne 0) {
        Log "ERROR: PyInstaller failed for $m"
        exit $LASTEXITCODE
    }

    $exe = Get-ChildItem -Path $dist -Recurse -Filter $name | Select-Object -First 1
    if (-not $exe) {
        Log "ERROR: expected $name under $dist"
        exit 1
    }
    $onedirRoot = $null
    if ($m -ne "Onefile") { $onedirRoot = $exe.Directory.FullName }
    $verifyArgs = @($exe.FullName, "--expect-name", $name)
    if ($onedirRoot) { $verifyArgs += @("--onedir-root", $onedirRoot) }
    & $VenvPython (Join-Path $WindowsBuildRoot "scripts\verify_executable.py") @verifyArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    & $VenvPython (Join-Path $WindowsBuildRoot "scripts\smoke_test.py") $exe.FullName
    if ($LASTEXITCODE -ne 0) {
        Log "ERROR: smoke test failed for $m"
        exit $LASTEXITCODE
    }

    $pkgMode = $m.ToLower()
    & $VenvPython (Join-Path $WindowsBuildRoot "scripts\package_release.py") --mode $pkgMode
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Log "Completed $m -> $($exe.FullName)"
}

& $VenvPython (Join-Path $WindowsBuildRoot "scripts\generate_checksums.py") (Join-Path $WindowsBuildRoot "releases")

if ($CreateInstaller) {
    & (Join-Path $WindowsBuildRoot "installer\build_installer.ps1")
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$Report = Join-Path $WindowsBuildRoot "releases\BUILD_REPORT.txt"
@"
Reaction Paper Windows build report
Version: $Version
Mode: $Mode
TestsSkipped: $TestsSkipped
Time: $(Get-Date -Format o)
Log: $LogFile
Unsigned: yes (no code signing performed)
Music: excluded by default (user-import)
"@ | Set-Content -Path $Report -Encoding UTF8

Log "Build finished. Releases: $(Join-Path $WindowsBuildRoot 'releases')"
if ($TestsSkipped) { Log "NOTE: tests were skipped" }
exit 0
