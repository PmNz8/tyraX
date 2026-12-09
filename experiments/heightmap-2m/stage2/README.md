# H2 Stage 2

The [frozen backup and clean rebuild check](RESUME.md) include all generated game files and both original disc configurations.

[Decision and limitations](REPORT.md) | [Tables by route, boot and camera](TABLES.md) | [Motion samples](results/motion.png) | [Builds and transfers](results/manifest.json)

## Run the selected build

From this directory use plain 64-bit Python 3.14 to verify the parent map, scripts, checksums, raw transfers, ISO layout and embedded ELF, then restore free flight. Keep assertions enabled. Launch with a configured PCSX2 and your own BIOS.

~~~powershell
py -3.14 -B verify.py "$env:USERPROFILE\H2-release"
& $env:TYRAX_PCSX2 -fastboot -- "$env:USERPROFILE\H2-release\H2-compact.iso"
~~~

The sticks control flight and view. Sprint selects 40 instead of 20 m/s. The ISO contains the qualification ELF with the same H2.CFG and no STAGE2.CFG. This selects manual flight without allocating the benchmark series, trace or film. The play boot checked progress and the ready flag in PCSX2. Manual gamepad acceptance and console performance remain open.

## Frozen inputs

The frozen parent experiment at 5a818eec56af67e65af649f9c22726ef43a2eb1c is the control. Its source hashes, standalone FP32 map, 51 receipts and ISO were checked before the first change. The named transport ZIP (expected SHA-256 5eadd817365706fefc378620978f3438ab0a79e62970693ecb0ff9053d6f4651) was unavailable. Container identity remains unverified. The archived and current flight and turn images are byte-identical by ISO hash, with identical cameras and triangle counts. The current turn peak was 11.334 ms against 11.364 ms. The current flight matched the archived work distribution. Keep the 12 archived boots as control.

## Criteria fixed before screening

Use the parent projection, rasterizer, sky rule and two-pixel erosion on both sides of a silhouette. Report raw disagreement, interior disagreement, P95/P99/max depth error and worst pixel coordinates. Compare near [0,32), middle [32,96), far [96,infinity) in horizontal metres. Report the full map and seven historical references separately. Use 0.0001 m as the numerical depth tolerance on shared pixels for direct regression checks and 0.001 m at shared mesh edges. Count larger changes and investigate any differences in plan, motion, GS output or time to detail. A coarse fallback must never earn an optimization credit. Select once on the flight and turn prefixes with unchanged 16 quarter steps, 384 slots, 320 banks, 177000 native ticks, full morphing and no distance cut. Use full primary routes only for the chosen build.

- Grid replaces ordered edges and corner searches with local queries in an exact 64 by 64 leaf map. Risk comes from partial quadrants and diagonal contacts. Check equality against the original selector and account for working storage.
- Resident admission can avoid the second tree traversal, readiness hashes and priority queue when all groups fit. Fall back to the original priority policy if the complete cut might exceed budget. Test equality near thresholds, under pressure and outside the measured trajectories.
- Further specialization is worthwhile only if it improves the whole moving frame. No scheduling work may enter the pacing wait.

## Qualification lock

The compact overlay at the frozen 16-step settings won both screens with matching camera, per-LOD geometry, preparation, blend and pack counts. Its short flight and turn maxima were 7.881 and 7.217 ms. Rebuild P99 was 0.766 and 0.910 ms. The EE executable selected before full testing has SHA-256 ebf8ba8e6577d47dc5ad376765b98fc795e14e38cac49895a3963ba0f90fd45d. check.cpp compared 6000 deterministic selections and 1479 further trims against the frozen selector, plus 5461 aggregate bounds.

## Reproduce or resume

For a rebuild use the experiment branch with vendor/tyra/engine present. A standalone experiment ZIP also works for verification and play. For a build from that ZIP, place its contents in experiments/heightmap-2m under a checkout of the frozen parent. Use the [parent Windows environment](../README.md#windows-reproduction) including an absolute external $work path, EE runtime, MinGW, software GS and local BIOS. The pinned Stage 7 fixture supplies immutable scene inputs and the reference tools. Prepare the fixture once, then reuse it. Begin in experiments/heightmap-2m.

~~~powershell
$env:PATH="$env:TYRAX_EE_RUNTIME;$env:PS2DEV/ee/bin;$env:PATH"
py -3.14 -B smoke.py "$work/stage2/checkpoint"
py -3.14 -B prepare.py $work
py -3.14 -B stage2/recovery/fixture.py $work
py -3.14 -B build.py $work
py -3.14 -B run.py $work --label verify2 flight turn
Set-Location stage2
foreach ($v in 'grid','resident','direct','compact') {
    py -3.14 -B lab.py $work $v build screen
}
& $env:CXX -std=c++20 -O2 -static "-I$work/stage2/compact/runtime" check.cpp -o "$work/stage2/check.exe"
& "$work/stage2/check.exe" | Tee-Object "$work/stage2/check.txt"
Push-Location ..
& $env:CXX -std=c++17 -O2 -static "-I$work/stage2/compact/game/inc" grid.cpp -o "$work/stage2/check-collision.exe"
& "$work/stage2/check-collision.exe" | Tee-Object "$work/stage2/gridtest.txt"
Pop-Location
py -3.14 -B lab.py $work compact all
foreach ($v in 'base-film','compact-film','compact-object','base-fast','compact-fast') {
    py -3.14 -B lab.py $work $v build
}
py -3.14 -B lab.py $work controls
py -3.14 -B measure.py $work
py -3.14 -B visual.py $work
py -3.14 -B pictures.py $work
py -3.14 -B evidence.py $work
py -3.14 -B verify.py "$work/release"
~~~

Resume the main series with `py -3.14 -B lab.py $work compact all` or the extra controls with `py -3.14 -B lab.py $work controls`. Completed cases are checked and reused. For a single case use e.g. `py -3.14 -B lab.py $work compact T340-1`. Change the external directory if inputs or executable change. Recover a subset of pictures with `py -3.14 -B visual.py $work T2-1 T340-1`. Publishing with evidence.py replaces the local Stage 2 results and TABLES.md. It requires the complete live work directory.

The [archive](results/measurements.zip) contains the compact runtime under stage2/compact/runtime, build receipts, static symbols, host checks, profile, guest transfers, per-case settings, disc layouts and receipts. See stage2/visual for per-frame metrics, RGB and side-by-side panels. Timings use [the guest counter map](../runtime/guest.hpp). The Stage 1 archive supplies frozen H2 controls. For an offline reduction extract the Stage 2 archive into an external work directory with the pinned q checkout. Run measure.py there using its absolute work argument from this directory. The supplied static.json replaces the local symbol scan when the unstripped ELF is absent. Recomputing visual.py also requires the prepared scene and native reference helpers. No BIOS or local emulator directory is distributed.
