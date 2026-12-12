param(
    [Parameter(Mandatory=$true)][string]$Root,
    [string]$BaseDirectory,
    [string]$InputsDirectory,
    [switch]$NorthwestProbe,
    [switch]$FocusProbe,
    [switch]$TransferProbe,
    [string]$Pcsx2Dir = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2'
)
$root17 = [System.IO.Path]::GetFullPath($Root)
if (-not $BaseDirectory) { $BaseDirectory = Join-Path $root17 'base' }
$base17 = (Resolve-Path -LiteralPath $BaseDirectory -ErrorAction Stop).Path
$runtime17 = Join-Path $base17 'bundle\kit\large-maps-16'
$source17 = $PSScriptRoot
if (($FocusProbe -and $NorthwestProbe) -or ($TransferProbe -and ($FocusProbe -or $NorthwestProbe))) { throw 'Choose one probe directory.' }
$work17 = if ($NorthwestProbe) { 'NW17' } elseif ($FocusProbe) { 'focus17' } elseif ($TransferProbe) { 'Rise17' } else { 'final' }
. (Join-Path $runtime17 'environment16.ps1') -WorkDirectory (Join-Path $root17 $work17) -WorkspaceRoot $base17 -RecoveryRoot (Join-Path $base17 'local') -Pcsx2Dir $Pcsx2Dir
if ($InputsDirectory) { $env:H2SRC = (Resolve-Path -LiteralPath $InputsDirectory -ErrorAction Stop).Path }
$env:PYTHONPATH = "$base17\modules;$source17;$base17\pr24;$runtime17;$base17\bundle\kit\large-maps-15;$env:PYTHONPATH"
$env:H17_ROOT = $root17
$env:H17_SOURCE = Join-Path $base17 'pr24\results'
$env:H17_BASE = Join-Path $base17 'game'
$env:H17_BAKE = Join-Path $root17 'dane'
$env:H17_REVISION = '1d24255e7f82df1e48b9e1964769c2142c3e33ed'
