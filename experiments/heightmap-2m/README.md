# Resident heightfield experiment

[Stage 23b · Oxide-VCL in Lark PLAY-Q](large-maps-23b/README.md) adds an optional mixed VU1 build. The [full-scene comparison](large-maps-23b/RESULTS.md) keeps the original programs as the default.

[Stage 23a · Lark PLAY-Q](large-maps-23/23a.md) fixes a missed page near terrain corners and gives the right stick a slower ±135° sweep with a two-second hold.

[Stage 23 · Lark PLAY-Q](large-maps-23/README.md) adds a resident SPU2 mix for flight, hunting and life on the ground. [Listen to a DVD flight](large-maps-23/results/lark-flight.mp3) or see the [timings and memory use](large-maps-23/RESULTS.md).

[Stage 22 · Merlin PLAY-Q](large-maps-22/README.md) packs the Cirrus height stream as UINT16 and runs every-step morphing in INT32. The 51-slot build saves 332,672 B of EE memory. See the [timings, quality checks and cache decision](large-maps-22/RESULTS.md).

[Stage 21 · Cirrus PLAY-Q](large-maps-21/README.md) raises the flight ceiling to 256 m and spreads the existing gulls and ravens across a wider height range. See the [altitude decision](large-maps-21/RESULTS.md).

[Stage 20 · Kestrel PLAY-Q](large-maps-20/README.md) adds wing-driven acceleration, gliding, banked turns and independent look to Talon. See the [flight and camera results](large-maps-20/RESULTS.md).

[Stage 19 · Talon PLAY-Q](large-maps-19/README.md) adds wildlife, close-range hunting and flight energy to the Rush optical game. See the [measurements and remaining limits](large-maps-19/RESULTS.md).

The [third large-map study](large-maps-3/README.md) qualifies full and alternate-frame morphing, pitch-sensitive selection, collision and two-bank safety on PC. See the [decision in Polish](large-maps-3/RAPORT_PL.md), [event-level comparison](large-maps-3/results/EVENTS.md) and [replay guide](large-maps-3/RESUME.md). The full-rate trial is retained as a partial improvement.

The [second large-map study](large-maps-2/README.md) compares geometry, transitions and 2× versus 4× steps on PC. See the [decision in Polish](large-maps-2/RAPORT_PL.md), [host evidence](large-maps-2/results/TABLES.md) and [replay guide](large-maps-2/RESUME.md). It leaves the Stage 4 engine and prior research unchanged.

