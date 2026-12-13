param(
    [Parameter(Mandatory=$true)][string]$Parent,
    [Parameter(Mandatory=$true)][string]$Area,
    [Parameter(Mandatory=$true)][string]$Models,
    [string]$Run = 'work',
    [string]$Source17,
    [string]$Pcsx2Dir = (Join-Path (Split-Path -Parent ([IO.Path]::GetFullPath($Area))) '.tyrax-tools\PCSX2')
)
if (!$Source17) { $Source17 = Join-Path $PSScriptRoot '..\large-maps-17' }
$env:H18_PARENT = (Resolve-Path -LiteralPath $Parent).Path
$env:H18_LAB = [IO.Path]::GetFullPath($Area)
$env:H18_MODELS = (Resolve-Path -LiteralPath $Models).Path
$env:H18_17 = (Resolve-Path -LiteralPath $Source17).Path
$env:H18_DATA = Join-Path $env:H18_LAB 'data'
if ($Run -notmatch '^[a-zA-Z0-9_-]+$') { throw 'Choose a single run name.' }
. (Join-Path $env:H18_17 'environment17.ps1') -Root (Join-Path $env:H18_LAB $Run) -BaseDirectory (Join-Path $env:H18_PARENT 'base') -Pcsx2Dir $Pcsx2Dir
$env:H17_BAKE = Join-Path $env:H18_PARENT 'dane'
$env:PYTHONPATH = "$PSScriptRoot;$env:PYTHONPATH"
