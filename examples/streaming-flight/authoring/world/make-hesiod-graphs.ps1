param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('preview-1024', 'trial-4096', 'final-16384')]
    [string]$Profile,

    [string]$Source,
    [string]$OutputDirectory,
    [string]$Revision
)

$scriptRoot = Split-Path -Parent $PSCommandPath
if ([string]::IsNullOrWhiteSpace($Source)) {
    $Source = Join-Path $scriptRoot 'source\terrain-source.hsd'
}
if ([string]::IsNullOrWhiteSpace($OutputDirectory)) {
    $OutputDirectory = Join-Path $scriptRoot 'graphs'
}

$profiles = @{
    'preview-1024' = @{ Width = 1024; Tiles = 1; Export = 'preview-1024\terrain' }
    'trial-4096' = @{ Width = 4096; Tiles = 8; Export = 'trial-4096\terrain' }
    'final-16384' = @{ Width = 16384; Tiles = 32; Export = 'final-16384\terrain' }
}

$cfg = $profiles[$Profile]
if (-not (Test-Path -LiteralPath $Source)) {
    throw "Hesiod source graph not found: $Source"
}

$outputRoot = [IO.Path]::GetFullPath((Join-Path $scriptRoot '..\..\..\..\.tyrax-tools\streaming\map\bakes'))
$exportRelative = $cfg.Export
if (-not [string]::IsNullOrWhiteSpace($Revision)) {
    $exportRelative = Join-Path $Revision $exportRelative
}
$exportPath = Join-Path $outputRoot $exportRelative
New-Item -ItemType Directory -Force -Path $OutputDirectory,(Split-Path -Parent $exportPath) | Out-Null

$graph = Get-Content -LiteralPath $Source -Raw | ConvertFrom-Json
$graph.'Hesiod version' = 'v0.6.0'
$export = $graph.graph_manager.export_param
$export.'export_path' = ($exportPath -replace '\\', '/')
$export.'shape.x' = [int]$cfg.Width
$export.'shape.y' = [int]$cfg.Width
$export.'tiling.x' = [int]$cfg.Tiles
$export.'tiling.y' = [int]$cfg.Tiles
$export.'overlap' = 0.25

$model = $graph.graph_manager.graph_nodes.graph.model_config
$model.'shape.x' = [int]($cfg.Width / $cfg.Tiles)
$model.'shape.y' = [int]($cfg.Width / $cfg.Tiles)
$model.'tiling.x' = [int]$cfg.Tiles
$model.'tiling.y' = [int]$cfg.Tiles
$model.'overlap' = 0.25

# The graph is the same 8192 m world for every export.  Only the raster
# resolution and compute tiling differ between the preview, trial, and final
# bake profiles.
$graph.graph_manager.graph_nodes.graph.size = @(8192, 8192)

$graphName = if ([string]::IsNullOrWhiteSpace($Revision)) { "$Profile.hsd" } else { "$Revision-$Profile.hsd" }
$out = Join-Path $OutputDirectory $graphName
$json = $graph | ConvertTo-Json -Depth 100
[IO.File]::WriteAllText($out, $json, [Text.UTF8Encoding]::new($false))
Write-Output $out
