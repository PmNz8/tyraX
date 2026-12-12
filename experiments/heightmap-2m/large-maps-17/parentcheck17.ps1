param(
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)][string]$Pcsx2Dir,
    [switch]$VerifyOnly
)
# The offline rebuild never starts an emulator. This is the separate
# optical control from the same five inputs, without a stage 16 report ZIP.
$ErrorActionPreference = 'Stop'
$base17 = (Resolve-Path -LiteralPath (Join-Path $Root 'base')).Path
$emu17 = (Resolve-Path -LiteralPath $Pcsx2Dir).Path
$game17 = Join-Path $base17 'game'
$kit17 = Join-Path $base17 'bundle\kit\large-maps-16'
Push-Location -LiteralPath $kit17
try {
    . ./environment16.ps1 -WorkDirectory $game17 -WorkspaceRoot $base17 -RecoveryRoot (Join-Path $base17 'local') -Pcsx2Dir $emu17
    $env:PYTHONPATH = "$base17\modules;$env:PYTHONPATH"
    $receipt17 = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $base17 'receipts\SOURCES.json') | ConvertFrom-Json
    $disc17 = (Get-FileHash -LiteralPath (Join-Path $game17 'candidate.iso') -Algorithm SHA256).Hash
    if ($disc17 -ne $receipt17.disc.sha256) { throw 'Unexpected C16b disc' }
    foreach ($arm17 in @('minC','C16')) {
        $hash17 = (Get-FileHash -LiteralPath (Join-Path $game17 "builds\$arm17\H6.elf") -Algorithm SHA256).Hash
        if ($hash17 -ne $receipt17.builds.$arm17.elf) { throw "Unexpected program $arm17" }
    }
    if ($VerifyOnly) { Write-Output "C16b optical controls verified on disk ($disc17)"; return }
    foreach ($old17 in @('pad-standalone','results\standalone16.json','results\C16\speed20-q1_10_1_3','results\C16\speed40-q1_10_1_3')) {
        if (Test-Path -LiteralPath (Join-Path $game17 $old17)) { throw "Use a fresh build. Existing parent run at $old17" }
    }
    & py -3.14 -S -B -u disc_input16.py minC
    if ($LASTEXITCODE) { throw 'Optical boot or controller failed' }
    & py -3.14 -S -B -u lab16.py 'C16:speed20-q1_10_1_3:speed40-q1_10_1_3'
    if ($LASTEXITCODE) { throw 'Flight controls failed' }
    $play17 = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $game17 'results\standalone16.json') | ConvertFrom-Json
    if ($play17.disc -ne $disc17 -or $play17.elf -ne $receipt17.builds.minC.elf -or
        $play17.profile -ne $receipt17.profile -or $play17.hostfs -or $play17.override) {
        throw 'C16b untimed launch disagrees with the upstream receipt'
    }
    foreach ($speed17 in @(20,40)) {
        $job17 = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $game17 "results\C16\speed$speed17-q1_10_1_3\run.json") | ConvertFrom-Json
        if ($job17.disc -ne $disc17 -or $job17.elf -ne $receipt17.builds.C16.elf -or
            $job17.profile -ne $play17.profile -or $job17.application -ne $play17.pcsx2 -or
            $job17.bios -ne $play17.bios) { throw "C16b control mismatch at $speed17 m/s" }
    }
    Write-Output "C16b optical launch and both speed controls verified ($disc17)"
} finally {
    Pop-Location
}
