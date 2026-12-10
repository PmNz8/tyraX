# Reproduce the stage 9 DVD experiment

Start from [draft 17](https://github.com/PmNz8/tyraX/pull/17) stacked on [draft 16](https://github.com/PmNz8/tyraX/pull/16). Leave both drafts open. The parent handoff is f273b213ebe91b37e23e1e72bf3d592974e61694 and its measured runtime source is 54e6978493a1eb713230c8dacefb21a071609c57. The [stage 9 index](results/SOURCES.json) pins every build and every run separately. The timing guest live, minimal play, diagnostic proof and allocator inventory memory use source b192ebd6fefd131bd0816791c673c55b5ef399da. The first fitted candidate final, fit, dvd and the terrain-only minimal build use 8acf513f665dc7bfd96cf8fe7a2ed23279146c1b. Terrain compiles the model paths out entirely. Preview and support use 712b35e1dd13e519b442c2d4020aae16f006f0ed. The colour counter ids is a later diagnostic only. The first pilot predates its exact source commit. Git archive and the generated config preamble agree with all 13 translation-unit sets. The build receipts include compiler target, ABI, SDK file hashes, linker inputs and options. Check and census were linked as first-candidate alternatives but never used for results.

## What to retain

- The local TyraX_H2_duze_mapy_etap9_ANALIZA.zip contains the Polish report, sample GS readbacks, scripts, manifest, derived data, selected raw traces, scene.bin, play/H6.elf, source snapshots, frozen Tyra headers and library, ISO writer and the four host observer libraries. PACKAGE.json hashes every entry and records the delivery commit. Size-heavy validation arrays, repeated raw traces, dense hits, per-node lifetime and refusal streams are available in the full branch.
- The separate private TyraX_H2_duze_mapy_etap9_ZASOBY.zip holds the chosen .blend with its packed textures, five OBJ/MTL pairs at each of two detail levels, the shared PNG, conversion product and the 13 ELFs with receipts. The alternative model is only needed to repeat its visual comparison. Its identity is in [assets.json](results/assets.json). The four clips, packed images and 170 placements used by the game can be recovered without that model. Leave all source assets unmodified.
- Neither archive bundles the map, PCSX2, a BIOS, PS2DEV or a ready-to-play ISO. The public branch intentionally omits the private assets, executable payloads, player shots and recordings. Keep the two local ZIPs, DVD, GS directory and SHA256 sidecars. Do not copy all models into the repository.
- [Tool identities](results/offline.json) include CPython 3.14.4, NumPy 2.5.5, Pillow 12.3, psutil 7.2.2, Blender 5.2.1, MinGW g++ 16.2.0 and FFmpeg 8.1.1. Keep the original R5900 GCC 15.2.0 and PCSX2 2.8.2 installation. Compare binary, emulator, profile and local BIOS hashes to the run receipts. The operator provides their own BIOS.

## Clean replay on Windows

Extract the review package. Run these commands in its large-maps-9 directory. Supply the original installations and choose a new scratch path. Enable Python assertions. Stop on any nonzero program exit. Keep the 32-bit support DLL directory after MinGW on PATH. The local Python installation also needs psutil, provided here through the existing map work directory.

~~~powershell
$parent = 'F:\CD\PS2_ALT'
$pack = (Resolve-Path ..).Path
$work = "$parent\ReplayStage9"
$env:H2SRC = "$parent\LargeMap-1"
$env:H2WORK = $work
$env:H9_MEDIA = "$pack\media"
$env:H2HOST = "$pack\host"
$env:H2ISO = "$work\stage9.iso"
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
New-Item -ItemType Directory -Path $work -ErrorAction Stop
py -3.14 -B release9.py check "$parent\TyraX_H2_duze_mapy_etap9_ANALIZA.zip"
py -3.14 -B restore9.py verify --analysis
py -3.14 -B restore9.py all "$work\builds" --analysis
~~~

Use play instead of all for the disc program alone. In a full checkout point H9_MEDIA at the private media directory and omit --analysis to require every raw input. The [identity checks](results/rebuilds.json) cover each stripped program. The original source set is taken from source.zip, with path mappings for assertion strings. The full checkout uses vendor includes, stage4/results/game.zip and the original ISO writer at 916efa70f482d380598ce5ebaf5dd5c67435b15a. The small archive carries the exact offline kit. Scratch builds may log unused counter warnings in the minimum configuration.

## Master and DVD

Prefer existing verified files. If the pages are missing, use the owner-accessible [stage 1 master](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757), draft release 475565552, asset 856443757. The raw grid is 16385 square, little-endian FP32, 1073872900 bytes. The archived encoder can regenerate pages from that grid. No new height generation is involved.

~~~powershell
$src = $env:H2SRC
if (!(Test-Path "$src\gen\H2-32768.f32")) {
    New-Item -ItemType Directory -Force -Path "$src\gen"
    py -3.14 -B -c "import subprocess,sys; f=open(sys.argv[1],'xb'); subprocess.run(['gh','api','-H','Accept: application/octet-stream','repos/PmNz8/tyraX/releases/assets/856443757'],stdout=f,check=True); f.close()" "$src\gen\H2-32768.f32"
}
if ((Get-FileHash "$src\gen\H2-32768.f32").Hash -ne 'f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30') { throw 'Master hash' }
if (!(Test-Path "$src\pages64.bin")) { py -3.14 -B ../large-maps-1/pages.py $src }
if ((Get-FileHash "$src\pages64.bin").Hash -ne '71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23') { throw 'Page hash' }
py -3.14 -B ../large-maps-6/disc6.py $src "$work\writer" "$work\builds\play\H6.elf" $env:H2ISO
if ((Get-FileHash $env:H2ISO).Hash -ne 'a9f97d71de91ba0a2b77d7b31be583bf1ef755ea1bae88909c9c072540237fe3') { throw 'DVD hash' }
$env:H9_RESULTS = "$work\results"
py -3.14 -u -B lab9.py play disc
~~~

The standalone boot must load cdrom0:\TYRAX.ELF;1 and reach frame 900 with HostFS disabled. Boot the DVD directly to play. Use the left stick for motion, the right stick for view, L2 to hold the travel heading while looking, Square to alternate 20 and 40 m/s, R1/L1 for altitude and Triangle for ground/air transitions. D-pad up and down provide exact full forward and reverse input. Left and right turn. The initial setting is hover at 20 m/s. Emulated pad detection and scripted controls have been checked. No human controller or physical-console test was performed.

## Conversion from selected originals

Extract the resource ZIP under a separate folder. Its models directory replaces the original read-only collection. The other .blend is optional, with recorded comparison metadata used when absent. Check the resulting asset JSON and scene bytes against the original manifest.

~~~powershell
$models = "$work\assets\models"
py -3.14 -m zipfile -e "$parent\TyraX_H2_duze_mapy_etap9_ZASOBY.zip" "$work\assets"
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 --python .\sample9.py -- $models "$work\raw"
py -3.14 -B assets9.py $models "$work\raw" $src "$work\converted"
if ((Get-FileHash "$work\converted\scene.bin").Hash -ne '0ea70f6f87e9dd99f9d7f7e685852ba2482af74981b575bf1844fd847d12b19b') { throw 'Scene mismatch' }
if ((Get-FileHash "$work\converted\assets.json").Hash -ne (Get-FileHash results\assets.json).Hash) { throw 'Manifest mismatch' }
~~~

## Rerun protocol

Run one emulator at a time with the private settings from guest6.py. The release ISO remains mounted in every timed and validation run. HostFS supplies test commands and log output only. Each invocation verifies the guest hash. Existing reports with matching inputs can be reused. For a fresh repeat choose a new work directory. Every case is a new cold process and a new page cache. The full launch inventory is in SOURCES.json. To replay the first set, use the matching disc from that index, built with dvd instead of play. Preview, support and fit use the archived stage 8 disc. The preflight uses [stage 8](../large-maps-8/RESUME.md) with its original guests.

~~~powershell
py -3.14 -u -B lab9.py live mix_2_1_3 mix_0_1_3 pivot_2_1_3 pivot_0_1_3
py -3.14 -u -B lab9.py live speed40-1_2_1_3 speed20-1_2_1_3 speed40_2_1_0 speed40_2_1_1 speed40_2_1_2 speed20_2_1_0 speed40_0_1_3 speed20_0_1_3 speed40-2_2_1_3 speed20-2_2_1_3 speed40-3_2_1_3 speed20-3_2_1_3
py -3.14 -u -B lab9.py live start_2_1_3 pressure_2_1_3 fault_2_1_3 blind_2_1_3 flight_2_0_0 pivot_2_0_0 speed40_2_0_0 speed20_2_0_0
py -3.14 -u -B lab9.py proof mix_2_1_3 speed40_2_1_3 speed20_2_1_3 pivot_2_1_3 pressure_2_1_3 fault_2_1_3 blind_2_1_3
py -3.14 -u -B lab9.py live mix_0_1_3_2 mix_2_1_3_2 speed40_2_1_3_2 speed40_2_1_2_4 speed40_2_1_0_4 pressure_2_1_3_2
py -3.14 -u -B lab9.py live long40-1_2_1_3 long20-1_2_1_3 long40-2_2_1_3 long20-2_2_1_3
py -3.14 -u -B lab9.py play mix_2_1_3 speed40_2_1_3 long40_2_1_3 long20_2_1_3
py -3.14 -u -B lab9.py terrain long40_2_1_0 long20_2_1_0
py -3.14 -u -B lab9.py memory speed40_2_1_3 mix_2_1_3
py -3.14 -u -B lab9.py ids speed40_2_1_3_1 mix_2_1_3_1
py -3.14 -u -B lab9.py live speed20_2_1_3_2
~~~

Use dense evaluation for the first short trials and controlled maneuvers. Use sites for long runs and native witnesses. Do not pool captured, validation and timed streams. The optional fourth suffix is a GS capture stride. Real-time historical routes, manual controls, cold-start and long runs use guest deltas. Short paired controls and captures use fixed steps. Timing includes shared render completion and excludes presentation. The observers receive the full terrain, never a mask of the player. The XYZ files contain only terrain.

~~~powershell
py -3.14 -u -B observe9.py live dense mix_2_1_3 mix_0_1_3 pivot_2_1_3 pivot_0_1_3 speed40-1_2_1_3 speed20-1_2_1_3 speed40_0_1_3 speed20_0_1_3 start_2_1_3 pressure_2_1_3 fault_2_1_3 blind_2_1_3 flight_2_0_0 pivot_2_0_0 speed40_2_0_0 speed20_2_0_0
py -3.14 -u -B observe9.py live sites long40-1_2_1_3 long20-1_2_1_3 long40-2_2_1_3 long20-2_2_1_3
py -3.14 -u -B observe9.py proof sites mix_2_1_3 speed40_2_1_3 speed20_2_1_3 pivot_2_1_3 pressure_2_1_3 fault_2_1_3 blind_2_1_3
py -3.14 -u -B review9.py live proof ids compare/live causes/live
py -3.14 -B pose9.py
py -3.14 -B film9.py
py -3.14 -B pixels9.py
~~~

For the entire historical appendix run review9.py final preview fit support compare causes in a disposable copy with all matching observer files, then tables9.py. Keep the corresponding build.json and map.json under each results arm. The shipped report uses the full checkout evidence. The old disc control, earlier maps and emulator dependencies are separate from the playable image. Raw H6.gs files can be regenerated from these commands. On-disk video compression and host elapsed time are outside guest qualification.
