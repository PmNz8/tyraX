[CmdletBinding()]
param(
    [string]$EngineRoot = $env:TYRAX_ENGINE_ROOT,
    [string]$Ps2dev = $env:PS2DEV,
    [string]$MsysRoot = $env:TYRAX_MSYS2_ROOT
)
$ErrorActionPreference = 'Stop'
if (!$MsysRoot) { $MsysRoot = Join-Path $env:SystemDrive 'msys64' }
if (!$EngineRoot -or !$Ps2dev) {
    throw 'Pass -EngineRoot and -Ps2dev, or set TYRAX_ENGINE_ROOT and PS2DEV.'
}
$paths = foreach ($path in @((Join-Path $PSScriptRoot 'build.sh'), $EngineRoot, $Ps2dev)) {
    $resolved = (Resolve-Path -LiteralPath $path).Path
    & (Join-Path $MsysRoot 'usr/bin/cygpath.exe') -u $resolved
    if ($LASTEXITCODE) { throw "Cannot translate $resolved" }
}
& (Join-Path $MsysRoot 'usr/bin/bash.exe') --login @paths
exit $LASTEXITCODE
