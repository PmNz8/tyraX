# Stage 3 DVD quadtree recovery

The Windows base is PR2 at `fb2e42f44c20a0f924c35b371a28a1f65cff58d5`. The recovery branch is `codex/quadtree-resume-stage3` on `PmNz8/tyraX`.

## Recovery checkpoint

All 214 entries in the recovered ZIP inventory passed SHA-256 verification. The 151 restored files in `experiments/terrain-dvd` give the original Git tree `f1ed440a3123afc4d2ce7dc964d125b703a16865`. The VIF report switch is applied to the engine. A stock build retains the periodic report. A quiet build requires the define on the engine translation unit.

The S2 and S3 generator arguments reproduced the final S2b and S3b overlays. All 15 source files in each matched byte for byte and both generated JSON manifests matched as dictionaries. The recovery inventory, overlay digests and Windows toolchain/profile are in [the checkpoint manifests](experiments/quadtree-resume/).

The Release editor, stock PS2 engine and generated smoke game built on Windows. The game booted in PCSX2. A second link verified the rebuilt quiet library and its VIF object in the map. All three DVD archives (compact Stage 1 and Stages 2 and 3) passed their supplied inventory checks. Path B uses their recoverable inputs with the PR2 generator. The full Stage 1 link kit is on the other PC.

Both planner configurations passed the host scale and lease controls. The 12 checkpoint replays matched the archived host summaries. The playable Stage 3 disc supplied 41 mapped game assets. Repacking the archived S3b diagnostic with those assets produced the original cold control ISO byte for byte. It booted from `cdrom0:` on this PC. Its eight frames included one 64 KiB read, 32 submissions, one publication and zero CRC errors. The playable archive also booted with three reads and nine publications by frame 209. See [the comparison](experiments/quadtree-resume/report.md) for the boundary between the archive control and a fresh PS2 benchmark.

## Reproduce from a fresh clone

Use separate, previously unused checkout and work directories. This machine uses `F:\CD\PS2_TEST` as the workspace. Its existing MSYS2 supplies UCRT64 GCC, CMake and Ninja. PS2DEV is under the current user's local application data.

```powershell
git clone --branch codex/quadtree-resume-stage3 --config core.autocrlf=false https://github.com/PmNz8/tyraX.git tyraX
Set-Location tyraX
$env:TYRAX_MSYS2_ROOT = 'F:\CC\TYRAX\tyraX\.tyrax-tools\msys64'
& .\tools\toolchain\prepare-host.ps1
& .\tools\toolchain\setup.ps1
$env:CMAKE_BUILD_PARALLEL_LEVEL = '6'
& .\build.ps1
$work = Join-Path (Split-Path (Get-Location)) 'work'
py -3.14 -B experiments/terrain-dvd/stage3/materialize3.py "$work/overlay-S2b" --variant S2
py -3.14 -B experiments/terrain-dvd/stage3/materialize3.py "$work/overlay-S3b" --variant S3
```

Keep the external `TyraX_quadtree_odzyskane_zrodla_etap3.zip` beside the checkout. Its SHA-256 is `446582a7ec3978cca1b0c29c238589601426f0b968a77b93d4d9c2d91a2d9f6a`. The extracted copy is `../inputs/recovered`, including `recovery/R16`, `recovery/libtyra.a`, and the frozen input map. Archive and local build evidence must be identified separately.

## Independent host controls

The scale fixture starts at its own root and can generate its original host store adapter directly. Omit `--host` for this path. A full fixed-checkpoint replay with `host.py` still takes the Q2 witness from the Stage 3 measurements. The lease, fence, publication and scale checks below exercise the recovered overlays.

```powershell
$stage3 = 'experiments/terrain-dvd/stage3'
$cxx = Join-Path $env:TYRAX_MSYS2_ROOT 'ucrt64/bin/g++.exe'
$index = (Resolve-Path '../inputs/recovered/recovery/R16/QINDEX.BIN').Path
foreach ($variant in 'S2b','S3b') {
    $overlay = "$work/overlay-$variant"
    $scale = "$work/scale/$variant"
    py -3.14 -B "$stage3/scale.py" --overlay $overlay --cxx $cxx --out $scale
    if ($LASTEXITCODE) { throw "Scale build failed for $variant" }
    py -3.14 -B "$stage3/check_more.py" --host "$scale/host" --overlay $overlay --index $index --cxx $cxx --scale $scale --out "$work/checks/$variant"
    if ($LASTEXITCODE) { throw "Lease or corner check failed for $variant" }
}
```