The [large-world study](large-maps-1/README.md) compares bounded FP32 streaming and terrain cuts on PC. See the [decision](large-maps-1/REPORT.md), [replay instructions](large-maps-1/README.md#reproduce-the-study) and [frozen backup](large-maps-1/RESUME.md). The last qualified engine build remains Stage 4.

The [Stage 4 decision](stage4/REPORT.md) selects the renderer with pointer command reuse and direct bounds refresh. See [verify and play](stage4/README.md#verify-and-play) for the latest qualified image and the [large-map handoff](stage4/NEXT_LARGE_MAPS.md) for the next investigation.

The [Stage 3 report](stage3/REPORT.md) compares the earlier renderer and VU0 changes with the [frozen Compact backup](stage2/RESUME.md).

The [Stage 2 optimization and playable image](stage2/README.md) use this experiment as a frozen control. The original Stage 1 results below remain unchanged.

H2 starts at PR #5 (34718723955d2e0590358758b1278b694764690b). The checked-in HEIGHT.BIN contains 513 by 513 little-endian floats in metres, row-major from (-512,-512), columns east (+X), rows +Z. See [the verified manifest](inputs/map.json). To repeat extraction use Python 3.14 with NumPy and run `py -3.14 extract.py PATH_TO_STAGE4_INPUTS.tar.xz`. The pinned archive is in experiments/terrain-dvd/stage4/fixtures at 11db1fc65fd18f7ae529dd27fbc3a1230e95a95a. Extraction checks all samples against the text and the five orientation anchors.

## Layout and first profile

The runtime directory adapts examples/streaming-flight at the pinned base. It retains separate tile surfaces, VU0 packing, 99-record packages, VU1 submission, deferred preparation and the eight-frame transition. The Q fixture supplies the ordinary scene, clock, camera and collision storage. Each 64 m bound includes all native samples and the overlapping root cell corners. Convex interpolation on the aligned grids cannot leave that interval. Coverage counts four quadrants per patch (the original counter used the mask value 15).

|LOD|spacing m|patch m|parent split/merge m|distance morph m|
|--:|--:|--:|--:|--:|
|0|2|16|12|7.8–12|
|1|4|32|20|13–20|
|2|8|64|36|23.4–36|
|3|16|128|72|46.8–72|
|4|32|256|144|93.6–144|
|5|64|512|288|187.2–288|
|6|128|1024|root|none|

The original radii have no separate exit hysteresis. The scale is steps/4 for both columns on the right. Initial limits are 384 logical tiles, 320 expanded banks, 192 ordinary children plus near reserve and 177000 preparation ticks. No artificial memory reservation.

## Windows reproduction

Use 64-bit Python 3.14 with NumPy and Pillow, Git, the TyraX Windows PS2DEV v2 toolchain, MinGW and the reference PCSX2 2.8.2 installation with a locally supplied BIOS. Run in this directory. Adjust paths to match the local installation. Use a new external work directory for a new build. The experiment requires the frozen Stage 7 fixture for the ordinary game, measurement tools and control archive. The game itself reads only the separate height file and ordinary scene resources.

~~~powershell
$work = 'F:\CD\PS2_ALT\H2-work'
$tools = 'F:\CD\PS2_ALT\.tyrax-tools'
$env:CXX = "$tools\mingw64\bin\g++.exe"
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:TYRAX_EE_RUNTIME = 'F:\CD\PS2_ALT\tyraX\.tyrax-tools\msys64\mingw32\bin'
$env:TYRAX_PCSX2 = "$tools\PCSX2\pcsx2-qt.exe"
$env:TYRAX_PCSX2_INI = "$tools\PCSX2\inis\PCSX2.ini"
$env:ZSTD_DLL = 'C:\Program Files\Git\mingw64\bin\libzstd.dll'
py -3.14 -B prepare.py $work
py -3.14 -B build.py $work
py -3.14 -B run.py $work central legacy
py -3.14 -B analyze.py $work H2
py -3.14 -B edges.py $work H2
py -3.14 -B run.py $work T1-1
py -3.14 -B run.py $work all
py -3.14 -B build.py $work --r1
py -3.14 -B run.py $work --r1 --label R1 low turn
& $env:TYRAX_PCSX2 -fastboot -- "$work\runs\H2\play\H2.iso"
~~~

Repeat the all command to resume. Each case checks the ISO hash, embedded ELF, entry word, HostFS and completion receipt. Free flight uses the same binary without STAGE2.CFG and allocates no series or capture buffers. Use the sticks to fly and look, sprint for 40 m/s instead of 20. The launch command uses the selected PCSX2 profile. Measurement boots use a separate software GS profile.

## Frozen campaign

After the faithful pilot and 10, 16 and 22 quarter-step screens, use 16 steps for every route (4 times the table radii, 48/80/144/288/576/1152 m). This was the lowest tested profile passing all seven depth checks. The measured near and far are 0.1 and 51200 m with 60 degree FOV, 448 square and the original projection. The horizon uses the actual far plane. No extra range cutoff is active on this map.

The generator runs inside the existing terrain submission batch. Opening a second batch stopped the first test at frame zero. A culled child keeps its quadrant masked. An unavailable child can still fall back. The stitch also pins incident parent corners when all four of their children have replaced the parent. This corrects a transient mismatch at legacy frame 8. The coverage counter subtracts popcount from 4u. AllQuadrants stays 0x0f.

The native build calls the EE compiler and archiver directly. No editor build, WSL or PR2 patch is required. The quiet Stage 7 library supplies shared components. The PR5 QBuffer object is recompiled and replaced to honor cacheWholeBody. R1 additionally rebuilds the BBox object. The first object in the link owns the writable collision BSS, checked against accidental inclusion of the packed map in the ELF. The 2048 KiB free-memory guard in the fixture allocates nothing.
## Results and replay

[Report](REPORT.md) | [Build and ISO manifest](results/manifest.json) | [Distributions](results/summary.json) | [Raw runs](results/measurements.zip)

For a quick replay from this directory, only Python and a configured PCSX2 are needed. The verification command checks every published transfer, the source manifest and both files inside the disc. Use an empty output directory. Set $work and the emulator path as above.

~~~powershell
py -3.14 -B smoke.py "$work/replay"
& $env:TYRAX_PCSX2 -fastboot -- "$work/replay/H2-play.iso"
py -3.14 -B series.py "$work/tables" H2/T1-1 H2/T2-1 H2/circuit-1 H2/flight H2/m0-flight probe/turn
~~~

For a fresh build clone with core.autocrlf=false. Keep vendor/tyra. Set the example variables above to your local paths, including the directory containing the 32-bit EE host DLLs. Start with prepare.py and the build above. Before the full campaign check the generated collision code and the submitted strips. Continue with these controls after the main and R1 commands. Use bare Python without -O so that verification remains active.

~~~powershell
& $env:CXX -std=c++17 -O2 -static "-I$work/game/inc" grid.cpp -o "$work/grid.exe"
& "$work/grid.exe"
py -3.14 -B run.py $work flight m0-flight trace-flight trace-lap
py -3.14 -B run.py $work --r1 --label R1 flight
py -3.14 -B build.py $work --probe
py -3.14 -B run.py $work --label probe low turn flight
py -3.14 -B build.py $work --object
py -3.14 -B run.py $work --label object central
py -3.14 -B run.py $work --label pressure --banks 48 --logical 96 turn
py -3.14 -B run.py $work --label small --banks 64 turn
py -3.14 -B run.py $work --label H2near --steps 22 central legacy
py -3.14 -B analyze.py $work H2 object H2near
py -3.14 -B edges.py $work H2
py -3.14 -B empty.py $work
py -3.14 -B spatial_h2.py $work
py -3.14 -B reduce.py $work
py -3.14 -B publish.py $work
~~~

**Resume** with the same environment and directory using `py -3.14 -B run.py $work all`, followed by the commands for the desired controls and reduction. For a single independent run use `py -3.14 -B run.py $work --label repeat T1-1`. Existing receipts are verified and reused. Use new labels or a new working directory when changing the ELF or settings. Only the named campaign labels enter the reduction. Use --partial on reduce.py for incomplete main runs after preparing the reference, final ELF and paired diagnostic controls. Publishing replaces local results. The archived early screens predate the final fixes and are optional historical inputs. To repeat a threshold screen with the final code use e.g. `py -3.14 -B run.py $work --label test10 --steps 10 central legacy` followed by `py -3.14 -B analyze.py $work test10`.

The ZIP preserves each final guest transfer with its case, layout, configuration and receipt, plus normalized settings and the short current Q controls. Private launch paths and emulator log tails are omitted. Raw rows share the Stage 7 transport. Use series.py on final H2 labels to export frames and sampled memory in CSV. Frame index zero is included. Time columns without Ms are EE Count ticks. Camera columns are float metres. The new vertex and triangle columns describe complete native patches before masking. The field names in the JSON reducer follow the transport names mapped in runtime/guest.hpp. To rerun offline film and delivery checks, unpack the ZIP in an external prepared work directory with the pinned q checkout, extracted inputs and host depth helper. The RAM reduction additionally needs the matching unstripped H2 build.
