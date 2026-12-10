# Resume H2 stage 8

Use the exact delivery commit recorded in the analysis archive's PACKAGE.json and the Polish report. The draft is [PR 16](https://github.com/PmNz8/tyraX/pull/16), stacked on [PR 15](https://github.com/PmNz8/tyraX/pull/15). Neither should be merged as part of this test. The complete checkout holds measured ELFs, native traces, observers, PC comparisons and the two stage 8 movies. The small archive retains the report, verified DVD program, build receipts, source snapshots, core traces, tables, scripts, exact Tyra kit and ISO writer. It omits the large map, disc, other ELFs, films, witness dumps, some repeated and diagnostic data and old controls. Use the full checkout for a complete run. The BIOS and emulator belong to the operator.

## Verify the handoff

The reference handoff is 08ed62ad19d69a12492492a25f25d3cf4cf60702. Stage 7 runtime sources are d707aeb41fc07c6cb1b5ca1d4e5e5a172b65c803. Stage 8 minimal, timed, validation and census binaries are pinned separately in [SOURCES.json](results/SOURCES.json). The selected runtime uses mode 12, scope 3, H7_VARIANT 16179, H8_OPT 15 and H8_POLICY 4. Logger values 0, 1, 2 and 3 select dvd, final, check and heap. Only check enables H5_VALIDATE. The immutable untextured replay retains 5122 and local geometry bits 11. The compiler, target, includes, library hashes, source preamble, paths, linker flags and exact input bytes are in the receipts and [source archive](results/source.zip). [Rebuilds](results/rebuilds.json) records every matching stripped file.

Use Windows x64, CPython 3.14.4, NumPy 2.5.5, Pillow 12.3, psutil 7.2.2, MinGW g++ 16.2.0, PS2DEV R5900 GCC 15.2.0, PCSX2 2.8.2, FFmpeg and ffprobe 8.1.1. Run in large-maps-8 with Python assertions enabled. Adjust paths to local installations. Keep the 32-bit EE support DLL path after native MinGW. Check return codes and use new scratch paths. No dependency update is required.

~~~powershell
$work = 'F:\CD\PS2_ALT\Stage8Clean'
$src = 'F:\CD\PS2_ALT\LargeMap-1'
$zip = 'F:\CD\PS2_ALT\TyraX_H2_duze_mapy_etap8_ANALIZA.zip'
New-Item -ItemType Directory -Path $work -ErrorAction Stop
$env:TYRAX_PCSX2 = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2\pcsx2-qt.exe'
$env:TYRAX_PCSX2_INI = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2\inis\PCSX2.ini'
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:PS2SDK = "$env:PS2DEV\ps2sdk"
$env:TYRAX_EE_RUNTIME = 'F:\CD\PS2_ALT\tyraX\.tyrax-tools\msys64\mingw32\bin'
$env:PATH = "$env:PS2DEV\ee\bin;F:\CD\PS2_ALT\.tyrax-tools\mingw64\bin;$env:PATH;$env:TYRAX_EE_RUNTIME"
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:H2SRC = $src
if ((Get-FileHash $zip).Hash -ne ((Get-Content "$zip.sha256") -split '\s+')[0]) { throw 'Archive hash' }
py -3.14 -B release8.py verify $zip
py -3.14 -B restore8.py verify --analysis
py -3.14 -B restore8.py dvd "$work\recovered-dvd" --analysis
~~~

In the complete checkout omit `--analysis` to require all measured files. To reproduce any of the 18 guests, replace dvd with the key in the source map and specify a fresh directory. The macro-prefix maps restore the original compiler strings. In a checkout, the frozen engine comes from the vendor includes and stage4/results/game.zip. The ISO writer comes from Git object 916efa70f482d380598ce5ebaf5dd5c67435b15a. The analysis ZIP carries these dependencies offline.

## Recreate the media

Reuse verified pages if available. The [owner-accessible master](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757) is asset 856443757 of draft release 475565552, tag h2-large-maps-master-1. It is the original 16,385² little-endian FP32 data, 1,073,872,900 bytes. If pages are missing, use the existing encoder in a new directory. No terrain generation is involved. Keep at least 8 GB available for the source, both encodings and media, plus space for validation and private emulator copies.

~~~powershell
if (!(Test-Path "$src\pages64.bin")) {
    if (!(Test-Path "$src\gen\H2-32768.f32")) {
        New-Item -ItemType Directory -Force -Path "$src\gen"
        py -3.14 -B -c "import subprocess,sys; f=open(sys.argv[1],'xb'); subprocess.run(['gh','api','-H','Accept: application/octet-stream','repos/PmNz8/tyraX/releases/assets/856443757'],stdout=f,check=True); f.close()" "$src\gen\H2-32768.f32"
    }
    if ((Get-FileHash "$src\gen\H2-32768.f32").Hash -ne 'f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30') { throw 'Wrong master' }
    py -3.14 -B ../large-maps-1/pages.py $src
}
if ((Get-FileHash "$src\pages64.bin").Hash -ne '71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23') { throw 'Wrong pages' }
$iso = "$work\stage8.iso"
py -3.14 -B ../large-maps-6/disc6.py $src "$work\writer" builds/dvd/H6.elf $iso
if ((Get-FileHash $iso).Hash -ne '6e2758298e10452963d3fb319ca66a0574d0b8b584ec64958c6dc2b8fb2f2e4b') { throw 'Disc hash' }
py -3.14 -B rerun8.py "$work\trials" $iso dvd disc
py -3.14 -B rerun8.py "$work\trials" $iso final flight-1 speed20-1 speed40-1 speed76-1 speed120-1 pivot
~~~

