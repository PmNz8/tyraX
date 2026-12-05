# Stage 3 DVD quadtree recovery

The Windows base is PR2 at `fb2e42f44c20a0f924c35b371a28a1f65cff58d5`. The recovery branch is `codex/quadtree-resume-stage3` on `PmNz8/tyraX`.

**ZABLOKOWANE at the fresh DVD baseline.** The single trial with the original native scene restored the `startFrame();` hook and produced a stock native ELF. The historical packager omitted `objects/bf34ba04ffb03ab4.json`. PR2 generated a scene with zero objects. The verified source inventory now covers **74/77** paths for measured `s2`, **75/77** for playable `s2final`, and **105/105** selected native archive paths. Recovery stopped at the manifest comparison pending originals from the old PC. [Trial and remaining paths](experiments/quadtree-resume/report.md)

The handoff for this checkpoint is `F:\CD\PS2_TEST\TyraX-PR2-etap3-przekazanie-native.zip`. Its internal `TRANSFER-SHA256.json` identifies every payload. The branch carries the sealed ZIP's byte count and SHA-256. [Current transfer receipt](https://github.com/PmNz8/tyraX/blob/codex/quadtree-resume-stage3/experiments/quadtree-resume/transfer.json)

## Recovery checkpoint

All 214 entries in the recovered ZIP inventory passed SHA-256 verification. The 151 restored files in `experiments/terrain-dvd` give the original Git tree `f1ed440a3123afc4d2ce7dc964d125b703a16865`. The VIF report switch is applied to the engine. A stock build retains the periodic report. A quiet build requires the define on the engine translation unit.

The S2 and S3 generator arguments reproduced the final S2b and S3b overlays. All 15 source files in each matched byte for byte and both generated JSON manifests matched as dictionaries. The recovery inventory, overlay digests and Windows toolchain/profile are in [the checkpoint manifests](experiments/quadtree-resume/).

The Release editor, stock PS2 engine and generated smoke game built on Windows. The game booted in PCSX2. A second link verified the rebuilt quiet library and its VIF object in the map. All three DVD archives (compact Stage 1 and Stages 2 and 3) passed their supplied inventory checks. The archived and fresh quiet libraries have identical object code sections. The 32 differing members contain the SDK's absolute user path in their read-only strings. [Library comparison](experiments/quadtree-resume/libraries.json)

Both planner configurations passed the host scale and lease controls. The 12 checkpoint replays matched the archived host summaries. The playable Stage 3 disc supplied 41 mapped game assets. Repacking the archived S3b diagnostic with those assets produced the original cold control ISO byte for byte. It booted from `cdrom0:` on this PC. Its eight frames included one 64 KiB read, 32 submissions, one publication and zero CRC errors. The playable archive also booted with three reads and nine publications by frame 209. See [the comparison](experiments/quadtree-resume/report.md) for the boundary between the archive control and a fresh PS2 benchmark.

The earlier optical controls completed both fault-injection runs through frame 719 and decoded every published cut. All six control ISO hashes matched. The full fresh timing, stability, seven-camera, deadline and RAM campaigns, the optimized candidate and its playable build remain pending. The playable control is `inputs/stage3/game/Skalna-Dolina-etap3.iso`. Its ELF is alongside it and the matching thin symbol file is `game-S3b/t2m.elf.sym` in the Stage 3 diagnostic tarball.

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

On another PC, unpack the handoff ZIP in a fresh directory. It contains the five input ZIPs, the verified partial projects, a Git bundle based on PR2, the stock and quiet libraries, and the results of the native and optical checks. Run the following in the checkout to restore the workspace layout. The workspace root here is the parent of the checkout.

