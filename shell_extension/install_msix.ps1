# Build and install the current MSIX package.
# Kept as a shortcut; build_msix.ps1 does the packaging, signing, and installation.

param(
    [switch]$RestartExplorer = $false
)

$ErrorActionPreference = "Stop"
& (Join-Path $PSScriptRoot "build_msix.ps1") -Install -RestartExplorer:$RestartExplorer