The first launch must show disc boot without an external ELF and HostFS disabled through frame 900. With a controller, move and look with the sticks, toggle flight with Triangle, change height with R1/L1. Other runs supply a configuration and collect outputs via HostFS. All heights beyond the resident base come from PAGES.BIN. H6.cfg records route, cap, texture, watchdog updates, preparation and witness stride. The actual frame count is in H6.bin. Use the untouched private software GS settings. One PCSX2 instance at a time. Host seconds include loading and delayed dumps. The recorder lives only in the timing and witness executables. Capture and witness runs have extra work and their guest-clock paths may differ.

## Reproduce the comparisons

Use the complete checkout and the older [stage 7 procedure](../large-maps-7/RESUME.md) to create the stage 6 and 7 ISOs and the older controls. Run the exact stage 7 dvd disc, final flight-1 through flight-3 and traverse-1 through traverse-3 on the stage 7 ISO. Run control flight-1 through flight-3 on stage 6 media. The additional pin/final/holdout is a byte copy of the archived stage 7 diagonal trace, reassessed densely. The fresh controls are in results/pin. The new reference and screens use stage 7 media. The selected timed, validation, minimal and census builds use stage 8 media.

Use rerun8.py with the matching arm and case names from results/SOURCES.json. Each spatial command uses a new guest cache. Keep the primary and follow-up attempts separate. Use the original GS sequences gsFlight and gsRestore for both generations. Keep the raw H6.gs until video8.py has compared them. For the frozen builds run `py -3.14 -B freeze8.py run "$work\tape" $iso7 fixed longer row blend parent combined counters` in a disposable full copy. The input is the base followed by cuts.bin, regenerated by freeze8.py make. The two sides of the comparison receive the same forced DVD installation boundaries. Frozen delivery costs are outside the measured geometry brackets. A fresh experimental guest can be built with `py -3.14 -B build8.py "$work\build" builds trial 15 4 1 0 0` from a committed source revision. The last five arguments select optimization, policy, recorder, validation and tape.

Run these reducers on a working copy of the full results. Re-analysis writes derived output in that copy. See base8.py for all route numbers and quality events. The original source tables include the PC compiler and all inputs. Recreating the complete historical PC matrix also needs the older results in Git. For fresh PC or EE validation start with empty stage 8 results/pc and results/replay destinations in a disposable copy. The historical witness must be generated before replacing its host DLL. Commands below use the same host environment as stage 7.

~~~powershell
py -3.14 -B ../large-maps-3/build3.py "$work\host"
py -3.14 -B ../large-maps-4/build4.py "$work\host"
py -3.14 -B ../large-maps-4/replay4.py $src "$work\host" ../large-maps-4/results
py -3.14 -B ../large-maps-6/inputs.py $src "$work\host" "$work\input"
py -3.14 -B replay8.py "$work\host"
g++ -std=c++17 -O3 -DH5_MODE=8 -ffp-contract=off -static -shared ../large-maps-6/reconstruct.cpp -o "$work\host\resolve.dll"
py -3.14 -B pc8.py $src "$work\host" 5122 build
py -3.14 -B pc8.py $src "$work\host" 5122 full
py -3.14 -B pc8.py $src "$work\host" 5122 safety
py -3.14 -B pc8.py $src "$work\host" 5122 film
py -3.14 -B pc8.py $src "$work\host" 5122 report
py -3.14 -B coverage8.py $src "$work\host" build
py -3.14 -B coverage8.py $src "$work\host" final turns flight-1 traverse-1
py -3.14 -B base8.py quality $src "$work\host" final dense flight-1 speed20-1 speed40-1 speed76-1 speed120-1 blind pivot
py -3.14 -B base8.py quality $src "$work\host" check sites flight-1 pressure
py -3.14 -B baseline8.py
py -3.14 -B freeze8.py report fixed longer row blend parent combined counters
py -3.14 -B audit8.py pin/control pin/final reference final check
py -3.14 -B detail8.py
py -3.14 -B paths8.py $src "$work\host"
py -3.14 -B bracket8.py $src "$work\host"
py -3.14 -B timing8.py screen timing memory
py -3.14 -B evidence8.py
py -3.14 -B video8.py "$work\prior-runs" "$work\trials\runs"
py -3.14 -B sources8.py $iso
~~~

Repeat coverage8.py with each recorded group in results/coverage.json. Use dense for full sequences and sites for checkpoints and native witnesses as marked in results/quality.json. A fresh analysis should use fresh derived directories because the audit reuses completed cases. Keep the large-map host data and source identities distinct from the version of the game. The two PNG comparisons show uncompressed side-by-side GS output, stage 7 left and stage 8 right, sampled at logical steps 398 and 244. The evaluation is confined to PCSX2 and the independent host checks. No physical console or drive qualification.

The packer is `py -3.14 -B release8.py pack NEW.zip REPORT_PL.md PREVIOUS.zip`. Use a clean stage 8 commit, the full commit hash inside the report, and the original full stage 7 ZIP with SHA-256 5549dad0827513877195b2ffbe837bcb0bffcfed1841c738321350b3eb655a67. The archive index covers all included payloads. An omitted trace can be fetched by path from the delivery commit in PACKAGE.json and checked against the run hashes.
