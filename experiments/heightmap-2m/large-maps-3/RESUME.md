# Reproduce the third PC study

The [geometry checkpoint](https://github.com/PmNz8/tyraX/pull/10) is an open draft at e2dd961edb8332f6ad96bccfe68a52e39727b347. Its delivered ZIP was 38,781,368 bytes and SHA-256 5b3005fd8345f1af28c8ac431df0453e6eaa95a1427a45daaa7b7c3f63b4b770. The package receipt, all 643 manifest entries and the remote base matched before work. The [new draft](https://github.com/PmNz8/tyraX/pull/11) is stacked on that branch. No merge or platform integration. The ZIP root PACKAGE.json identifies the exact delivery commit and the digest of [MANIFEST.json](MANIFEST.json). In a checkout, cd to experiments/heightmap-2m/large-maps-3. In the ZIP, extract into a short path and cd to large-maps-3. Older studies in the archive are a dependency subset. Linked historical reports may refer to other files in the [original repository](https://github.com/PmNz8/tyraX/tree/e2dd961edb8332f6ad96bccfe68a52e39727b347/experiments/heightmap-2m).

## Requirements

The original host uses Windows x64, CPython 3.14.4, MinGW g++ 16.2.0, NumPy 2.5.5, Pillow 12.3.0, psutil 7.2.2, FFmpeg and ffprobe 8.1.1 with libx264. The exact strings are in the manifest. Use an x64 C++17 compiler on PATH. The original executable lives at F:\CD\PS2_ALT\.tyrax-tools\mingw64\bin\g++.exe. Do not disable assertions, enable fast math, or use stale DLLs. All output DLLs and the observer-only atlas are rebuildable. On the original machine the verified external source is F:\CD\PS2_ALT\LargeMap-1 and the study scratch is F:\CD\PS2_ALT\LargeMap-3. A fresh location is preferable for an independent reproduction. No runtime, emulator or SDK required.

~~~powershell
$work = 'F:\CD\PS2_ALT\H2-PC-replay3'
$native = "$work\host"
$logs = "$work\new-results"
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = "$work\py"
py -3.14 -B delivery.py verify
# Skip installation when the exact dependencies are already available.
py -3.14 -m pip install --target "$work\py" numpy==2.5.5 Pillow==12.3.0 psutil==7.2.2
~~~

## Recover the external inputs

Use the original Stage 1 archive's gen/H2-32768.f32 or download the [owner-accessible draft release](https://github.com/PmNz8/tyraX/releases/tag/untagged-0b3eec90c123d42a8773) with repository access. The [asset](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757) is 1,073,872,900 bytes with SHA-256 f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30. The master has 16,385 × 16,385 little-endian FP32 heights with rows +Z and columns +X, starting at (−16,384, −16,384) at 2 m intervals. The simulation camera coordinates are shifted by 16,384. [Original metadata](../large-maps-1/data/master.json) and [page directories](../large-maps-1/data/pages.json) include sizes and hashes. Use unmodified pages64.bin, pages32.bin, base.f32 and pages.json at the work root, or encode the existing master once in an empty media destination. pages32.bin is a historical verification input only. Reserve about 8 GB including observer space. No new terrain is generated.

~~~powershell
if (!(Test-Path "$work\gen\H2-32768.f32")) {
    gh release download h2-large-maps-master-1 -R PmNz8/tyraX --pattern 'H2-32768.f32' -D "$work\gen"
}
if ((Get-FileHash "$work\gen\H2-32768.f32").Hash.ToLowerInvariant() -ne 'f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30') { throw 'Master mismatch' }
if (!(Test-Path "$work\pages64.bin")) {
    Push-Location ../large-maps-1
    try { py -3.14 -B pages.py $work } finally { Pop-Location }
}
if (!(Test-Path "$work\pages.json")) { Copy-Item ../large-maps-1/data/pages.json "$work\pages.json" }
py -3.14 -B build3.py $native
Push-Location ../large-maps-2
try { py -3.14 -B replay.py $work "$native\control" results } finally { Pop-Location }
py -3.14 -B replay3.py $work $native results
~~~

The first replay verifies the media, six controls and three native decision streams. The second runs six targeted checks against the delivered records, including delayed receipt, pressure, forced replacement, boundary sky, both offsets, pitch and the full-rate reference. It uses no pre-existing atlas. The release is not anonymous public storage. If access is unavailable and no verified copy exists, do not substitute a different map.

## Regenerate results

Use a fresh output directory. Commands below are separate and ordered. Run the timing job alone. The code only reuses a complete raw trace if its content key matches its configuration, camera key, clock, algorithm and evaluation version. The atlas caches source rays, never candidates. The header implementation, scripts, original dependencies, contract, master manifest and poses enter the lookup. The manifest also identifies the complete supplied source set. Build again after source changes. The dense trace excludes unqualified parallel timing numbers.

~~~powershell
py -3.14 -B scenario.py $work $native $logs
py -3.14 -B causes.py $work $native $logs
py -3.14 -B screen.py $work $native $logs
py -3.14 -B refine.py $work $native $logs
py -3.14 -B choice.py $work $native $logs
py -3.14 -B runner3.py $work $native $logs
py -3.14 -B assurance.py $work $native $logs
py -3.14 -B adaptive.py $work $native $logs
py -3.14 -B film.py $work $native $logs
py -3.14 -B reduce3.py $logs
py -3.14 -B evidence3.py $logs
py -3.14 -B grazing3.py $work $native $logs
py -3.14 -B timings.py $work $native $logs
py -3.14 -B latency.py $logs
py -3.14 -B charts3.py $logs
~~~

Use runner3.py as the public entry point. qualify.py is the underlying strict implementation. A final route name filters the full matrix. To isolate one main trial after building its atlas, run the following. Inspect the zero-based trace column at the indicated index. Running the reducer, latency and chart commands against a copy of the supplied results needs no master. Keep the originals sealed. Heights use metres. Raw host timing fields ending in Ns use nanoseconds. The derived latency tables use milliseconds.

~~~powershell
py -3.14 -B runner3.py $work $native $logs one F21 turn
py -3.14 -B runner3.py $work $native $logs one B1 long
py -3.14 -B runner3.py $work $native $logs one F1 descent
py -3.14 -B runner3.py $work $native $logs edge exchange
py -3.14 -B film.py $work $native $logs deadlines
~~~

The 85 initial pilots come from 71015c47, the next 33 combinations from 5e2ee413 and the check series from c1b0f475. Their source IDs intentionally differ. The final candidate is model 9 in d5455c69. Older models remain selectable. To replay the exact rejected model 8 with the final code, call screen.tryone with trial name check and the F1 configuration modified to model 8. The current choice.py writes new pilot rows with the final prefix. The delivery retains the historical failures. The video frames came from d5455c69 and the high-resolution deadline run additionally kept the audit active between observation ticks. Only the diagnostic code changed. The [scoring ledger](results/EVENTS.md) retains both resolutions.

For a new archive from a checkout only, generate the evidence first, run py -3.14 -B delivery.py manifest, commit the source, docs, results and manifest together, then run py -3.14 -B delivery.py pack F:\CD\PS2_ALT\New-H2-study.zip with an unused path. The packer checks tracked membership, frozen parent directories, member hashes and CRCs, then writes a SHA-256 sidecar. Omitted assets, local builds, environment packages, caches, earlier ZIP files and unrelated historical experiments do not enter the archive.
