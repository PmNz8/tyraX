# Reproduce H2 stage 12

The exact stage 11 DVD, master, pages, scene and anchor table are checked by lab12.py pin. Preserve draft 19 as the parent. Use Python 3.14 and the paths and toolchain described in the [stage 11 handoff](../large-maps-11/RESUME.md). Set H2ROOT to the workspace containing LargeMap-1, H2WORK to a short new directory on a drive with free space, and H9_MEDIA to the restored private stage 11 media directory. All results default to H2WORK/results. Boot the unmodified stage 11 release with lab12.py preflight. Run one emulator at a time.

The pilot locations were selected from source heights before screening. Only slope and ridge are exploration cases. Border is withheld. Stage 12 builds use source bytes from the stage 11 measured manifest plus the checked-in overrides. Modes 0, 1 and 2 use the original lookup, published grid index reuse, and index plus adjacency reuse respectively. Fence probes preserve the original FINISH handshake and sample both clocks and read-only hardware status. Their extra polling and bounded output are separate from normal qualification. All ordinary builds retain the original DMA drain, GS FINISH and immutable span release ordering.

Run the short, terrain and long groups of matrix12.py with H2ISO pointing to the candidate image. All their arms use the same optical layout. The world, memory, witness and films groups use the same path. The fence group adds one paired long series per speed. Its 40 m/s journey drives the same controller handler and returns after crossing 3072 metres, stopping to land and walk. The 20 m/s course retains the historical route. The short single-VU comparisons set just vuThread to false. The two profiles have different hashes and remain separate in the report.

The host monitor timestamps log delivery and reads thread CPU counters after the duration of a game frame. Keyboard messages target only the new emulator process. Windows marked the rendering window hidden on this machine. The first attempt required a visible window and posted zero events. Keep its file as a negative control. The subsequent attempt addresses the actual titled Qt render window. The actual DVD uses the standard pad handler and boots without an ELF override.

The mapped input produced movement in both the detailed guest and the unmodified standalone DVD. The shortreturn route holds the mapped stick at 40 m/s, stops to orbit, flies back to its starting area and parks. It measures the minimal full and terrain-only processes directly over optical evictions. controls12.py reduces guest positions, edge delivery, evictions and the return distance from those sessions.

The short relocation-only revisit installed 46 pages in the 51-slot cache and evicted zero. The driven short return recorded 31 evictions in each minimal program. The main 6464 m returns recorded 131 evictions each. The campaign evidence and measured build references are available in [draft PR 20](https://github.com/PmNz8/tyraX/pull/20).

The observer uses the stage 11 ray denominators and renders the terrain below all other scene layers. The external deadline for startup is relative to main and can precede the first sample. Motion measurements compare both cuts at a single world position with the same camera. Camera reconstruction covers the 287 animated vertices. The measured strip of terrain, diagnostic flip times and silent GS sequences are distinct records.

## Portable replay

Extract the private analysis ZIP into a short, permanent path. Start PowerShell in its large-maps-12 folder. H2SRC contains the original grid in gen/H2-32768.f32 and the original pages64.bin. H2ROOT points to the existing external tools and large inputs from the stage 11 handoff. Use the same PS2DEV, native MinGW, PCSX2 2.8.2 and owner-supplied BIOS as the pinned receipts. Set TYRAX_PCSX2, TYRAX_PCSX2_INI and TYRAX_EE_RUNTIME explicitly for a different installation. The input table, scene, host DLLs, pinned Tyra headers/library and ISO writer are supplied privately.

The original PAGES.BIN can also be extracted from the release DVD and saved as pages64.bin. Its 1,481,896,960 bytes have SHA-256 71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23. Use the original F32 master identified by results/pin.json for independent geometry replay. The host dependencies are NumPy 2.5.5, Pillow 12.3.0 and psutil 7.2.2. GS encoding also requires ffmpeg and ffprobe on PATH.

~~~powershell
$pack = (Resolve-Path ..).Path
$env:H2ROOT = 'F:\CD\PS2_ALT'
$env:H2SRC = "$env:H2ROOT\LargeMap-1"
$env:H2WORK = 'E:\H2-Replay12'
$env:H2HOST = "$pack\host"
$env:H9_MEDIA = "$pack\media"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
py -3.14 -B restore12.py play "$env:H2WORK\builds\play"
if ($LASTEXITCODE) { throw 'ELF replay failed' }
$env:PATH = "$env:H2ROOT\.tyrax-tools\mingw64\bin;$env:PATH"
py -3.14 -B ../large-maps-6/disc6.py $env:H2SRC "$env:H2WORK\writer" "$env:H2WORK\builds\play\H6.elf" "$env:H2WORK\candidate.iso"
if ($LASTEXITCODE) { throw 'DVD replay failed' }
$env:H2ISO = "$env:H2WORK\candidate.iso"
py -3.14 -u -B lab12.py play:disc
~~~

Hashes and build roles are in results/SOURCES.json. Each raw run records its ELF, exact configuration string, disc, profile hash and instrument class. The source archive stores each generated config.hpp and individual source file by SHA-256. restore12.py remaps paths embedded by assertions when compiling elsewhere. Replace play with any recorded arm in a new destination to reproduce its ELF. For the control optical boot use the stage 11 image and release11, whose executable differs from the stage 12 candidate.

To reobserve a supplied 180-step camera run, use a fresh results directory and copy the B build and map receipts plus the original pivot trace into it before launching observe12.py. The independent observer needs the external master and page file even for an existing trace.

~~~powershell
$env:H9_RESULTS = "$env:H2WORK\review"
New-Item -ItemType Directory -Force "$env:H9_RESULTS\B" | Out-Null
Copy-Item .\results\B\build.json,.\results\B\map.json "$env:H9_RESULTS\B"
Copy-Item .\results\B\pivot_10_1_3 "$env:H9_RESULTS\B" -Recurse
py -3.14 -B observe12.py B:dense:pivot_10_1_3
~~~

On the original campaign checkout build12.py takes a list of arm:links:logger:render:fence configurations. Measured executables and commits are indexed separately. To repeat the matrix in a fresh tree use restore12.py for each arm first, then matrix12.py short terrain long world memory witness films fence. The old preflight and exploratory sweeps use the unmodified stage 11 image. Use lab12.py for the additional short probes, actual keyboard test and phase film as listed in the run manifest. dvdpad12.py drives the standalone optical release. After the emulator exits run reduce12.py, pairs12.py, incident12.py and fences12.py. offline12.py geometry surfaces actors entries uses host-only workers and the original stage 11 oracle. images12.py encodes the private raw GS reads. checks12.py combines the completed measurements.

Run controls12.py and border12.py before checks12.py. The independent re-run in a fresh extraction rebuilt play and the complete DVD, booted that DVD with HostFS disabled and reproduced the exact pivot observer result. The original and reproduced boot markers and the pivot digests are retained in [the replay receipt](results/replay.json). Check it from the original measured-work environment with replay12.py followed by the separate reproduction work path.
