# Clean application-managed Windows build outputs only.
param(
    [switch]$Releases,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$WindowsBuildRoot = $PSScriptRoot

if (-not $IsWindows -and $env:OS -ne "Windows_NT") {
    # Allow cleanup of empty placeholders from Linux too, but only under windows_build.
    Write-Host "Cleaning windows_build outputs from non-Windows host (no exe generation)."
}

function Clear-ManagedDir([string]$Name) {
    $dir = Join-Path $WindowsBuildRoot $Name
    if (-not (Test-Path $dir)) { return }
    Get-ChildItem -Force $dir | Where-Object { $_.Name -ne ".gitkeep" } | Remove-Item -Recurse -Force
    $keep = Join-Path $dir ".gitkeep"
    if (-not (Test-Path $keep)) { New-Item -ItemType File -Path $keep | Out-Null }
    Write-Host "Cleaned $dir"
}

Clear-ManagedDir "build"
Clear-ManagedDir "dist"

if ($Releases) {
    if (-not $Force) {
        $ans = Read-Host "Delete windows_build/releases contents? Type YES to confirm"
        if ($ans -ne "YES") {
            Write-Host "Skipped releases cleanup"
            exit 0
        }
    }
    Clear-ManagedDir "releases"
}

Write-Host "Done."
exit 0
