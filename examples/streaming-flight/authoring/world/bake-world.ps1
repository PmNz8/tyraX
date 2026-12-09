param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('preview-1024', 'trial-4096', 'final-16384')]
    [string]$Profile,

    [string]$Source = '',
    [string]$Revision = ''
)

$scriptRoot = Split-Path -Parent $PSCommandPath
$repoRoot = [IO.Path]::GetFullPath((Join-Path $scriptRoot '..\..\..\..'))
$toolRoot = Join-Path $repoRoot '.tyrax-tools\streaming'
$hesiodRoot = Join-Path $toolRoot 'hesiod_v0.6.0\hesiod_v0.6.0'
$graphScript = Join-Path $scriptRoot 'make-hesiod-graphs.ps1'
$graphName = if ([string]::IsNullOrWhiteSpace($Revision)) { "$Profile.hsd" } else { "$Revision-$Profile.hsd" }
$graphPath = Join-Path $scriptRoot "graphs\$graphName"

if ([string]::IsNullOrWhiteSpace($Source)) {
    $Source = Join-Path $scriptRoot 'source\terrain-source.hsd'
}
if (-not (Test-Path -LiteralPath (Join-Path $hesiodRoot 'hesiod.exe'))) {
    throw "Hesiod package is missing: $hesiodRoot"
}

& powershell -NoProfile -ExecutionPolicy Bypass -File $graphScript -Profile $Profile -Source $Source -Revision $Revision | Out-Null
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $graphPath)) {
    throw "Graph variant was not generated: $graphPath"
}

$exportRelative = switch ($Profile) {
    'preview-1024' { 'preview-1024' }
    'trial-4096' { 'trial-4096' }
    'final-16384' { 'final-16384' }
}
if (-not [string]::IsNullOrWhiteSpace($Revision)) {
    $exportRelative = Join-Path $Revision $exportRelative
}
$bakeRoot = Join-Path $toolRoot "map\bakes\$exportRelative"
$pngPath = Join-Path $bakeRoot 'terrain.png'
New-Item -ItemType Directory -Force -Path $bakeRoot | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$stdoutPath = Join-Path $bakeRoot "hesiod-$stamp.out.log"
$stderrPath = Join-Path $bakeRoot "hesiod-$stamp.err.log"
$recordPath = Join-Path $bakeRoot "bake-$stamp.json"

# Hesiod 0.6.0's Windows parser does not expose --min-memory or
# --force-sequential; the graph's VA_DISK_LRU configuration is retained and
# the exact supported batch command is recorded here.
$arguments = '"--batch=' + $graphPath + '"'
$started = Get-Date
$watch = [Diagnostics.Stopwatch]::StartNew()
$process = Start-Process -FilePath (Join-Path $hesiodRoot 'hesiod.exe') -ArgumentList $arguments -WorkingDirectory $hesiodRoot -WindowStyle Hidden -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath -PassThru
# Keep the process handle open until its exit status has been collected.
$null = $process.Handle
$peakWorkingSet = 0L
while (-not $process.HasExited) {
    $process.Refresh()
    if ($process.WorkingSet64 -gt $peakWorkingSet) {
        $peakWorkingSet = $process.WorkingSet64
    }
    Start-Sleep -Milliseconds 250
}
$process.WaitForExit()
$process.Refresh()
$exitCode = $process.ExitCode
$watch.Stop()

if (($null -ne $exitCode -and $exitCode -ne 0) -or
    -not (Test-Path -LiteralPath $pngPath) -or
    (Get-Item -LiteralPath $pngPath).LastWriteTimeUtc -lt $started.ToUniversalTime()) {
    throw "Hesiod exited without exporting $pngPath (exit $exitCode); see $stderrPath"
}
$pngStream = [IO.File]::OpenRead($pngPath)
$bytes = New-Object byte[] 26
try { $headerBytes = $pngStream.Read($bytes, 0, $bytes.Length) } finally { $pngStream.Dispose() }
if ($headerBytes -ne 26 -or [BitConverter]::ToString($bytes, 0, 8) -ne '89-50-4E-47-0D-0A-1A-0A' -or
    $bytes[24] -ne 16 -or $bytes[25] -ne 0) {
    throw "Expected a 16-bit grayscale PNG, not the exported format at $pngPath"
}
$expected = switch ($Profile) {
    'preview-1024' { 1024 }
    'trial-4096' { 4096 }
    'final-16384' { 16384 }
}
$width = [System.Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($bytes, 16))
$height = [System.Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($bytes, 20))
if ($width -ne $expected -or $height -ne $expected) {
    throw "Exported dimensions are ${width}x${height}, expected ${expected}x${expected}"
}

$record = [ordered]@{
    profile = $Profile
    revision = $Revision
    source = $Source
    graph = $graphPath
    hesiod_version = '0.6.0'
    started = $started.ToString('o')
    elapsed_s = [math]::Round($watch.Elapsed.TotalSeconds, 3)
    exit_code = $exitCode
    peak_working_set_bytes = $peakWorkingSet
    output_png = $pngPath
    output_sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $pngPath).Hash
    dimensions = @($width, $height)
    bit_depth = 16
    color_type = 0
    stdout = $stdoutPath
    stderr = $stderrPath
}
$record | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $recordPath -Encoding UTF8
$record | ConvertTo-Json -Depth 10
