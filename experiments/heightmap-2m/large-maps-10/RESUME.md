# Reproduce the stage 10 measurements

Use [draft 18](https://github.com/PmNz8/tyraX/pull/18) based on [draft 17](https://github.com/PmNz8/tyraX/pull/17). The fork point is 41a219ce09ceb56af2e3d62bc493d2d8b029c6dc. The measured stage 9 inputs are live and play from b192ebd6fefd131bd0816791c673c55b5ef399da. The earlier label final denotes a different support loop. The stage 10 standard comparison uses ad168e7e853577fcb06d72798cfe10e9119953af for base / live / baseproof / proof / play / terrain / memory. The separate 250-site trial and all colour counters use a06908925b34d11086a4c841a0cbdb8c9cff46d9. Check each arm separately in [SOURCES.json](results/SOURCES.json), including the exact generated config, build flags, SDK hashes, ELF and mounted disc. The [archive](results/source.zip) deduplicates translation units by SHA-256. Do not build every variant from the last checkout.

## Inputs and scope

The local TyraX_H2_duze_mapy_etap10_ANALIZA.zip contains a Polish report, input brief, sample GS readbacks, scripts, checks, outlier contexts, selected raw frame streams, local play image, scene.bin, the stage 9 offline kit and four observer DLLs. PACKAGE.json hashes every entry. The full draft includes the other recorded H6.bin.gz streams and heavy terrain witnesses. Regenerate the dense ray hits and per-node rejection lists from the raw rows if required. The main DVD, video tracks, master grid, page file, emulator, BIOS, EE SDK, Python dependencies and model sources are outside this review archive. The executable resource is the exact stage 9 scene. No asset conversion, .blend or replacement texture is needed. Leave the existing stage 9 private archive and the original source directory intact.

The same tool installations and BIOS are required for an exact comparison. See the [earlier inventory](../large-maps-9/results/offline.json). Use CPython 3.14 with NumPy, Pillow and psutil, MinGW g++, R5900 GCC 15.2.0, PCSX2 2.8.2 and the original libraries. FFmpeg and ffprobe are needed for new readbacks. Never publish a BIOS, scene package, private video, linked executable or disc.

## Verify and rebuild

Use PowerShell in the extracted large-maps-10 directory. Choose an empty work directory, keep assertions enabled and stop on failure. Paths below describe the measured host. Supply an operator-owned BIOS through the PCSX2 installation. The installed settings are only read. In a checkout point H9_MEDIA at the existing private scene directory, set H2HOST to the verified host DLL directory and omit --analysis for the complete receipt check.

~~~powershell
$parent = 'F:\CD\PS2_ALT'
$pack = (Resolve-Path ..).Path
$work = "$parent\ReplayStage10"
New-Item -ItemType Directory -Path $work -ErrorAction Stop
$env:H2SRC = "$parent\LargeMap-1"
$env:H2WORK = $work
$env:H9_MEDIA = "$pack\media"
$env:H2HOST = "$pack\host"
$env:H2ISO = "$parent\TyraX_H2_duze_mapy_etap9_DVD.iso"
$env:H10_DISC = "$work\stage10.iso"
$env:H9_FILMS = "$work\films"
$env:PYTHONPATH = "$env:H2SRC\py"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:PS2SDK = "$env:PS2DEV\ps2sdk"
$env:TYRAX_EE_RUNTIME = "$parent\tyraX\.tyrax-tools\msys64\mingw32\bin"
$env:TYRAX_PCSX2 = "$parent\.tyrax-tools\PCSX2\pcsx2-qt.exe"
$env:TYRAX_PCSX2_INI = "$parent\.tyrax-tools\PCSX2\inis\PCSX2.ini"
$env:PATH = "$env:PS2DEV\ee\bin;$parent\.tyrax-tools\mingw64\bin;$env:PATH;$env:TYRAX_EE_RUNTIME"
py -3.14 -B release10.py check "$parent\TyraX_H2_duze_mapy_etap10_ANALIZA.zip"
py -3.14 -B restore10.py verify --analysis
py -3.14 -B restore10.py play "$work\builds" --analysis
~~~

Use all instead of play to rebuild the whole index once. Each build uses its original include order and remaps assertion file names. Unused counters in minimal builds can generate warnings. The stripped outputs are checked by hash. [Rebuilds](results/rebuilds.json) lists the separate source-only checks. The SDK and the build environment must match even when the original checkout is unavailable.

## Master, writer and controls

Reuse the master and pages specified in [pin.json](results/pin.json). Only if missing, follow [stage 9 recovery](../large-maps-9/RESUME.md#master-and-dvd), using the existing owner-accessible master asset 856443757 of draft release 475565552 and the archived page encoder. Do not generate a replacement world. The master has 16385 by 16385 FP32 samples. The original 51-slot page layout is unchanged. The ISO writer verifies the path table, each sector offset and each embedded file. Keep its JSON next to the image. For fresh launches keep H9_RESULTS separate from the archived data.

~~~powershell
py -3.14 -B protocol10.py verify
py -3.14 -B sites10.py
py -3.14 -B ../large-maps-6/disc6.py $env:H2SRC "$work\writer" "$work\builds\play\H6.elf" $env:H10_DISC
if ((Get-FileHash $env:H10_DISC).Hash -ne 'f2e3fab984e67bc9ba4a10c37a631f44c033278ef14ff9d493f4b4769e2e8ae1') { throw 'DVD mismatch' }
$env:H9_RESULTS = "$work\results"
New-Item -ItemType Directory -Path $env:H9_RESULTS -ErrorAction Stop
Copy-Item -LiteralPath .\results\pin.json -Destination $env:H9_RESULTS
py -3.14 -u -B protocol10.py dvd
~~~

The standalone boot loads cdrom0:\TYRAX.ELF;1 with HostFS disabled and runs to frame 900. For interactive use boot the ISO normally without an ELF override. The initial setting is hover at 20 m/s. Left stick moves, right stick looks, L2 holds the travel heading during a look. Square switches between 20 and 40 m/s. R1 and L1 adjust altitude. Triangle changes ground / air state. D-pad up and down give full forward and reverse, left and right turn. The automatic boot detects pad presence. The scripted campaign exercises the pilot. Physical pad and console operation remain unverified.

## Repeat the matrix

Use the full restore above. Keep one emulator process at a time. Every timed comparison streams the DVD through guest CDVD. HostFS carries only test commands, traces and diagnostic readbacks. Every boot gets a new directory. A receipt can be reused only with a matching image, config and ELF. A stopped guest without a flushed trace must be retained separately before retrying. Never count that launch as a completed run. The two interrupted attempts are recorded in [incomplete.json](results/incomplete.json) and [preboot-pause.json](results/preboot-pause.json).

The pin and short runs use the stage 9 ISO and its JSON. If needed, remaster it with the same writer and pin-play/H6.elf into a fresh path. Then mount the new disc for the withheld direction and all subsequent runs. The larger test is the only second workload. Keep it separate from selection. The extra command represents the single additional pair at both speeds after inconclusive first and second pairs. It is included for replication of this campaign.

~~~powershell
py -3.14 -u -B protocol10.py pin short
py -3.14 -u -B protocol10.py dvd reserve long extra
py -3.14 -u -B sync10.py
py -3.14 -u -B protocol10.py witness minimal capture
py -3.14 -u -B protocol10.py larger
~~~

For one diagnostic use lab10.py arm:label1:label2 with H2ISO pointing to the appropriate disc. For example, the first short pair is base:speed40-1_2_1_3 live:speed40-1_10_1_3. Labels encode route, policy, camera, parts and optional capture stride. A stride above 1000 includes preparation and subtracts 1000. Parts 0, 1, 2 and 3 mean terrain, terrain with actor, terrain with buildings and all. Mode 3 in the build receipt denotes the allocator diagnostic. Wait for the post-flip flush before reading a timing trace. Use schedule.json for actual order and SOURCES.json for the screening inventory. The optional profile comparison makes a separate copy of the settings and changes only vuThread.

## Analysis

In a complete checkout use a copy of the results when regenerating derived files. H9_RESULTS points to the analysis tree. Keep build.json and map.json under each arm, copied from the build directory or the archived receipts. Use observe10.py with dense for every short step, route for saved long cuts, and sites for sampled witnesses. Each observer result records the input SHA-256, mode, denominators, event indices, reference counts and elapsed time. Delete no measurements. Use a fresh destination to recompute existing observer entries. The following example repeats a representative check on an extracted kit.

~~~powershell
$env:H9_RESULTS = "$work\sample"
New-Item -ItemType Directory -Path "$env:H9_RESULTS\live" -Force
Copy-Item -LiteralPath .\results\live\build.json,.\results\live\map.json -Destination "$env:H9_RESULTS\live"
Copy-Item -LiteralPath .\results\live\pivot_10_1_3 -Destination "$env:H9_RESULTS\live" -Recurse
py -3.14 -B observe10.py live dense pivot_10_1_3
~~~

For full reduction, restore H9_RESULTS to the analysis tree with every receipt, short and long raw capture. First reproduce each observer job with its archived kind. Then use the commands below. The support checks use FP64 reconstruction of the actual cut for model placement. Videos require the separate private H6.gs dumps in H2WORK. They have no audio and their nominal playback rate is independent of host timing. Scene capture is outside performance runs. The archive and receipt commands operate on the original checkout and build scratch, so use verify for a replay.

~~~powershell
py -3.14 -u -B tables10.py all short long larger
py -3.14 -u -B contact10.py compare start blind mix pressure support
py -3.14 -u -B support10.py base live examine baseproof proof ids idbase idlive
py -3.14 -u -B memory10.py --primary
py -3.14 -u -B memory10.py
py -3.14 -u -B checks10.py schedule compare validate
py -3.14 -u -B tables10.py tables
py -3.14 -u -B pixels10.py
py -3.14 -u -B film10.py
~~~

The standard ISO is the only proposed continuation. Keep both drafts unmerged. Resume from [the measured results](RESULTS.md), especially the joint readiness / cadence incidents, the two phase metrics and the evidence limits. The scripted pressure camera explicitly sweeps from 89 to −28 degrees. Keep its clipped frames in support.json. Compare the timed A/B traces separately from heavy witnesses since this script uses guest time. Check the playable pitch range of −10 to 65 degrees separately. The controller scripts and standalone boot cannot qualify physical hardware.
