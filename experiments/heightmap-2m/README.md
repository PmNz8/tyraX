# Resident heightfield experiment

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
