# Windows entry point for the shared PS2DEV/OpenVCL game build.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Project,
    [Parameter(Mandatory=$true)][string]$Engine,
    [Parameter(Mandatory=$true)][string]$Cache,
    [Parameter(Mandatory=$true)][string]$Toolchain,
    [switch]$PrepareHost,
    [switch]$Rebuild
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'msys2.ps1')

if ($PrepareHost) {
    & (Join-Path $PSScriptRoot 'prepare-host.ps1') -Install
}
$rebuildFlag = if ($Rebuild) { '1' } else { '0' }
Invoke-TyraXToolchainScript -Script 'native-build.sh' -Paths @($Project, $Engine, $Cache, $Toolchain) -Options $rebuildFlag