```powershell
$ws = Split-Path (Get-Location)
$work = Join-Path $ws 'work'
$inputs = Join-Path $ws 'inputs'
$lab = 'experiments/quadtree-resume'
$env:PYTHONUTF8 = '1'
$cxx = Join-Path $env:TYRAX_MSYS2_ROOT 'ucrt64/bin/g++.exe'
$srcZips = @{
    stage1 = 'TyraX-quadtree-DVD-kompakt.zip'
    stage2 = 'TyraX-quadtree-DVD-etap2.zip'
    stage3 = 'TyraX-quadtree-DVD-etap3.zip'
    recovered = 'TyraX_quadtree_odzyskane_zrodla_etap3.zip'
    'native-stage3' = 'build-terrain-stage3.zip'
}
foreach ($key in $srcZips.Keys) {
    py -3.14 -m zipfile -e (Join-Path $ws $srcZips[$key]) "$inputs/$key"
    if ($LASTEXITCODE) { throw "Cannot extract $key" }
}
py -3.14 -m tarfile -e "$inputs/stage3/builds/diagnostic-builds.tar.xz" "$work/archival-fixtures"
py -3.14 -m tarfile -e "$work/path-b-sources.tar.xz" "$work/rebuilt"
py -3.14 -B "$lab/restore_disc_assets.py" "$inputs/stage3/game" "$work/disc-assets"
```

The two earlier PR2 donors supplied files matching the frozen manifest. The first used the original heightfield. The second also used native V256/D96, progressive NTSC, the material, the disc’s texture and the game's title ID. The later instrumented project used the exact archived descriptor and the native test tools. The commands below document how the three sources contributed to the checkpoint. The transfer includes the assembled partial projects ready to accept the old PC's remaining files. [Native trial recipe](experiments/quadtree-resume/native-attempt.md)

```powershell
$editor = (Resolve-Path 'build/tyrax-editor.exe').Path
py -3.14 -B "$lab/make_source_donor.py" --editor $editor --inputs $inputs --parent "$work/generator-template"
py -3.14 -B "$lab/make_source_donor.py" --editor $editor --inputs $inputs --parent "$work/generator-reference" --assets "$work/disc-assets"
# The native trial recipe supplies the third project in a fresh reproduction.
py -3.14 -B "$lab/recover_project.py" --inputs $inputs --repo . --assets "$work/disc-assets" --generated "$work/generator-template/t2m" --extra "$work/generator-reference/t2m" --extra "$inputs/native-stage3" --extra "$work/native-scene-attempt/t2m" --out "$work/rebuilt"
py -3.14 -B "$lab/check_routes.py" --inputs $inputs --header "$work/rebuilt/s2/inc/terrain_heights.gen.hpp" --fixtures "$work/archival-fixtures" --donor-elf "$work/generator-template/t2m/bin/t2m.elf" --cxx $cxx --out "$work/routes"
```

## Resume with the old PC's source files

The old packer read `%TEMP%\tyra-editor-test\s2` and `%TEMP%\tyra-editor-test\s2final`. Copy these directories to `$ws/from-old-pc/s2` and `$ws/from-old-pc/s2final`, or supply the four distinct file contents listed in the report. Both versions of `inc/scene_data.hpp`, either copy of `src/gen/scene_objects.gen.cpp`, and the measured `s2/src/terrain_game.cpp` complete the generated source inventory. For editor-level recovery also keep the original `objects/bf34ba04ffb03ab4.json`. The source builder takes the 27 build units, compile flags and link order from `stage1/buildkit/inputs.json`. The complete benchmark still requires a successful build and paired optical test.

```powershell
py -3.14 -B "$lab/recover_project.py" --inputs $inputs --repo . --assets "$work/disc-assets" --generated "$work/rebuilt/s2" --extra "$work/rebuilt/s2final" --extra "$inputs/native-stage3" --extra "$ws/from-old-pc/s2" --extra "$ws/from-old-pc/s2final" --out "$work/rebuilt"
if ($LASTEXITCODE) { throw 'Source recovery failed' }
$quiet = "$work/libraries/quiet/libtyra.a"
foreach ($arm in 'S2b','S3b') {
    py -3.14 -B "$lab/build_local_fixture.py" --stage1 "$inputs/stage1" --project "$work/rebuilt/s2" --repo . --overlay "$work/overlay-$arm" --library $quiet --out "$work/build-$arm"
    if ($LASTEXITCODE) { throw "Cannot build $arm" }
}
py -3.14 -B "$lab/build_local_fixture.py" --stage1 "$inputs/stage1" --project "$work/rebuilt/s2final" --repo . --overlay "$work/overlay-S3b" --library $quiet --out "$work/build-playable-S3b"
```

