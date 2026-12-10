# Reproduce H2 large maps 7

The [stage 7 draft](https://github.com/PmNz8/tyraX/pull/15) is stacked on [stage 6](https://github.com/PmNz8/tyraX/pull/14) at 83d8509ab017ae2c58ab488380b6d3e5b70f4adb. The analysis ZIP identifies the delivery commit in PACKAGE.json and the Polish report in RAPORT_PL.md. Its MANIFEST.json covers all payloads. Run the following in the extracted large-maps-7 directory on Windows x64, with a new scratch directory. Keep Python assertions enabled. Check each exit code before continuing.

## Play

Open TyraX_H2_duze_mapy_etap7.iso directly in PCSX2 with fast boot. No separate ELF, HostFS or configuration file is needed. Move and strafe with the left stick, look with the right. D-pad up and down move, left and right turn. Triangle toggles flight. R1 rises and L1 descends. Turning off flight returns the eye to walking height. No HUD, sound or props. [Boot evidence](results/dvd/disc/guest.txt) covers frame 900 with the pad connected. Movement is verified by scripted guest inputs. No physical pad session, optical drive or physical PS2 was tested.

## Environment and existing evidence

Used PCSX2 2.8.2, R5900 GCC 15.2.0, MinGW g++ 16.2.0, CPython 3.14.4, NumPy 2.5.5, Pillow 12.3.0, psutil 7.2.2, FFmpeg and ffprobe 8.1.1 with libx264. Each run.json identifies the executable, owner-supplied BIOS, [software GS profile](../large-maps-4/benchmark-profile.ini), settings, disc, program and wall time. Neither BIOS nor emulator is distributed. The absolute paths below are local examples. The 32-bit MinGW runtime is a dependency of the EE compiler. Use the host compiler first for the ISO writer. A complete host replay needs several GB of additional scratch and the previous archived controls.

~~~powershell
$zip = 'F:\CD\PS2_ALT\TyraX_H2_duze_mapy_etap7.zip'
if ((Get-FileHash $zip).Hash -ne ((Get-Content "$zip.sha256") -split '\s+')[0]) { throw 'Archive mismatch' }
$work = 'F:\CD\PS2_ALT\H7Clean'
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
py -3.14 -B release7.py verify $zip
py -3.14 -B restore7.py verify
~~~

For independent analysis in an extracted working copy, leave H7_RESULTS unset. The four reducers below need the supplied traces and observer results. They do not need the ISO, master, PCSX2 or an EE compiler. They rewrite the derived tables in that copy. The MP4 clips and original pre-encode measurements are retained. The intermediate raw RGBA files are reproducible from the two capture routes.

~~~powershell
py -3.14 -B metrics7.py
py -3.14 -B detail7.py
py -3.14 -B evidence7.py
py -3.14 -B memory7.py
~~~

## Sources and builds

[The build index](results/SOURCES.json) maps every executable to its compiler receipt, source commit, content hashes, mode, flags, input, and runs. The source commit for dvd, final, check and heap is d707aeb41fc07c6cb1b5ca1d4e5e5a172b65c803. For sites and visualBase the receipt points at cd8793ed. Use the exact per-build commit for screens. The replay harness is pinned separately in [proof.json](results/replay/proof.json). The original preflight uses [the previous index](../large-maps-6/results/SOURCES.json) for game/time and game/deferred. All new code stays in this experiment.

[restore7.py](restore7.py) recovers each measured translation unit including generated definitions from [source.zip](results/source.zip), checks the SDK, remaps assertion path strings and requires an identical stripped ELF. [Recorded rebuilds](results/rebuilds.json) show the byte comparisons. The package includes the frozen Tyra headers and archive plus the original ISO writer. In a checkout those come from vendor/tyra/engine/inc, stage4/results/game.zip and the pinned Git object. Each target directory below must be absent.

~~~powershell
py -3.14 -B restore7.py dvd "$work\build-dvd"
py -3.14 -B restore7.py final "$work\build-final"
py -3.14 -B restore7.py check "$work\build-check"
py -3.14 -B restore7.py replay "$work\build-replay"
~~~

The main builds use mode 12, scope 3, variant 16179. H7_LOG selects minimal (0), deferred (1), validation (2), ownership census (3) or allocation sites (4). H5_VALIDATE is 1 only for validation. For a new experiment in a Git checkout use an unoccupied build name and a clean source commit. The resulting build.json records the actual inputs. For example, `py -3.14 -B build7.py "$work\experimental" builds localTrial 16179 1 0`. Do not mix a fresh ELF signed by a different path with the measured archive.

## Restore both media

The verified [owner-accessible master](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757) is asset 856443757 of draft release 475565552, tag h2-large-maps-master-1. It is the existing 1,073,872,900-byte raw FP32 file, 16,385 squared, little endian. Use GitHub CLI with repository access if it is absent. Use the existing verified pages directly if available. To regenerate from only the master, point $src to a new directory. The stage 1 encoder also emits pages32.bin and base.f32. Allow at least 8 GB for the master, both encodings and two ISOs.

~~~powershell
if (!(Test-Path "$src\gen\H2-32768.f32")) {
    New-Item -ItemType Directory -Force -Path "$src\gen"
    py -3.14 -B -c "import subprocess,sys; f=open(sys.argv[1],'xb'); subprocess.run(['gh','api','-H','Accept: application/octet-stream','repos/PmNz8/tyraX/releases/assets/856443757'],stdout=f,check=True); f.close()" "$src\gen\H2-32768.f32"
}
if ((Get-FileHash "$src\gen\H2-32768.f32").Hash -ne 'f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30') { throw 'Wrong master' }
if (!(Test-Path "$src\pages64.bin")) {
    Push-Location ../large-maps-1
    try { py -3.14 -B pages.py $src } finally { Pop-Location }
}
if ((Get-FileHash "$src\pages64.bin").Hash -ne '71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23') { throw 'Wrong pages' }
$old = "$work\H6.iso"
$iso = "$work\H7.iso"
py -3.14 -B ../large-maps-6/disc6.py $src "$work\writer6" ../large-maps-6/game/time/H6.elf $old
py -3.14 -B ../large-maps-6/disc6.py $src "$work\writer7" builds/dvd/H6.elf $iso
if ((Get-FileHash $old).Hash -ne 'be359571e98cf44d0cbb83ab0602ab6077aef126306ca9856f9de9572a211708') { throw 'Old disc mismatch' }
if ((Get-FileHash $iso).Hash -ne 'a72f97579cc48d1ed9ecb8dcd85108f683afee25c6305276c481a1005ccbb667') { throw 'New disc mismatch' }
~~~

Keep each JSON receipt next to the corresponding ISO. The [stage 7 receipt](builds/dvd/disc.json) lists all extents. PAGES.BIN begins at sector 1578. Its internal addresses and canonical samples are unchanged. The 66,564-byte base is linked into the executable. No master or prebuilt meshes are loaded at runtime.

## Run the matrix in a fresh directory

The scratch paths and H7_RESULTS must be new to avoid reusing completed trials. Run serially. Each PCSX2 process uses a private data directory. OS page caches were unrestricted. A cold trial starts with an empty guest cache and no pending command. The first disc command directly boots the ISO with HostFS disabled. The other cases use an explicit program and the matching mounted disc. HostFS carries only the scripted configuration and results. The timing recorder defers all frame output until after the last flip.

~~~powershell
$env:H7_RESULTS = "$work\results"
$runs = "$work\runs"
py -3.14 -B run7.py $runs $old control flight-1 traverse-1 flight-2 traverse-2 flight-3 traverse-3 start pressure walk4500 walk3000 fault texture long turns holdout gsFlight
py -3.14 -B run7.py $runs $old controlMin texture long
py -3.14 -B run7.py $runs $old controlHeap long
py -3.14 -B run7.py $runs $old visualBase gsRestore
py -3.14 -B run7.py $runs $iso dvd disc
py -3.14 -B run7.py $runs $iso final flight-1 traverse-1 start fault pressure holdout walk4500 walk3000 texture flight-2 traverse-2 flight-3 traverse-3 gsFlight gsRestore turns
py -3.14 -B run7.py $runs $iso dvd texture turns
py -3.14 -B run7.py $runs $iso check flight-1 pressure fault traverse-1
py -3.14 -B run7.py $runs $iso heap turns
py -3.14 -B run7.py $runs $iso sites turns
py -3.14 -B sites7.py sites turns
py -3.14 -B video7.py $runs
py -3.14 -B audit7.py $src final flight-1 traverse-1 start fault pressure holdout turns
~~~

For the single-flight screens, repeat `run7.py $runs $old ARM flight-1` with the arm names in [AUDIT.md](results/AUDIT.md). The extra diagnostic uses mid turns. The allocation comparisons use allocation and leaseSites, each with flight-1. Decode them with `sites7.py ARM flight-1`. The paired routes are configured in [run7.py](run7.py) and [campaign6.py](../large-maps-6/campaign6.py). A descriptor contains route, triangle ceiling, texture switch, steps, preparation and witness stride. The 21,700-step prefix is part of turns. It is distinct from the separate long control. The aggregate reducers expect all of their input cases. Use `Remove-Item Env:H7_RESULTS` to return to the supplied evidence.

## Optional regeneration of the full host evidence

Use a fresh full checkout of the delivery commit from PACKAGE.json. The small archive omits earlier raw PC campaigns, the private BIOS, ISO images, original float map and large temporary files. In that checkout start from the large-maps-7 directory and the environment above. Keep the historical control results intact. The original preflight checks all 19 stage 6 receipts and three data hashes before launch. The validation dump is a lossless delta against the separately regenerated witness. The new PC and replay scripts write to the checkout's stage 7 results directory, so run those in a disposable copy with a fresh stage 7 results/pc and results/replay destination.

~~~powershell
py -3.14 -B preflight.py $src $old "$work\preflight" "$work\original"
py -3.14 -B ../large-maps-3/build3.py "$work\host"
py -3.14 -B ../large-maps-4/build4.py "$work\host"
py -3.14 -B ../large-maps-4/replay4.py $src "$work\host" ../large-maps-4/results
py -3.14 -B ../large-maps-6/inputs.py $src "$work\host" "$work\input"
if ((Get-FileHash "$work\input\replay.bin").Hash -ne (Get-FileHash ../large-maps-6/ee/replay.bin).Hash) { throw 'Tape mismatch' }
py -3.14 -B replay7.py "$work\host"
g++ -std=c++17 -O3 -DH5_MODE=8 -ffp-contract=off -static -shared ../large-maps-6/reconstruct.cpp -o "$work\host\resolve.dll"
py -3.14 -B quality7.py $src "$work\host" final dense flight-1 start pressure
py -3.14 -B quality7.py $src "$work\host" final sites flight-2 flight-3 traverse-1 traverse-2 traverse-3 fault holdout walk4500 walk3000 turns
py -3.14 -B quality7.py $src "$work\host" check sites flight-1 pressure fault traverse-1
py -3.14 -B pc7.py $src "$work\host" 5122 build
py -3.14 -B pc7.py $src "$work\host" 5122 full
py -3.14 -B pc7.py $src "$work\host" 5122 safety
py -3.14 -B pc7.py $src "$work\host" 5122 film
py -3.14 -B pc7.py $src "$work\host" 5122 report
~~~

Repeat audit7 and quality7 for control and all other cases listed under results/events and results/quality. Use screen instead of dense or sites for the short screens. Recompute the immutable witness before replacing the stage 4 host library with the stage 7 build. The host driver compares each run against the older controls in the full checkout. The build index can be re-created in that checkout using `py -3.14 -B sources7.py $iso`. To create a delivery use `py -3.14 -B release7.py pack NEW.zip REPORT_PL.md PREVIOUS.zip` with a clean commit, its full SHA in the report and the verified original stage 6 ZIP.
