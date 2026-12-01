# Deprecated entry point — forwards to windows_build/build.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Write-Host "NOTE: scripts/build_windows.ps1 now forwards to windows_build/build.ps1 -Mode Onedir"
& (Join-Path $Root "windows_build\build.ps1") -Mode Onedir @args
exit $LASTEXITCODE
