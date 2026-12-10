# Reproduce the stage 5 measurements

## Open the checkpoint

[Draft 13](https://github.com/PmNz8/tyraX/pull/13) is stacked on [draft 12](https://github.com/PmNz8/tyraX/pull/12) at 1dec77473285d1d974e76f77b3c8f1c711bc20a1. The ZIP root contains PACKAGE.json with the exact delivery commit, a complete inventory in MANIFEST.json, the Polish handoff, the stage 5 folder and a small stage 4 launch kit. The package checks every payload once when built. The SHA-256 sidecar covers the entire archive including its manifest. Keep assertions enabled and use a fresh, short work path. Stop on any nonzero exit code.

PowerShell after extraction, starting in large-maps-5. The supplied binaries need PCSX2 and your own configured BIOS. No SDK, DLL, master, Python add-on or separate download is needed just to launch the ELFs.

~~~powershell
$zip = 'F:\CD\PS2_ALT\TyraX_H2_duze_mapy_etap5.zip'
if ((Get-FileHash $zip).Hash -ne ((Get-Content "$zip.sha256") -split '\s+')[0]) { throw 'Archive hash mismatch' }
$head = (Get-Content ../PACKAGE.json -Raw | ConvertFrom-Json).head
$work = 'F:\CD\PS2_ALT\H5Fresh'
New-Item -ItemType Directory -Path $work -ErrorAction Stop
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:TYRAX_PCSX2 = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2\pcsx2-qt.exe'
$env:TYRAX_PCSX2_INI = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2\inis\PCSX2.ini'
py -3.14 -B ../large-maps-4/guest.py results/native/D2-all-time/H5.elf "$work\main"
py -3.14 -B ../large-maps-4/guest.py results/reserve/native/D2-long-time/H5.elf "$work\valley"
~~~

The launcher creates a private profile and waits for H4.done or H4.fail. The check and time variants are separate executables. To run a check use D2-all-check or D2-long-check in a new destination. The uncompressed main validation dump occupies about 267 MB. Use the original H4.elf with --check only for the historical preflight. Existing logs are already checked. For optional archive verification use py -3.14 -B release5.py verify $zip.

The next commands decode the included primary timing log, check it against the check build and regenerate the native tables without the master. They require NumPy. Run table generation in a working copy as it writes under results.

~~~powershell
py -3.14 -B verify5.py $work results/native D2-all-time=D2-all-check
py -3.14 -B report_ee.py
~~~

## Complete source and dependencies

The full checkout is required to regenerate the reference data, run PC observers, rebuild earlier versions or reproduce the historical witness. It includes the unchanged sibling studies, frozen sources, archived TyraX library, headers and C1 data. Start in the extracted folder with the variables above. For an existing checkout, use the receipt commit as the provenance anchor and run subsequent commands from experiments/heightmap-2m/large-maps-5.

~~~powershell
git -c core.autocrlf=false clone --no-checkout --branch codex/h2-large-maps-ee-cost https://github.com/PmNz8/tyraX.git "$work\repo"
git -C "$work\repo" -c core.autocrlf=false switch --detach $head
Set-Location "$work\repo\experiments\heightmap-2m\large-maps-5"
py -3.14 -B ../large-maps-4/collect.py verify results/frozen
~~~

[Source assignments](results/SOURCES.json) bind each run to the actual compiled inputs, build, binary and settings. The unmodified sources in the complete checkout include stage 3 at 6f9f8eefa4d1689ab044e04b931cffdcf0ec8f1e and stage 2 at e2dd961edb8332f6ad96bccfe68a52e39727b347. Tyra headers trace to 34718723955d2e0590358758b1278b694764690b. The links_bounds member of stage4/results/game.zip comes from renderer study c832580a9f3cfa66977aa6e0c0528c6d1ce505aa. The library SHA-256 is 2b192160d8d4a708aa30915cba29da0641a8f9edb935a644a28708de762f8bc0. No new renderer is built.

The host used Windows x64, CPython 3.14.4, NumPy 2.5.5, Pillow 12.3.0, psutil 7.2.2, MinGW g++ 16.2.0 and FFmpeg/ffprobe 8.1.1 with libx264. Adjust installed tool paths as needed. The SDK was PS2DEV v2.0.0 Windows x86 (package SHA-256 bab98ee210c62aa3bd98d9bdda2af3f92a628e6e3d63e4b52f243ae56e3eb4ce) with EE GCC 15.2.0. [Build receipt](results/native/D2-all-time/build.json) records the exact compiler, SDK components, flags, target, header hash and loaded layout. The [run receipt](results/native/D2-all-time/run.json) records PCSX2 2.8.2, binary and BIOS hashes and the exact profile. Software GS, native scale, EE rate and skip zero, PINE off, HostFS on and unlimited emulator launch are fixed. The timing source is EE Count. Neither the SDK, PCSX2 nor BIOS is bundled.

~~~powershell
$src = 'F:\CD\PS2_ALT\LargeMap-1'
$env:PYTHONPATH = "$src\py"
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:PS2SDK = "$env:PS2DEV\ps2sdk"
$env:TYRAX_EE_RUNTIME = 'F:\CD\PS2_ALT\tyraX\.tyrax-tools\msys64\mingw32\bin'
$env:PATH = "$env:PS2DEV\ee\bin;F:\CD\PS2_ALT\.tyrax-tools\mingw64\bin;$env:PATH;$env:TYRAX_EE_RUNTIME"
~~~

The local $src\py directory is an optional dependency installation. On another host install the pinned packages in the chosen environment or a fresh target and point PYTHONPATH to that target. The 32-bit MinGW runtime is required by the EE tools. Keep the 64-bit host compiler first for PC builds.

## Source media and host coverage

Use the original large-maps-1 files when available. Otherwise choose a new empty $src and obtain the master from the stage 1 archive or the [owner-accessible draft release](https://github.com/PmNz8/tyraX/releases/tag/untagged-0b3eec90c123d42a8773), [asset 856443757](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757). Repository release access is required. H2-32768.f32 contains 16,385² little-endian binary32 values and is 1,073,872,900 bytes. The external base.f32, pages64.bin and pages32.bin are deterministic products. [Input sizes and hashes](results/SOURCES.json) also appear in both replay indices. Keep pages.json beside those files. Allow several GB for pages, trace caches, validation and build output.

~~~powershell
if (!(Test-Path "$src\gen\H2-32768.f32")) {
    gh release download h2-large-maps-master-1 -R PmNz8/tyraX --pattern 'H2-32768.f32' -D "$src\gen"
}
if ((Get-FileHash "$src\gen\H2-32768.f32").Hash -ne 'f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30') { throw 'Wrong master' }
if (!(Test-Path "$src\pages64.bin")) {
    Push-Location ../large-maps-1
    try { py -3.14 -B pages.py $src } finally { Pop-Location }
}
if (!(Test-Path "$src\pages.json")) { Copy-Item ../large-maps-1/data/pages.json "$src\pages.json" }
py -3.14 -B ../large-maps-3/build3.py "$work\host"
py -3.14 -B ../large-maps-4/build4.py "$work\host"
py -3.14 -B ../large-maps-4/replay4.py $src "$work\host" ../large-maps-4/results
py -3.14 -B pc5.py $src "$work\host" "$work\pc" build
py -3.14 -B pc5.py $src "$work\host" "$work\pc" full
py -3.14 -B pc5.py $src "$work\host" "$work\pc" safety
py -3.14 -B pc5.py $src "$work\host" "$work\pc" film
py -3.14 -B report_pc.py
~~~

Building D2 replaces only the scratch host/c1 DLL after the historical controls. Do not mix scratch outputs from different builds. The full command constructs any missing atlas files. The driver compares each new trace against frozen C1. The report script compares the supplied results/pc against the frozen sibling and rewrites the host tables. For a fresh reduction use a disposable source copy with the new results/pc in that location.

## Native reconstruction

Rebuilding D2 from the two included replays needs the checkout and toolchain, without the master. Each native.py invocation makes a new ELF and launches a private guest. A pre-existing build directory in the output is rejected. For the main checks below, generate the witness first if you need all vertex comparisons. The encoder reads the master and writes to scratch. Its small replay must match the shipped bytes. Witness files can always be regenerated and are omitted from the ZIP.

~~~powershell
g++ -std=c++17 -O3 -DH5_MODE=8 -Wall -Wextra -ffp-contract=off -static numbertest.cpp -o "$work\numbers.exe"
& "$work\numbers.exe"
py -3.14 -B tape.py $src $work "$work\input"
if ((Get-FileHash "$work\input\replay.bin").Hash -ne (Get-FileHash ee/replay.bin).Hash) { throw 'Input mismatch' }
py -3.14 -B verify5.py $work results/native D2-all-check D2-all-time=D2-all-check
py -3.14 -B native.py $work "$work\run" D2-all-check
py -3.14 -B verify5.py $work "$work\run" D2-all-check
py -3.14 -B native.py $work "$work\run" D2-all-time
py -3.14 -B verify5.py $work "$work\run" D2-all-time=D2-all-check
py -3.14 -B reserve5.py $src "$work\extra" "$work\valley-input" capture
py -3.14 -B reserve5.py $src "$work\extra" results/reserve verify
py -3.14 -B reserve5.py $src "$work\extra" "$work\valley-input" run
~~~

The original valley encoder was committed at dc30e7a0. Its first reader needed the plan copied to its private directory. The delivery driver includes this fix and supports collecting an existing completed run. The encoder provenance field changes with the script hash, while the input bytes and witness digest must agree.

## Earlier experiments

Use the commit assigned in [SOURCES.json](results/SOURCES.json) for each build. Use a separate source copy at that revision, the same SDK and a fresh output. The code at delivery includes the final collector. Use it with the original raw logs and main witness, without launching earlier experiments again.

~~~powershell
py -3.14 -B verify5.py $work results/native C-short-check C-short-time=C-short-check M-screen-time=C-short-check L-short-time=C-short-check
py -3.14 -B verify5.py $work results/native V-screen-check V-screen-time=V-screen-check R-screen-check R-screen-time=R-screen-check P-screen-check P-screen-time=P-screen-check
py -3.14 -B verify5.py $work results/native D1-screen-check D1-screen-time=D1-screen-check D1-short-check D1-short-time=D1-short-check Float-screen-check Float-screen-time=Float-screen-check Float-short-check Float-short-time=Float-short-check D2-screen-check D2-screen-time=D2-screen-check
~~~

For an exact rebuild use the folder name as the final argument to native.py at the listed revision. Runtime names are C, M, L, V, R, P, D1, Float and D2. Screen is the 21-step subset, short the 53-step set, all the main campaign and long the isolated replacement. Rejected-rounding used D2-all-check at e22d7f27 and intentionally has H4.fail. Do not treat it as completed. The old audit record contains the failed position and grids. To reconstruct the static evidence after rebuilding every timing variant, run audit5.py with the scratch root holding the early build directories, the one holding final D2-all-time and the matching results/native folder. The script verifies object hashes before extraction.

To package a clean source revision use py -3.14 -B release5.py pack <new-zip-path> <Polish-handoff-path>. The script includes the tracked stage, launcher, configuration, original ELF and input, selected legacy records and licenses. No user profile, large source map, private BIOS or temporary validation dump is shipped.