Alternatively, extract the full Stage 1 kit’s `buildkit/inputs.tar.xz` to a directory of digest-named blobs and pass that directory as `--extra` to `recover_project.py`. The same source-build commands apply. The original frozen-object builder is also available for a separate historical-library comparison.

To rebuild the quiet library on another machine, first build a smoke project with the new editor using `--new txsmoke <work-dir> 16 16 fpp 1` and `--build <absolute-path-to-txsmoke>`. Use its build log to locate the stock archive in the engine cache and pass the stock digest from that build. The local builder saves `library.json` beside its output. [Commands, compiler fingerprints and smoke ELF identities](experiments/quadtree-resume/environment.json)

```powershell
$stock = "$env:LOCALAPPDATA/tyra-editor/native-build/tyra-engine-40d45676/tyra/engine/bin/libtyra.a"
$stockSha = (Get-FileHash $stock -Algorithm SHA256).Hash
py -3.14 -B "$lab/build_local_quiet.py" --stock $stock --stock-sha256 $stockSha --out "$work/libraries/quiet-rebuilt"
```

Use the archived PCSX2 version and a local BIOS matching the filename in the reference profile. The calls below run the paired eight-frame cold test before a full campaign. The `--fresh` mode checks the full symbol ELF against the stripped ELF's loadable segments. Each run uses a new output directory. Set `$pcsx` and `$bios` to the emulator and BIOS paths on the current machine.

```powershell
$pcsx = "$ws/.tyrax-tools/PCSX2/pcsx2-qt.exe"
$bios = "$ws/.tyrax-tools/PCSX2/bios"
$argsCommon = @('--inputs',$inputs,'--repo','.', '--assets',"$work/disc-assets",'--pcsx2',$pcsx,'--bios',$bios,'--cache',"$work/pcsx2-cache",'--cxx',$cxx,'--variant','S3b','--case','cold')
$old = "$work/archival-fixtures/S3b/t2m.elf"
$new = "$work/build-S3b/bin/t2m.elf"
py -3.14 -B "$lab/optical_control.py" @argsCommon --elf $old --symbols "$old.sym" --out "$work/pair-S3b/archive"
if ($LASTEXITCODE) { throw 'Archive control failed' }
py -3.14 -B "$lab/optical_control.py" @argsCommon --elf $new --symbols "$new.sym" --out "$work/pair-S3b/fresh" --fresh
```

The short controls already measured on this PC are in `work/archive-cold`, `work/archive-controls` and `work/archive-playable`. Their decoded cut checks are in `work/optical-analysis`. Host replays, scale traces and model checks are in `work/host`, `work/scale` and `work/checks`. Compare the paired runs before launching the serial campaigns in sections 2.3–2.5 of the instruction.

## Independent host controls

The scale fixture starts at its own root and can generate its original host store adapter directly. Omit `--host` for this path. A full fixed-checkpoint replay with `host.py` still takes the Q2 witness from the Stage 3 measurements. The lease, fence, publication and scale checks below exercise the recovered overlays.

```powershell
$stage3 = 'experiments/terrain-dvd/stage3'
$cxx = Join-Path $env:TYRAX_MSYS2_ROOT 'ucrt64/bin/g++.exe'
$index = (Resolve-Path '../inputs/recovered/recovery/R16/QINDEX.BIN').Path
foreach ($variant in 'S2b','S3b') {
    $overlay = "$work/overlay-$variant"
    $scale = "$work/scale/$variant"
    py -3.14 -B "$stage3/host.py" --overlay $overlay --index $index --witness "$inputs/stage3/stability/Q2/witness.json" --cxx $cxx --out "$work/host/$variant"
    if ($LASTEXITCODE) { throw "Q2 witness replay failed for $variant" }
    py -3.14 -B "$stage3/scale.py" --overlay $overlay --cxx $cxx --out $scale
    if ($LASTEXITCODE) { throw "Scale build failed for $variant" }
    py -3.14 -B "$stage3/check_more.py" --host "$scale/host" --overlay $overlay --index $index --cxx $cxx --scale $scale --out "$work/checks/$variant"
    if ($LASTEXITCODE) { throw "Lease or corner check failed for $variant" }
}
```
