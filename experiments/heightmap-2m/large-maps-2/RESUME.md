# H2 host geometry study

The [Stage 1 draft PR 9](https://github.com/PmNz8/tyraX/pull/9) points to [207bdeb68d378b1d77a05dff8a10d8646f3a7eef](https://github.com/PmNz8/tyraX/tree/207bdeb68d378b1d77a05dff8a10d8646f3a7eef/experiments/heightmap-2m/large-maps-1) against codex/h2-stage4. On 2026-12-09 the clean local tree, delivered PACKAGE.json and remote head matched. The PR is open and draft with auto-merge disabled. Preserve [PR 7](https://github.com/PmNz8/tyraX/pull/7) and [PR 8](https://github.com/PmNz8/tyraX/pull/8). All new work lives on codex/h2-large-maps-geometry alongside the immutable Stage 1 directory.

Use the [original manifest](../large-maps-1/data/master.json) and [owner-accessible draft release](https://github.com/PmNz8/tyraX/releases/tag/untagged-0b3eec90c123d42a8773), tag h2-large-maps-master-1, asset H2-32768.f32, 1,073,872,900 bytes, SHA-256 f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30. The same file is in gen inside the Stage 1 ZIP. The [encoding ledger](../large-maps-1/data/pages.json) identifies the external base and page files. All four digests and both page directories matched before development. No regeneration of terrain.

Replayed the guarded 64-cell disc cases turn/view at 7,168 and jitter/axis at 20,480. All 782 updates matched the archived non-timing counters, settings, memory, final media state, errors and all 80 sampled views. Ratios were 0.34003536132015594 and 0.7836418056319101. See the [experiment protocol](README.md).

## Precision checkpoint

The exploratory code at 28496b0e produced a 0.00010681 m intermediate height disagreement against independent binary64 arithmetic with FP32 storage. The [pilot logs](results/pilot) keep those runs, including earlier screen and focus batches. The final [logs](results/raw) use double barycentrics and residual arithmetic, FP32 inputs, display grids, bounds and records. All 203 remeasured policies preserved their sampled credit totals and the +30 pass/fail vector. The [parity run](results/parity.json.gz) matched both 192-unit policies on 52 cases and 52,844 updates. [Direct geometric checks](results/proof.json.gz) and [144 × 144 sequences](results/detail.json.gz) are separate.

## Delivery and omitted files

Start with [the decision](RAPORT_PL.md) and [technical index](README.md). The ZIP places this directory alongside its read-only Stage 1 dependencies. PACKAGE.json at the root identifies the exact delivery commit and the digest of [MANIFEST.json](MANIFEST.json). That manifest covers each supplied file, the four omitted assets, their byte counts and SHA-256 values, plus versions. The ZIP intentionally excludes previous raw campaigns and ISO images, the master, both page images, their base, local installations, executables and compiler outputs. The two small original H2 inputs are included for the inherited observer. Follow the [frozen tree](https://github.com/PmNz8/tyraX/tree/207bdeb68d378b1d77a05dff8a10d8646f3a7eef/experiments/heightmap-2m/large-maps-1) for the complete earlier reports and their auxiliary links. Do not mix versions of page layouts or cameras.

Run from large-maps-2 with assertions enabled. The native source uses C++17. Reproduction here used Windows 10 x64, an Intel Core i5-11400T, CPython 3.14.4, NumPy 2.5.5, Pillow 12.3.0, psutil 7.2.2 and MinGW GCC 16.2.0. Use a short external path. No TyraX toolchain or emulator is required. The receipt check uses only the Python standard library.

~~~powershell
$work = 'F:\CD\PS2_ALT\H2-PC-replay'
$native = "$work\native"
$logs = "$work\results"
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = "$work\py"
py -3.14 -B handoff.py verify
py -3.14 -m pip install --target "$work\py" numpy==2.5.5 Pillow==12.3.0 psutil==7.2.2
# Optional reduction from supplied raw logs, without the master.
# These commands replace derived tables and charts in the specified results directory.
py -3.14 -B tables.py results
py -3.14 -B diagnostics.py results
py -3.14 -B plots.py results
~~~

## Obtain the external data

Copy the existing Stage 1 gen/H2-32768.f32 and, if available, its pages.json, pages64.bin and base.f32 into the same relative paths under $work. The alternate [master asset](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757) requires repository access to draft releases. If the media image is absent, re-encode the supplied samples from large-maps-1 with the exact archived encoder. It also writes pages32.bin, unused by this stage. Use an empty media destination for this one-time step. Reserve 5 GB of free storage including the original master. The small directory pages.json can also be copied from ../large-maps-1/data/pages.json for existing binaries.

~~~powershell
if (!(Test-Path "$work\gen\H2-32768.f32")) {
    gh release download h2-large-maps-master-1 -R PmNz8/tyraX --pattern 'H2-32768.f32' -D "$work\gen"
}
if (!(Test-Path "$work\pages64.bin")) {
    Push-Location ../large-maps-1
    try { py -3.14 -B pages.py $work } finally { Pop-Location }
}
# Build only host code. Also runs the standalone smoke executable.
py -3.14 -B build.py $native
# Verify master, base, full page image, compact ranges and six supplied cases.
py -3.14 -B replay.py $work $native results
~~~

## Rebuild the campaign

The runner reuses matching existing logs, so set $logs to a fresh directory. It only resumes exact configurations. Use a new directory when changing algorithms. Short replays compare all deterministic fields, with host times and process high-water marks excluded. The pilot folder is historical evidence and does not participate in the final ranking. The dense and detail scripts use the same poses. The dense cache is an observer-only acceleration.

~~~powershell
py -3.14 -B run.py $work $native $logs diagnosis controls screen focus guard qualification trade descent collision track
py -3.14 -B parity.py $work $native $logs
py -3.14 -B proof.py $work $native $logs
py -3.14 -B dense.py $work $native $logs
py -3.14 -B grazing.py $work $native $logs
py -3.14 -B frames.py $work $native $logs
py -3.14 -B tables.py $logs
py -3.14 -B diagnostics.py $logs
py -3.14 -B plots.py $logs
~~~

To rebuild an archive from a checkout, run handoff.py manifest before committing the frozen source, documentation and results. Then run handoff.py pack with a fresh ZIP destination. The packer checks the base, tracked paths and digests, writes a sidecar, opens the ZIP again and verifies the members. No large input is read by the packer.

## Decision boundary

The completed run contains 298 configurations and 36 dense replays. Use the full 192-unit belt case as the next PC control. The motion-triggered collision request is an additional experiment. Do not report its gap counts as part of the unmodified qualification. Address pitch, safe admission, work peaks and guaranteed overflow handling before any port. No new ELF, ISO, renderer integration, emulator or hardware test belongs to this delivery.
