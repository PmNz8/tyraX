# H2 Stage 4 | Renderer decision

**Use links_bounds with geomorphing enabled.** Mean work fell 4.26% and P99 fell 4.93% in PCSX2. All 64,488 scored updates stayed below 10 ms. The same source-grid limitations remain. See the [decision and tradeoffs](REPORT.md), [tables](TABLES.md), [verification and play](#verify-and-play) and [large-map handoff](NEXT_LARGE_MAPS.md).

The control is [the complete Stage 3 delivery](https://github.com/PmNz8/tyraX/commit/5607b6f5449634fc205ac3bb7bff429a6a56a2f8) on codex/h2-stage3. The remote head, pinned fixture and PR 7 backup branch were confirmed before work. The transport SHA-256 is 7de41d399cbd2812a4f294fcb9660f5a76f11e162ff8e45e9f7d96cca56d8062. The [game](../stage3/results/game.zip) and [input manifest](../stage3/results/manifest.json) are unchanged.

## Before candidate tests

Three current starts each of flight, turn and pivot used the recovered box_copy_blend_pack ELF f9ccd8150aac3deb42be894e9b94a969644aac19f4100e9af33bdd097e4db906. ISO hashes, normalized PCSX2 profile, camera samples and tracked work matched the archived cuts. The largest spans including the archived measurement were 0.000273 ms mean, 0.000082 median, 0.003010 P95, 0.001357 P99, 0.007125 maximum. At the stationary reveal all four samples gave 5.514547 ms.

Keep Stage 3 bands of 0.001 ms for means, 0.01 for percentiles and 0.05 for isolated observations. Review regressions against adjacent windows and repeated events. Require a reproducible work benefit with morph ON and no material regression, comparable output, matched RAM within 105% locally and globally, and no scored work above 10 ms. Use the existing raw RGB and surface tests and unchanged tolerances. Separate implementation counts from coverage, LOD output, publication timing and visual comparisons.

Test the cost of rebuilding pointer commands when only contents change, constructing temporary boxes on updates and retaining more complete packet bodies across returns. Evaluate each in isolation before combination. Only a promising locked candidate gets the full campaign. The final choice must justify its complexity.

Use a prepared external work directory per [Stage 3](../stage3/README.md#fresh-build-and-resume). From here run `py -3.14 -B s4lab.py $work controls`. A separate stage4 tree and runs/s4-* keep previous results intact. PR 7 remains frozen.

## Gate A freeze

Only `links_bounds` advances, with the original 250 update lifetime and Stage 3 game settings unchanged. The light ELF is `da96c281026f549c94bafd49c1fae7626cf50b8b3ce91e3e5de126d79ddbe9f4`. Two independent trials averaged 3.70511 and 3.70510 ms moving versus 3.93345, and 4.46001 and 4.45888 ms in the difficult turn versus 4.68264. Charged short RAM matched the control. Seven RGB views, 63 surfaces and the separate command and bounds checks passed.

Reject extended retention even when conditioned on strip activity. Relative to the selected pair, its extra saving averaged 0.000225 ms in one exploratory lap. It used another 12,160 B of envelope and showed an isolated 0.388 ms loss against control on resuming motion. The pure pair keeps normal eviction. The long stationary reveal remains expensive. No retuning after this point.

Use `py -3.14 -B campaign.py $work build main controls` for the five additional diagnostic links, 12 light boots, five paired zeros, manual and bad-input smoke tests and selected diagnostics. The earlier probe link and light screen are reused. Only index zero of each boot is excluded. No emulator runs overlap.

## Verify and play

Start in **experiments/heightmap-2m/stage4**. Retain the parent and sibling directories. Use standard Python with assertions enabled, a configured emulator and your own BIOS. Set TYRAX_PCSX2 to the executable.

~~~powershell
$out = "$env:USERPROFILE\H2-stage4-release"
py -3.14 -B verify4.py $out
& $env:TYRAX_PCSX2 -fastboot -- "$out\H2-stage4.iso"
~~~

The two sticks control movement and look. Sprint increases speed from 20 to 40 m/s. Free flight uses the same ELF and H2.CFG as T1-1. Omitting STAGE2.CFG turns off the scripted route and measurement buffers. The verifier checks the two images sector by sector at the layout file offsets, the embedded project and input hashes, receipts, matched settings and qualification summaries. Boot and progress were checked automatically. Controller feel and console play remain unverified.

## Evidence

- [game.zip](results/game.zip) has the 81 generated game files and 12 runtime files under stage4/links_bounds, both applied renderer sources, the linked libtyra.a, ELF, build metadata, static symbols and T1-1 ISO. [Manual image](results/H2-stage4.iso.gz) uses the same map and assets.
- [measurements.zip](results/measurements.zip) holds case settings, disc layouts, normalized emulator profile, guest receipts and all raw binary transfers. Play and the bad-input case use mailbox samples. Host commands and PINE read logs are omitted. Each experimental link has a build receipt and changed generated files relative to the selected game. Short light variants include load sizes and static lists for offline accounting. The ref runs use the [unchanged Stage 3 game](../stage3/results/game.zip).
- [Manifest](results/manifest.json) pins inputs, prior evidence, source overlays and binary identities. [Gate A](results/screen.json) and [repeat and shadow checks](results/confirmation.json) precede the [main series](results/primary.json). [Diagnostics](results/diagnostics.json) separates probes, traces, pressure, M0 and the held-out route. [Visual matches](results/visual.json) connect the new records and GS pixels to the [per-frame source comparisons](../stage3/results/visuals.zip). The original panels include both reconstructed depth images.
- [Recovery](../stage2/RESUME.md) identifies the scene, player, generator, engine and tested clean build path. Keep the pinned fixture and original directory layout. The selected overlay only replaces two generated engine units. No shared engine install has to be patched.

## Offline reduction

Use Python 3.14 with NumPy and Pillow. Use the versions recorded in the manifest for byte comparison. A new external folder with the pinned analysis tree suffices. Skip the Git commands if that exact tree is already present.

~~~powershell
$work = 'D:\replay\h2-stage4'
git clone --filter=blob:none --single-branch --no-checkout -b codex/quadtree-stage7-renderer-delivery https://github.com/PmNz8/tyraX.git "$work/q"
git -C "$work/q" config core.autocrlf false
git -C "$work/q" sparse-checkout set experiments
git -C "$work/q" checkout --detach 11db1fc65fd18f7ae529dd27fbc3a1230e95a95a
py -3.14 -B replay4.py $work
~~~

Replay restores both arms, recomputes the tables, primary series, controls and diagnostic summaries, compares surfaces and raw GS readbacks and checks the regenerated panel. Exact camera and surface matches allow reuse of the archived full-grid reference. A changed input stops that comparison and needs fresh rasterization with the [Stage 3 tools](../stage3/README.md#offline-reduction). No EE SDK or emulator is required for this replay.

## Fresh build and resume

Use the full repository on codex/h2-stage4 including vendor/tyra/engine. The standalone experiment ZIP also supports verification and offline analysis. Rebuilding requires the matching checkout with these files under experiments/heightmap-2m. Start there with the [Windows environment](../README.md#windows-reproduction) including MinGW, PS2DEV v2, the EE runtime, Zstandard DLL and PCSX2 2.8.2. Use a short absolute work path.

~~~powershell
$work = 'D:\bench\h2-stage4'
$env:PATH = "$env:TYRAX_EE_RUNTIME;$env:PS2DEV/ee/bin;$env:PATH"
py -3.14 -B prepare.py $work
py -3.14 -B stage2/recovery/fixture.py $work
Set-Location stage4
$winner = 'links_bounds'
~~~

To build only the manual game after preparation, run `py -3.14 -B s4lab.py $work links_bounds build play`. The output is under runs/s4-links_bounds/play. Use the archived image for the actual measured link. Absolute build paths can change the binary. Compare source hashes for fresh builds and record their own identities.

For a new reproduction of the experiments, use a freshly prepared work directory. The option list replays the historical exploration. The main campaign below applies only to the locked pair.

~~~powershell
py -3.14 -B s4lab.py $work controls
$variants = 'links','bounds','keep','dwell','idle',$winner,'links_bounds_idle'
py -3.14 -B trials.py $work @variants
foreach ($tag in 'ref1',$winner,'links_bounds_idle') {
    py -3.14 -B s4lab.py $work $tag lap zero-lap
}
py -3.14 -B screen.py $work @variants
py -3.14 -B s4lab.py $work "$winner-repeat" screen
py -3.14 -B s4lab.py $work "$winner-audit" build screen
py -3.14 -B s4lab.py $work "$winner-probe" build screen
py -3.14 -B diagnose.py $work $winner --gate
py -3.14 -B diagnose.py $work $winner --probe
py -3.14 -B campaign.py $work build main controls
Push-Location ..
& $env:CXX -std=c++17 -O2 -static "-I$work/stage4/$winner/game/inc" grid.cpp -o "$work/stage4/collision.exe"
& "$work/stage4/collision.exe" | Tee-Object -FilePath "$work/stage4/collision.txt"
Pop-Location
py -3.14 -B main_series.py $work $winner
py -3.14 -B diagnose.py $work $winner
py -3.14 -B views4.py $work $winner
py -3.14 -B tables4.py $work
~~~

Resume interrupted runs with `py -3.14 -B campaign.py $work main controls` once observer builds exist. Each case checks configuration and reuses a complete receipt. Rebuild only missing links with s4lab.py and the corresponding suffix from campaign.py. Keep experiments with different inputs, profiles or executables in separate directories. Do not mix extracted offline receipts into a live campaign.

The publisher is for the frozen link and a fresh **external** output directory. With the original live tree, use `py -3.14 -B publish4.py $work "$work/stage4/export/results"` and `py -3.14 -B verify4.py "$work/stage4/check" "$work/stage4/export/results"`. The publisher will reject an unrelated binary. Tables are written beside the exported results. No publishing or branch changes are needed for ordinary replay.
