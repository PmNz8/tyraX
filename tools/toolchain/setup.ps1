# Windows entry point for PS2DEV and OpenVCL setup.
[CmdletBinding()]
param(
    [string]$Root,
    [switch]$InstallHostDependencies
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'msys2.ps1')

if (-not $Root) {
    $Root = $env:TYRAX_PS2DEV
    if (-not $Root) {
        $Root = Join-Path $env:LOCALAPPDATA 'tyra-editor/toolchain/ps2dev'
    }
}
if ($InstallHostDependencies) {
    & (Join-Path $PSScriptRoot 'prepare-host.ps1') -Install
}
Invoke-TyraXToolchainScript -Script 'setup.sh' -Paths $Root
