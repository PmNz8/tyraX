# Windows entry point for checking or provisioning the MSYS2 host packages.
[CmdletBinding()]
param([switch]$Install)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'msys2.ps1')

$mode = if ($Install) { '--install' } else { '--check' }
Invoke-TyraXToolchainScript -Script 'prepare-host.sh' -Options $mode
