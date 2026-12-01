# Deprecated entry point — forwards to windows_build/setup.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Write-Host "NOTE: scripts/setup_windows.ps1 now forwards to windows_build/setup.ps1"
& (Join-Path $Root "windows_build\setup.ps1")
exit $LASTEXITCODE
