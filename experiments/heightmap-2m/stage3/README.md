# H2 Stage 3

[Qualification and known limits](REPORT.md) · [Tables](TABLES.md) · [Motion samples](results/motion.png) · [Manifest](results/manifest.json)

The selected build on codex/h2-stage3 combines two packet and bounds construction changes with VU0 row blending and full-strip packing. It passed the ON campaign in PCSX2. Mean work was 2.578 ms, P99 5.014 ms and peak 7.563 ms with no scored updates over 10 ms. The maximum charged footprint was 4,293,266 B. Existing source-depth and skyline discrepancies remain.

[Draft backup PR 7](https://github.com/PmNz8/tyraX/pull/7) is frozen at 9589c38d45f99c633933e830b774d9a554da4180. See the [recovery manifest](../stage2/recovery/manifest.json) and [clean source check](../stage2/RESUME.md). Stage 3 runs on a separate branch. The parent results and Stage 2 recovery disks are read-only inputs.

## Control and decision rule before candidate screens

Three independent boots per short route on the original Compact ELF, 448 square, software GS and the archived 16 / 384 / 320 profile. Maximum ranges were 0.00019 ms for mean work, 0.00254 for median, 0.00141 for P95, 0.00756 for P99, 0.00074 for the maximum and 0.00872 at the stationary reveal. Comparing the short cut with the same prefix of the longer original circuit also changed the first publication by 0.039 ms. Camera and per-update work counts matched the archived controls exactly.

Treat changes within 0.001 ms mean, 0.01 ms for percentiles and 0.05 ms for isolated peaks as noise. For full routes flag any worsening beyond those bands and inspect nearby frames, repeatability, distributions and workload before accepting. A meaningful win must recur in full work or expensive events. Reject a material trade against another scenario. Never permit a scored update over 10 ms or a terrain envelope above 105% of the matched route. Keep the 0.1 mm depth, 1 mm edge and two-pixel boundary criteria and raw differences. Motion, RGB, culling, full-grid error and recovery are separate gates.

Run compact.py with an external work directory prepared per the recovery instructions. This extracts the original ELF without relinking. The probe uses the pinned Stage 7 instrumented path, separate from the light boots. All new data stays under the external work directory until explicitly copied.

## Qualification lock

All four individual screens improved the intended work or event. The combined variant uses the pinned Stage 7 R1 box construction and aligned packet copy, fixed VU0 parent row loads and the gather specialized for complete 9 by 9 patches. Partial strips retain the indexed kernel. The compact settings, full morphing, cache lifetimes and draw policy stay unchanged. Short flight / turn / pivot mean work was 3.182 / 2.125 / 1.169 ms. The stationary reversal fell to 5.515 ms. All seven original RGB captures and 63 corresponding surface observations matched. Freeze ELF f9ccd8150aac3deb42be894e9b94a969644aac19f4100e9af33bdd097e4db906 before the full series. Resume with py -3.14 -B qualify.py $work main controls after building the diagnostic variants. Additional active-object and reveal observers are diagnostic only.

## Verify and play

Start in experiments/heightmap-2m/stage3. Keep the parent and stage2 directories alongside this one. The verifier uses standard Python with assertions enabled. Use a configured PCSX2 and a local BIOS. Set TYRAX_PCSX2 to the executable path.

~~~powershell
$out = "$env:USERPROFILE\H2-stage3-release"
py -3.14 -B verify_release.py $out
& $env:TYRAX_PCSX2 -fastboot -- "$out\H2-stage3.iso"
~~~

The two sticks control flight and view. Sprint raises speed from 20 to 40 m/s. Free flight uses the same ELF and H2.CFG as T1-1. Omitting STAGE2.CFG disables scripted cameras and capture buffers. The verifier checks the image against its layout, the selected ELF and height file in both images, all 75 receipts, available raw transfers and matched route configurations. The automated boot checked readiness and progress. Controller acceptance and console testing remain open.

## Contents and provenance

- [game.zip](results/game.zip) stores all 81 generated game files and 12 runtime files under stage3/box_copy_blend_pack. Its build directory includes the two applied renderer sources, linked libtyra.a, stripped H2.elf, build and static manifests. The qualification image is under runs/s3-box_copy_blend_pack/T1-1. The [playable ISO](results/H2-stage3.iso.gz) is compressed separately.
- [measurements.zip](results/measurements.zip) contains the profile, each case configuration, ISO layout, guest receipt, raw payload where applicable, the host collision result and generated variants. Play and the bad-input case use mailbox samples. Receipts omit host commands and PINE read logs. No BIOS is included.
- [visuals.zip](results/visuals.zip) contains per-case comparisons, GS captures and panels. The last two columns on each panel show reconstructed depths of the full 2 m grid and submitted terrain. [visual.json](results/visual.json) summarizes the observations. [primary.json](results/primary.json) includes boot headers, raw peak counters, matched memory, events and timing distributions. [diagnostics.json](results/diagnostics.json) covers the screens, exclusive renderer timers, M0, observer overhead and extra routes.
- [Backup inventory](../stage2/recovery/manifest.json) identifies the original project, source and engine revisions, compiler, Stage 4 inputs, map and Stage 2 campaigns. [Recovery](../stage2/RESUME.md) includes the clean build check. The Stage 7 fixture is pinned at 11db1fc65fd18f7ae529dd27fbc3a1230e95a95a. Its complete experiments tree supplies the earlier analysis dependencies, including the regular terrain headers. Keep the original layout.

## Offline reduction

Use Python 3.14 with NumPy and Pillow. Use a fresh external directory. The pinned checkout can be obtained from the separate Stage 7 branch as below. Skip the clone and checkout if a prepared work directory already has that exact q revision. The offline reduction does not need an emulator or the EE SDK.

~~~powershell
$work = 'D:\replay\h2-stage3'
git clone --filter=blob:none --single-branch --no-checkout -b codex/quadtree-stage7-renderer-delivery https://github.com/PmNz8/tyraX.git "$work/q"
git -C "$work/q" config core.autocrlf false
git -C "$work/q" sparse-checkout set experiments
git -C "$work/q" checkout --detach 11db1fc65fd18f7ae529dd27fbc3a1230e95a95a
py -3.14 -B ../stage2/recovery/verify_backup.py "$work/stage3/control"
py -3.14 -B -m zipfile -e results/game.zip $work
py -3.14 -B -m zipfile -e results/measurements.zip $work
py -3.14 -B -m zipfile -e results/visuals.zip "$work/stage3/visual"
py -3.14 -B primary.py $work
py -3.14 -B observe.py $work
py -3.14 -B visibility.py $work --summary
Get-FileHash "$work/stage3/primary.json","$work/stage3/diagnostics.json","$work/stage3/visual/visual.json","$work/stage3/visual/motion.png"
~~~

Compare with [SHA256SUMS](results/SHA256SUMS). The summary command uses archived frame comparisons and the raw captures. Regenerating all reference depths requires the prepared kit and the host reference tools. Use the full visibility command below with a prepared directory. A missing unstripped ELF selects the archived static symbol listing.

## Fresh build and resume

Use the full Stage 3 repository checkout with vendor/tyra/engine present. A standalone experiment ZIP also supports verification and play. To rebuild from that ZIP, place its tree under experiments/heightmap-2m in the matching repository checkout. Configure the [Windows environment](../README.md#windows-reproduction) first, including MinGW, PS2DEV v2, the EE runtime, Zstandard DLL, PCSX2 2.8.2 and a private BIOS. Use a fresh absolute work path. Begin in experiments/heightmap-2m.

~~~powershell
$work = 'D:\bench\h2-stage3'
$env:PATH = "$env:TYRAX_EE_RUNTIME;$env:PS2DEV/ee/bin;$env:PATH"
py -3.14 -B prepare.py $work
py -3.14 -B stage2/recovery/fixture.py $work
Set-Location stage3
py -3.14 -B compact.py $work
py -3.14 -B experiment.py $work base-probe build pivot flight turn
$winner = 'box_copy_blend_pack'
foreach ($v in 'box','copy','blend','pack',$winner) {
    py -3.14 -B experiment.py $work $v build screen
}
py -3.14 -B observe.py $work --short
py -3.14 -B experiment.py $work $winner central legacy
py -3.14 -B visibility.py $work central legacy
foreach ($v in 'base-live','base-reveal',"$winner-probe","$winner-film","$winner-fast","$winner-object","$winner-live","$winner-reveal") {
    py -3.14 -B experiment.py $work $v build
}
py -3.14 -B qualify.py $work main controls
Push-Location ..
& $env:CXX -std=c++17 -O2 -static "-I$work/stage3/$winner/game/inc" grid.cpp -o "$work/stage3/collision.exe"
& "$work/stage3/collision.exe" | Tee-Object -FilePath "$work/stage3/collision.txt"
Pop-Location
py -3.14 -B primary.py $work
py -3.14 -B observe.py $work
py -3.14 -B visibility.py $work
py -3.14 -B bundle.py $work "$work/stage3/export/results"
py -3.14 -B verify_release.py "$work/stage3/check" "$work/stage3/export/results"
~~~

The original run built the light winner once. A changed absolute source path can change the linked ELF. In that case compare compiled source hashes and preserve the new identity. For a minimal build after fixture preparation use the single command `py -3.14 -B experiment.py $work box_copy_blend_pack build play`. The output is under runs/s3-box_copy_blend_pack/play.

Resume with `py -3.14 -B qualify.py $work main controls` or select only main or controls. The runner reuses matching completed receipts. Start a new work directory when changing an executable, profile or case definition. The 12 primary starts and five matched empty controls use the light winner. Films, pressure, synchronized traces and additional object variants are separate. A partial image rerun accepts names such as `py -3.14 -B visibility.py $work pivot release-pivot`. Follow with --summary once all cases exist.

The bundle command expects the whole live work directory and a fresh external destination. It writes the tables next to the new results directory. It never writes to the archived Compact tree. For a new campaign keep its own manifest, source revision and hashes. The delivered run is complete. Further hardware or long-term tests should use a separate results directory.
