# Native terrain archive trial

The local trial ran once in `F:\CD\PS2_TEST\work\native-scene-attempt`. The stage's own `repro/README.md` specifies the native A build. The fresh executable linked successfully, but the original player's object file is absent from the source archive. Source reconstruction stopped at the comparison with the frozen measured and playable projects. [Observed differences](report.md) · [SHA-256 receipts](native-attempt.json)

## Recorded build

The following paths are relative to the workspace root. `inputs/native-stage3` is the extraction of `build-terrain-stage3.zip`. One archived scene and one documented instrumenter configuration apply to this comparison. The camera header is under `repro/camera` in the ZIP. A scratch copy places it under `stage2-tools/camera`, where the unchanged instrumenter looks for it.

```powershell
$ws = (Get-Location).Path.Replace('\','/')
$native = "$ws/inputs/native-stage3"
$trial = "$ws/work/native-scene-attempt"
$project = "$trial/t2m"
$tools = "$trial/stage2-tools"
$env:TYRAX_MSYS2_ROOT = 'F:\CC\TYRAX\tyraX\.tyrax-tools\msys64'
$cache = "$env:LOCALAPPDATA/tyra-editor/native-build/tyra-engine-40d45676/tyra"
$sdk = "$env:LOCALAPPDATA/tyra-editor/toolchain/ps2dev"

# New directory for this recorded trial.
New-Item -ItemType Directory -Path $trial -ErrorAction Stop | Out-Null
Copy-Item -LiteralPath "$native/reference/scene" -Destination $project -Recurse
New-Item -ItemType Directory -Path "$tools/camera" -Force | Out-Null
foreach ($file in 'instrument.py','stage2.hpp','visual.inc','build_game.sh') {
    Copy-Item -LiteralPath "$native/repro/stage2-tools/$file" -Destination $tools
}
Copy-Item -LiteralPath "$native/repro/camera/terrain_benchmark_route.hpp" -Destination "$tools/camera"
& "$ws/tyraX/build/tyrax-editor.exe" --build $project
if ($LASTEXITCODE) { throw 'PR2 generation/build failed' }
py -3.14 -B "$tools/instrument.py" $project --default-material 1
if ($LASTEXITCODE) { throw 'Stage 2 instrumentation failed' }
$env:MSYSTEM = 'UCRT64'
$env:CHERE_INVOKING = '1'
& "$env:TYRAX_MSYS2_ROOT/usr/bin/bash.exe" --login "$tools/build_game.sh" $project $cache $sdk
if ($LASTEXITCODE) { throw 'Native A stock build failed' }
```

The comparison uses the unmodified `inputs/stage1/buildkit/inputs.json`. It hashes the file bytes at each original relative path under `inc/` or `src/`. A missing path and an empty file are distinct. The same procedure covers each of the 27 entries under `obj-stage2/`. For each comparison arm, the receipt gives the actual and expected SHA-256 for every differing or missing source. The raw before/after hashes of all 77 paths, compiler output, ELF and full symbols are under `work/native-scene-attempt` in the handoff. The partially restored directories include only content matching the frozen manifest. [Source inventory](reconstruction.json)
