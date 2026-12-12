param(
    [Parameter(Mandatory=$true)][string]$WorkDirectory,
    [string]$Bundle,
    [string]$RecoveryRoot = 'E:\TyraX-PR20-restore',
    [string]$WorkspaceRoot = 'F:\CD\PS2_ALT',
    [string]$Pcsx2Dir = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2'
)
if (-not $Bundle) { $Bundle = Join-Path $PSScriptRoot '..\..' }
$bundlePath = (Resolve-Path -LiteralPath $Bundle -ErrorAction Stop).Path
if (-not (Test-Path -LiteralPath (Join-Path $bundlePath 'PACKAGE16.json'))) {
    throw 'Extract the private stage 16 kit first.'
}
$env:H16_BASE = $bundlePath
$env:H16_MODELS = Join-Path $bundlePath 'models'
$env:H16_INPUT = Join-Path $bundlePath 'kit\large-maps-15'
$env:H2ROOT = $WorkspaceRoot
$env:H2WORK = [System.IO.Path]::GetFullPath($WorkDirectory)
$env:H9_RESULTS = Join-Path $env:H2WORK 'results'
$env:H2SRC = Join-Path $RecoveryRoot 'inputs'
$env:H9_MEDIA = Join-Path $bundlePath 'kit\media'
$env:H2HOST = Join-Path $bundlePath 'kit\host'
$env:H2ISO = Join-Path $env:H2WORK 'candidate.iso'
$env:H16_DISC = $env:H2ISO
$env:H16_CONTROL_DISC = Join-Path $env:H2WORK 'baseline.iso'
$env:TYRAX_EE_RUNTIME = Join-Path $bundlePath 'tools\ee-runtime'
$env:PS2DEV = Join-Path $bundlePath 'tools\ps2dev'
$env:PS2SDK = Join-Path $env:PS2DEV 'ps2sdk'
$env:TYRAX_PCSX2 = Join-Path $Pcsx2Dir 'pcsx2-qt.exe'
$env:TYRAX_PCSX2_INI = Join-Path $Pcsx2Dir 'inis\PCSX2.ini'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = Join-Path $bundlePath 'tools\py'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$compilerDir = Join-Path $RecoveryRoot 'tools\mingw64\bin'
$priorPath = $env:PATH -split ';' | Where-Object { $_ -and $_ -ne $compilerDir }
$env:PATH = (@($compilerDir) + @($priorPath)) -join ';'
