# Reproduce the Stage 3 scheduler experiment

The playable disc, seven-camera evidence, per-frame clocks and bounded host tests are included. Rebuilding the experiments also requires the frozen Stage 1 and Stage 2 kits and the configured native toolchain. The source branch adds only experimental terrain code, analysis and documentation.

## Check the archive and reconstruct the branch

Use Python 3.11 or later. The standalone verifier needs the standard library. The studies also use NumPy and Pillow. Open PowerShell in the configured TyraX checkout. Set $repo to that checkout, $paper to this extracted archive, $stage1 and $stage2 to the earlier expanded kits, $work to a new scratch directory and $source to a fresh worktree path. Examples use python for the configured interpreter.

| Protected archive | SHA-256 |
|---|---|
| build-terrain-quadtree-dvd.zip, full Stage 1 | f289800dad9519de25fcfb230c6ade54040e4729cd07c36cba6d2abbf3afac2a |
| TyraX-quadtree-DVD-etap2.zip | 2163b6947817b75da5ec98bb7810162c5f1f717efdeed3daa831cd6cb73e886a |

Stage 1 includes the reference scene, grid, native A, cameras, buildkit and depth helpers. The Stage 2 bundle needs base 9f7143ffd26cc793e8d73ce6ef3caf21351dfef5. Its nineteen commit trees and individual patches were checked before the study. Every Stage 3 commit was also replayed into an independent temporary Git index before sealing this archive. The full Stage 1 archive and both Stage 2 game binaries were checked as well. Controls and toolchain hashes are in the input inventory. [Input hashes](controls/inputs.json) · [Stage 3 commits](patches/commits.json)

~~~powershell
python -B "$paper/verify_stage3.py" "$repo/TyraX-quadtree-DVD-etap3.zip"
git -C $repo bundle verify "$stage2/patches/stage2.bundle"
git -C $repo fetch "$stage2/patches/stage2.bundle" refs/heads/codex/quadtree-dvd-stage2
git -C $repo bundle verify "$paper/patches/stage3.bundle"
git -C $repo fetch "$paper/patches/stage3.bundle" refs/heads/codex/quadtree-dvd-stage3-scheduler
$head3 = (Get-Content -Raw "$paper/patches/commits.json" | ConvertFrom-Json).head
git -C $repo worktree add --detach $source $head3
$base = Join-Path $source 'experiments/terrain-dvd'
$tool = Join-Path $base 'stage3'
$pack = Join-Path $work 'R16'
$grid = Join-Path $stage1 'reference_native/reference/scene/terrain-main.heights'
$lib = Join-Path $stage2 'quiet/library/libtyra.a'
$cxx = Join-Path $repo '.tyrax-tools/msys64/ucrt64/bin/g++.exe'
python -B "$base/regular/pack_regular.py" $grid $pack --n 16
python -B "$base/regular/validate.py" $pack $grid
~~~

The R16 index is 109,232 bytes and its SHA-256 is 229cb861d99abb27f596f03f4ec2db01a4fa421c26f43c4ead58396ad957cbd4. The geometry is 1,595,392 bytes and its SHA-256 is 78d81c8ed7d896835b63ea0234d6ac5f5c8c122a3bda4679d5e3e955eb076228. Both files are also on the supplied ordinary ISO. Its sector offsets, exact lengths and hashes are in game/layout.json. The quiet library hashes to 174ad1161ec8916a67acb0c53cf701702682f55198fb6e84f1268cc6fc7a78d3.

## Restore an exact build or run the supplied measurement fixtures

The file index includes the .inc implementation, pattern tables and configuration scripts. Each distinct file is stored once. The restore tool checks each filename and SHA-256. The actual quiet and sparse build manifests additionally pin the compiler, linked library, base project, rebuilt object list, ELF and full-symbol hash. S1c, S2b and S3b are the final versions of S1, S2 and S3. Other names identify intermediate pilots. The sparse observers have their fully composed overlays under ram-S2b and ram-S3b. The packaged thin symbols preserve the verified mailbox addresses. Rebuilding from the source generates full symbols for static memory accounting.

