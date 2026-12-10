# Reproduce stage 6 on another PC

[Draft 14](https://github.com/PmNz8/tyraX/pull/14) is stacked on [draft 13](https://github.com/PmNz8/tyraX/pull/13). The package root has PACKAGE.json with the delivery commit, MANIFEST.json, licensing notices and RAPORT_PL.md. Its large-maps-6 directory is the working directory for the commands below. The package includes compiled guests, small inputs, raw runs, old driver sources, header kit, renderer archive and the ISO writer. A full checkout is needed to regenerate historical host controls and their reference caches. The supplied guest runs, stored data analysis and disc construction do not require those caches.

## Play directly

Open TyraX_H2_duze_mapy_etap6.iso in PCSX2 with fast boot. No separate ELF, HostFS, loader or config is needed for normal play. The game starts directly in first person and streams the surroundings. Use the left stick to walk and strafe, right stick to look, or D-pad up/down to move and left/right to turn. Triangle toggles flight, R1 rises and L1 descends. Turning flight off returns the eye toward walking height. No HUD, lighting, sound or props. The disc was tested in PCSX2 with the emulated pad connected. The complete input sequence was exercised with deterministic controls. Manual pad handling is available but was not tested by a person on a physical pad.

## Environment and integrity

The measurements used Windows x64, CPython 3.14.4, NumPy 2.5.5, Pillow 12.3.0, psutil 7.2.2, MinGW g++ 16.2.0, FFmpeg and ffprobe 8.1.1 with libx264. The R5900 compiler was GCC 15.2.0 in the Tyra editor PS2DEV installation. Exact compiler, library, header, link and SDK fingerprints are in each build.json. PCSX2 2.8.2, its owner-provided BIOS, the software GS profile and the execution settings are identified by each run.json. No BIOS or emulator is distributed. Set paths for the local installation. Use a short empty scratch path and leave Python assertions enabled. Stop if a command fails.

~~~powershell
$zip = 'F:\CD\PS2_ALT\TyraX_H2_duze_mapy_etap6.zip'
if ((Get-FileHash -LiteralPath $zip).Hash -ne ((Get-Content -LiteralPath "$zip.sha256") -split '\s+')[0]) { throw 'ZIP mismatch' }
py -3.14 -B release6.py verify $zip
$work = 'F:\CD\PS2_ALT\H6Clean'
$src = 'F:\CD\PS2_ALT\LargeMap-1'
New-Item -ItemType Directory -Path $work -ErrorAction Stop
$env:TYRAX_PCSX2 = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2\pcsx2-qt.exe'
$env:TYRAX_PCSX2_INI = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2\inis\PCSX2.ini'
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:PS2SDK = "$env:PS2DEV\ps2sdk"
$env:TYRAX_EE_RUNTIME = 'F:\CD\PS2_ALT\tyraX\.tyrax-tools\msys64\mingw32\bin'
$env:PATH = "$env:PS2DEV\ee\bin;F:\CD\PS2_ALT\.tyrax-tools\mingw64\bin;$env:PATH;$env:TYRAX_EE_RUNTIME"
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
~~~

The 32-bit MinGW runtime is for EE compiler tools. Keep the 64-bit host compiler first for PC builds. Use a Python environment containing the above packages or set PYTHONPATH to its installed dependency folder. Each automated launch uses a private emulator directory and a copy of the owner's BIOS. The PCSX2 executable path and INI must both be valid. Each launch directory must be new.

## A. Guest replay without DVD or master

The first pair runs the corrected D2 and the selected candidate on the supplied 2,120-step input. Both include one warm-up and three measured passes. A validation run emits a large scratch witness. Decode the stored timing logs against their matching validation builds with the last command. The experiment keeps historical measurements immutable. Regenerate tables only in an extracted working copy.

~~~powershell
py -3.14 -B ../large-maps-4/guest.py results/bench/D2-all-time/H5.elf "$work\D2"
py -3.14 -B ../large-maps-4/guest.py results/bench/Both-all-time/H5.elf "$work\Both"
py -3.14 -B ../large-maps-4/guest.py results/bench/Both-all-check/H5.elf "$work\Check"
py -3.14 -B -c "from bench6 import *; base=D/'results/bench'; verify5.compare(base/'Both-all-time',Path('.'),base/'Both-all-check',True)"
py -3.14 -B profile6.py
~~~

For exact **source** recovery the following command looks up every content hash in the local files and two small archives. It is also suitable for the single-change screens. Compiler path strings can affect the final ELF checksum. The original signed-off ELF digests remain the execution identifiers.

~~~powershell
py -3.14 -B rebuild6.py results/bench/D2-all-time "$work\rebuild-d2"
py -3.14 -B rebuild6.py results/bench/Both-all-time "$work\rebuild-both"
py -3.14 -B rebuild6.py game/time "$work\rebuild-disc"
py -3.14 -B rebuild6.py game/check "$work\rebuild-check"
py -3.14 -B rebuild6.py game/deferred "$work\rebuild-logger"
~~~

## B. External media and complete game

Use an existing verified pages64.bin directly if available. The [owner-accessible draft release](https://github.com/PmNz8/tyraX/releases/tag/untagged-0b3eec90c123d42a8773) is release 475565552, tag h2-large-maps-master-1. The [master asset](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757) is 1,073,872,900 bytes, 16,385² little-endian binary32 values at a two-metre spacing. Repository access is required. An authenticated GitHub CLI can download the exact asset into a fresh source directory. Use binary output in Python to avoid shell redirection conversions. Allow at least 8 GB for the master, both page files, ISO and validation scratch, plus space for the optional historical PC campaign.

~~~powershell
if (!(Test-Path -LiteralPath "$src\gen\H2-32768.f32")) {
    New-Item -ItemType Directory -Force -Path "$src\gen"
    py -3.14 -B -c "import subprocess,sys; f=open(sys.argv[1],'xb'); subprocess.run(['gh','api','-H','Accept: application/octet-stream','repos/PmNz8/tyraX/releases/assets/856443757'],stdout=f,check=True); f.close()" "$src\gen\H2-32768.f32"
}
if ((Get-FileHash "$src\gen\H2-32768.f32").Hash -ne 'f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30') { throw 'Wrong master' }
if (!(Test-Path "$src\pages64.bin")) {
    Push-Location ../large-maps-1
    try { py -3.14 -B pages.py $src } finally { Pop-Location }
}
if ((Get-FileHash "$src\pages64.bin").Hash -ne '71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23') { throw 'Wrong pages' }
$iso = "$work\H6.iso"
py -3.14 -B disc6.py $src "$work\writer" game/time/H6.elf $iso
if ((Get-FileHash $iso).Hash -ne 'be359571e98cf44d0cbb83ab0602ab6077aef126306ca9856f9de9572a211708') { throw 'Disc mismatch' }
~~~

The writer needs a C++17 compiler. The ISO and its JSON receipt share the same basename. Use the supplied ELF when reproducing the exact ISO. The included 66,564-byte base is part of the executable. PAGES.BIN is the unchanged 1,481,896,960-byte level 0–6 package. The ISO contains the boot file, executable and a small page checksum in addition to those pages. The [ISO receipt](game/disc.json) lists extents. A clone obtains the writer from the pinned base commit. The ZIP carries that source under kit.

~~~powershell
py -3.14 -B guest6.py game/time/H6.elf "$work\boot" $iso disc
py -3.14 -B guest6.py game/time/H6.elf "$work\fly" $iso "2 7168 1 800 180 0"
py -3.14 -B trace6.py "$work\fly\elf"
py -3.14 -B campaign6.py "$work\live" "$work\live-results" $iso start pressure fault long holdout gsWalk gsFlight
py -3.14 -B deferred6.py "$work\ram" "$work\ram-results" $iso
~~~

The disc command is a finite boot smoke test and exits after 900 frames. For unrestricted manual play open the ISO normally. In scripted launches HostFS supplies six integers and accepts output. These denote route, limit, material (0 color, 1 texture), gameplay frames, preparation frames and vertex-witness stride (0 off). Use [the exact matrix](campaign6.py) to match the recorded runs. Omitting the case list runs that full matrix. Route 1 walks, 2 flies, 3 injects a delayed stale and a failed completion, 4 changes caps and turns, 5 loops, 6 is the reserved diagonal flight, 7 isolates material, 8 and 9 capture flying and walking GS frames. The first six advance from the measured EE frame interval. Routes 7–9 use a fixed diagnostic step. A separate [bounded recorder](deferred6.py) is only for the listed short tests. It defers HostFS until the last presentation. It has no role in the boot ISO.

## Host regression and forensic checks

For the entire historical PC comparison use a full checkout at the package commit. The omitted historical raw controls and alignment caches are supplied by the preceding commits and regenerated by their scripts. The precomputed stage 6 observations remain in the ZIP.

~~~powershell
$head = (Get-Content ../PACKAGE.json -Raw | ConvertFrom-Json).head
git clone --branch codex/h2-large-maps-native-streaming https://github.com/PmNz8/tyraX.git "$work\tyraX"
git -C "$work\tyraX" switch --detach $head
Set-Location "$work\tyraX\experiments\heightmap-2m\large-maps-6"
py -3.14 -B ../large-maps-3/build3.py "$work\host"
py -3.14 -B ../large-maps-4/build4.py "$work\host"
py -3.14 -B ../large-maps-4/replay4.py $src "$work\host" ../large-maps-4/results
py -3.14 -B inputs.py $src "$work\host" "$work\input"
if ((Get-FileHash "$work\input\replay.bin").Hash -ne (Get-FileHash ee/replay.bin).Hash) { throw 'Wrong input' }
py -3.14 -B bench6.py "$work\host" results/bench D2-all-check D2-all-time Both-all-check Both-all-time
py -3.14 -B walkprofile.py "$work\probes" "$work\profiles"
py -3.14 -B pc6.py $src "$work\host" "$work\pc" build
py -3.14 -B pc6.py $src "$work\host" "$work\pc" full
py -3.14 -B pc6.py $src "$work\host" "$work\pc" safety
py -3.14 -B pc6.py $src "$work\host" "$work\pc" film
g++ -std=c++17 -O3 -DH5_MODE=8 -ffp-contract=off -static -shared reconstruct.cpp -o "$work\host\resolve.dll"
py -3.14 -B quality6.py $src "$work\host"
py -3.14 -B quality6.py $src "$work\host" ram-traverse-1 ram-flight-1 ram-walk4500-1 ram-walk3000-1
py -3.14 -B numeric6.py $src $work
py -3.14 -B report6.py
py -3.14 -B audit6.py $src
py -3.14 -B findings6.py
~~~

The coverage DLL uses the previous corrected D2 code path (mode 8). The observer reads the archived poses, current resident pages and active phases. It never schedules a guest page. The two tape-only validation dumps are lossless deltas against a generated C1 witness. The campaign launchers never need that witness to play. Diagnostic videos for stage 6 are actual GS readbacks. Intermediate raw RGBA frames are omitted and can be recreated with the two GS cases.

Use [SOURCES.json](results/SOURCES.json) to resolve any record. It records build input, source and binary hashes, launch profile, guest choice, recorded data and controls. The original game/time and game/check sources are at 724000ce72e9e3176f543a7e05fbfc0377a68b38 and in the content-addressed source archive. The later logging control is a separate ELF. Final results do not depend on a private scratch path.
