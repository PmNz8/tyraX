param(
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)][string]$Owner
)
$ErrorActionPreference = 'Stop'
$root18 = [IO.Path]::GetFullPath($Root)
$owner18 = (Resolve-Path -LiteralPath $Owner).Path
if (Test-Path -LiteralPath $root18) { throw 'Choose a new, short output directory.' }
$code18 = $PSScriptRoot
$empty18 = Join-Path $root18 'no-emulator'
$parent18 = Join-Path $root18 'b'
$src18 = Join-Path $root18 'src17'
$models18 = Join-Path $root18 'models'
$env:PYTHONUTF8 = '1'
$env:PYTHONOPTIMIZE = ''
$env:PYTHONPATH = ''
$env:H18_REVISION = '17bf35d8468b2dfed7b14dac86ae5a34ba5036aa'
function Invoke-Stage18Python {
    $ErrorActionPreference = 'Continue'
    & py -3.14 -S -B -u @args 2>&1 | ForEach-Object { Write-Output $_.ToString() }
    $nativeExit = $LASTEXITCODE
    if ($nativeExit -ne 0) { throw "Stage 18 command failed with exit code $nativeExit" }
}
Push-Location -LiteralPath $code18
try {
    Invoke-Stage18Python -I restore18.py $root18 $owner18
    & (Join-Path $src18 'rebuild17.ps1') -Root $parent18 -Owner (Join-Path $owner18 'zrodla17') -Portable -Pcsx2Dir $empty18
    & ./environment18.ps1 -Parent $parent18 -Source17 $src18 -Area $root18 -Models $models18 -Run finish -Pcsx2Dir $empty18
    Invoke-Stage18Python author18.py draft6
    Invoke-Stage18Python flora18.py atlas10 512 layered mip soft wood grass
    Invoke-Stage18Python summit18.py draft6 atlas10 skirts
    Invoke-Stage18Python audit18.py draft6 atlas10
    Invoke-Stage18Python release18.py
    Invoke-Stage18Python rim18.py build
    Invoke-Stage18Python sample18.py build
    Invoke-Stage18Python receipt18.py
    Invoke-Stage18Python habitat18.py census
    Invoke-Stage18Python freeze18.py --initial build
    Invoke-Stage18Python freeze18.py build
    Invoke-Stage18Python supplement18.py
    Invoke-Stage18Python canopy18.py build seal
    Invoke-Stage18Python layers18.py build seal
} finally {
    Pop-Location
}