~~~powershell
foreach ($variant in 'S1c','S2b','S3b') {
    python -B "$paper/restore_overlay.py" $variant "$work/overlay-$variant" --root $paper
}
python -B "$base/quiet/build_fixture.py" --kit $stage1 --repo $repo --library $lib --project s2 --src "$work/overlay-S3b" --out "$work/build-S3b"
New-Item -ItemType Directory -Force "$work/fixtures" | Out-Null
tar -xf "$paper/builds/diagnostic-builds.tar.xz" -C "$work/fixtures"
$elf = "$work/fixtures/S3b/t2m.elf"
python -B "$base/stage2study/run_cases.py" --stage1 $stage1 --repo $repo --pack $pack --elf $elf --out "$work/runs/S3b" --plan "$paper/plans/pilot.json" --strip 1
python -B "$tool/replay_stage3.py" --stage1 $stage1 --repo $repo --pack $pack --elf $elf --out "$work/cold/S3b" --full
python -B "$tool/extra_cases.py" --stage1 $stage1 --repo $repo --pack $pack --elf $elf --out "$work/extra/S3b"
python -B "$tool/game.py" --stage1 $stage1 --repo $repo --library $lib --pack $pack --overlay "$work/overlay-S3b" --out "$work/game/S3b"
~~~

The frozen Q2 measurement is stage2/runtime/measurement.elf. The additional ready-EE pairs for Q2 and S1c use ready_control.py on the frozen overlay, the quiet s2 builder, and extra_cases.py --ready-only. The sole runtime difference in those observation builds is the explicit boot sidecar. Both cold and ready arms in each pair use the same ELF. The Stage 2 reproduction guide restores its adjacent PINE symbols. The trace ELF adds a bounded observation and the extended hold. plans/q2.json and plans/witness.json select the original and extended controls. The 2040-frame sidecar alone extends the hold from f1320 through f1919 and flies on for 120 frames. Each timed case boots a separate disc from the beginning. Keep primary timing serial and do additional observation separately. The run receipts include PCSX2, all relevant sidecars and actual disc and ELF hashes. The ordinary game uses a serial-named boot entry to permit the emulator IOP inventory after normal pad input.

## Fixed checkpoint, coverage and large-world fixture

~~~powershell
python -B "$tool/host.py" --overlay "$work/overlay-S2b" --index "$pack/QINDEX.BIN" --witness "$paper/stability/Q2/witness.json" --out "$work/host/S2b" --cxx $cxx
python -B "$tool/scale.py" --overlay "$work/overlay-S2b" --host "$work/host/S2b" --cxx $cxx --out "$work/scale/S2"
python -B "$tool/check_more.py" --host "$work/host/S2b" --overlay "$work/overlay-S2b" --index "$pack/QINDEX.BIN" --cxx $cxx --out "$work/tests" --scale "$work/scale/S2"
~~~

Repeat host.py and scale.py with S3b for the 96-slot control. The metadata provider, sparse layout and test-only availability model are in the versioned source. The virtual eight-level catalogue uses 32-bit IDs. The independent verification grid exists only on the host. A cut file gives node, edge mask, tile X/Z, tile width in 32 m cells, eye-to-AABB distance in metres and projected error in pixels. The twelve configurations per variant cover both radii, both altitudes and the immediate/six-frame availability cases. The CSVs include work and lookup counters for every frame.

## Clocks, quality and service deadlines

The 294,912 COP0 ticks/ms conversion matches the previous experiment. The primary tables preserve f0, final drain, full loop, inter-frame period, nested stages and every post-start overrun. Paced work subtracts only the instrumented present stall. Both the unmodified raw CSV and a list of every consecutive overrun range are archived.

