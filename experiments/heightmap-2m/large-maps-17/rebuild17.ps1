param(
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)][string]$Owner,
    [switch]$Portable,
    [string]$Pcsx2Dir = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2'
)
$ErrorActionPreference = 'Stop'
$Root = [System.IO.Path]::GetFullPath($Root)
$Owner = (Resolve-Path -LiteralPath $Owner).Path
if (Test-Path -LiteralPath $Root) { throw 'Choose a new short work directory.' }
$code17 = $PSScriptRoot
$rec17 = Join-Path $Root 'base'
function Invoke-Stage17Python {
    # In Windows PowerShell, redirected compiler diagnostics can be
    # NativeCommandError records even when the child exits successfully.
    $ErrorActionPreference = 'Continue'
    & py -3.14 -S -B -u @args 2>&1 | ForEach-Object { Write-Output $_.ToString() }
    $nativeExit = $LASTEXITCODE
    if ($nativeExit -ne 0) { throw "Stage 17 command failed with exit code $nativeExit" }
}
Push-Location -LiteralPath $code17
try {
    $items17 = @('recover24.py', $rec17, '--owner', $Owner)
    if ($Portable) { $items17 += '--portable' }
    Invoke-Stage17Python @items17
    Set-Location -LiteralPath (Join-Path $rec17 'bundle\kit\large-maps-16')
    . ./environment16.ps1 -WorkDirectory (Join-Path $rec17 'game') -WorkspaceRoot $rec17 -RecoveryRoot (Join-Path $rec17 'local') -Pcsx2Dir $Pcsx2Dir
    $env:PYTHONPATH = "$rec17\modules;$env:PYTHONPATH"
    Invoke-Stage17Python restore16.py --source "$rec17/receipts" --art --dvd minC C16 CX tripC returnC proofC proofCX minCX idC
    Set-Location -LiteralPath $code17
    & ./environment17.ps1 -Root $Root -Pcsx2Dir $Pcsx2Dir
    Invoke-Stage17Python bake17.py sun author pack-full albedo pack-albedo local pack-local sunlit pack-sun
    Invoke-Stage17Python flight17.py
    Invoke-Stage17Python audit17.py full albedo local sun
    Invoke-Stage17Python lightproof17.py
    Invoke-Stage17Python release17.py
    Invoke-Stage17Python seal17.py
    # Child script scopes keep the caller's Root stable. Dot-sourcing
    # environment17.ps1 with the queued path would also replace Root and
    # make H17_BAKE point inside playq instead of the primary recovery.
    $queued17 = Join-Path $Root 'playq'
    & ./environment17.ps1 -Root $queued17 -BaseDirectory $rec17 -Pcsx2Dir $Pcsx2Dir
    $env:H17_BAKE = Join-Path $Root 'dane'
    Invoke-Stage17Python playq17.py
    & ./environment17.ps1 -Root $Root -Pcsx2Dir $Pcsx2Dir
} finally {
    Pop-Location
}