~~~powershell
python -B "$tool/measure.py" clock "$work/cold/S3b/legacy-1" "$work/legacy-clock.json"
python -B "$tool/decode.py" "$work/runs/S3b/stop-resume" "$work/check/S3b" "$pack/QINDEX.BIN"
python -B "$tool/measure.py" diagnostic "$work/runs/S3b/stop-resume" "$work/reason/S3b"
foreach ($speed in 20,40) {
    python -B "$tool/deadlines3.py" "$work/runs/S3b/rich-pace$speed" "$paper/deadlines/targets-$speed.csv.gz" "$work/deadlines/S3b/$speed"
}
~~~

To regenerate the targets, use Stage 2 stage2study/pace_targets.py with the strip representation and the same original paced route. The ideal logger and the independent budgeted target coexist. episodes.csv.gz counts spatially persistent requests before admission, retries, deadlines, exits and censored tails. Source read and group timestamps are in the rich pilot derived directory. PNG panel order is native A, guest reconstruction, coverage disagreement, then absolute camera-depth difference. Pink marks native-only ground and amber marks candidate-only ground. The final grayscale panel uses 100 levels per metre and saturates at 2.55 m. Distance bands follow the original analytical reference. Both arms include the depth-writing sky.

For optical proof use the original Stage 1 camera/raster implementation. Set $helpers to a writable directory. Run offline/scripts/build_helpers.py with "$stage1/reference_native/repro/camera", $helpers and --compiler $cxx. Extract the 513² little-endian FP32 embedded A values at byte offset 3472824 of "$stage1/reference_native/game/measured/t2m.elf" as "$helpers/embedded-A.f32". Check them against the Stage 1 offline/receipts/embedded-A-grid.json. Run regular/guest_depth.py with $stage1, $helpers, that FP32 file, $pack, the rich legacy or central guest directory, its quality output, --route 1 or 0, and --representation strip. Then run stage3/quality.py with --kit, --helpers, --pack, --depth and --out. Each original camera is compared at its historical frame. regular/guest_pop.py accepts $stage1, $helpers, $pack, the rich legacy guest directory, output and --route 1. The isolated GS fixture is produced by stage2study/film.py prepare, the quiet builder and plans/film3.json. stage3/optical3.py film decodes the captured RGB and reconstructs the sky-tested coverage from its own masks. Run stage3/film_depth.py with --work, --stage1, --pack and --helpers to run the same seven native-relative depth comparisons on the actual GS capture draw sets.

## Six-cycle RAM

~~~powershell
python -B "$tool/ram3.py" --overlay "$work/overlay-S3b" --out "$work/ram-kit" --variant S3b
$ramtools = "$work/ram-kit/stage2ram"
python -B "$ramtools/build_cache.py" --kit $stage1 --repo $repo --library $lib --src "$work/ram-kit/S3b" --out "$work/build-ram-S3b"
python -B "$ramtools/run.py" --kit $stage1 --repo $repo --pack $pack --elf "$work/build-ram-S3b/bin/t2m.elf" --out "$work/ram/S3b/runs" --cache "$repo/build-terrain-2m/emulator" --plan "$paper/plans/ram.json"
python -B "$ramtools/ledger.py" --runs "$work/ram/S3b/runs" --elf "$work/build-ram-S3b/bin/t2m.elf.sym" --out "$work/ram/S3b/ledger" --slots 96
python -B "$tool/ram_report.py" "$work/ram/S3b/runs" "$work/ram/S3b/ledger" "$work/build-ram-S3b/bin/t2m.elf.sym"
~~~

Run the same sequence with S2b and --slots 64. The long flag in QTEST.CFG selects 29,460 frames including the six cycles and 600-frame hold. Each pair uses a single observer ELF. set profile 9 for its matching zero-terrain arm, as in the supplied plan. plans/fixed3.json selects the dedicated cold/warm identical-geometry cache control. The ELF symbol table, matched heap snapshots, allocation high waters and disjoint ledgers are separate from the primary clocks. The IOP inventory contains module sections after ordinary flight. Firmware, machine save states and the installed SDK remain external.
