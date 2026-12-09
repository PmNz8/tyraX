# Reproduce H2 large maps 4

The [stage 4 draft](https://github.com/PmNz8/tyraX/pull/12) is stacked on [B1 and F1 at 6f9f8eefa4d1689ab044e04b931cffdcf0ec8f1e](https://github.com/PmNz8/tyraX/tree/6f9f8eefa4d1689ab044e04b931cffdcf0ec8f1e/experiments/heightmap-2m/large-maps-3). The [geometry source](https://github.com/PmNz8/tyraX/tree/e2dd961edb8332f6ad96bccfe68a52e39727b347/experiments/heightmap-2m/large-maps-2) is unchanged. The stage 3 delivery was 44,417,677 bytes, SHA-256 72d3bf2a0a35d9d0c6b9b4b2099ed073e7f52c375b8958263bb34fe82cb9aba8. Its package, manifest and controls were checked before the campaign. [Input controls](results/input-controls.txt) and [independent build](results/independent.txt) record both checks.

Extract the whole ZIP to a short new path. PACKAGE.json in its root identifies the exact commit, source URL and manifest hash. Keep all sibling directories. Earlier studies are subsets with selected controls and source dependencies. Their historical links may require the full repositories above. The archive includes the exact renderer headers, library and licenses in large-maps-4/kit. A full checkout obtains them from vendor/tyra and the existing stage4/results/game.zip instead. No engine install or manual transfer from a temporary build is needed.

## Check the sealed evidence

Start PowerShell in large-maps-4, or experiments/heightmap-2m/large-maps-4 in the checkout. Verify the archive sidecar before extraction if available. Use a fresh absolute work path outside all source folders. Use LF source files as recorded. Keep Python assertions enabled. Check the return code of every command before proceeding.

~~~powershell
$zip = 'F:\CD\PS2_ALT\TyraX_H2_duze_mapy_etap4.zip'
if (Test-Path "$zip.sha256") {
    $expected = ((Get-Content -LiteralPath "$zip.sha256") -split '\s+')[0]
    if ((Get-FileHash -LiteralPath $zip).Hash -ne $expected) { throw 'Archive hash mismatch' }
}
$src = 'F:\CD\PS2_ALT\LargeMap-1'
$work = 'F:\CD\PS2_ALT\L4Fresh'
$out = "$work\evidence"
New-Item -ItemType Directory -Path $work -ErrorAction Stop
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = "$src\py"
$env:PATH = "F:\CD\PS2_ALT\.tyrax-tools\mingw64\bin;$env:PATH"
py -3.14 -B shipping.py verify
~~~

Verification of the manifest needs only Python's standard library. The collector also needs NumPy. Original host versions are Windows x64, CPython 3.14.4, NumPy 2.5.5, Pillow 12.3.0, psutil 7.2.2, MinGW g++ 16.2.0 and FFmpeg/ffprobe 8.1.1 with libx264. [MANIFEST.json](MANIFEST.json) includes the observed host strings and SHA-256 values. The recorded workstation has the packages under $src\py. For another installation use the optional first two commands below.

~~~powershell
# Optional for a fresh environment only
$env:PYTHONPATH = "$work\py"
py -3.14 -m pip install --target "$work\py" numpy==2.5.5 Pillow==12.3.0 psutil==7.2.2
# No master, compiler, emulator or SDK needed here
py -3.14 -B collect.py verify results/ee/preflight
py -3.14 -B collect.py verify results/ee
~~~

Expect 165 and 825 rows respectively, 165 witnesses each, with recovered SHA-256 5823d71c4d035771c9ff8dcf7fa977f1536f6428b6855efff96b3142aecfc23d. The separate preflight preceded the full measurement. Each result contains the raw binary, completion record, compressed check delta, effective settings, filtered console text and decoded rows. The [native method](EE_METHOD.md) specifies units, layout, tolerances, work, clock calibration, memory and exclusions. B1S is diagnostic and intentionally exceeds the grid tolerance.

To regenerate just the tables from the supplied observations, copy the evidence first. This also keeps the sealed files intact.

~~~powershell
Copy-Item -LiteralPath results -Destination "$work\reduction" -Recurse
py -3.14 -B summarize.py "$work\reduction"
py -3.14 -B times.py "$work\reduction"
~~~

## Recover the external media for host simulation

Reuse the four verified inputs and pages.json in $src when available. Otherwise point $src to a new empty directory. Obtain gen/H2-32768.f32 from the first study archive or the [owner-accessible draft release](https://github.com/PmNz8/tyraX/releases/tag/untagged-0b3eec90c123d42a8773), [asset 856443757](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757). Repository access is required for the release. The master has 16,385² little-endian FP32 heights with rows +Z, columns +X, starting at (−16384, −16384) m in 2 m steps. It occupies 1,073,872,900 bytes. Page encoding reads this exact master. Reserve about 8 GB including observer caches. The [input hashes](results/input-controls.txt), [page directory](../large-maps-1/data/pages.json) and [guest extraction index](ee/replay.json.gz) pin the large files and every selected page.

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
py -3.14 -B ../large-maps-3/build3.py $work
py -3.14 -B build4.py $work
Push-Location ../large-maps-2
try { py -3.14 -B replay.py $src "$work\control" results } finally { Pop-Location }
py -3.14 -B ../large-maps-3/replay3.py $src $work ../large-maps-3/results
py -3.14 -B replay4.py $src $work results
~~~

These short runs verify six historical controls and three native decision streams, six stage 3 slices, the large media, the base and 100 extracted payloads, then nine stage 4 slices and the guest witnesses. No old atlas is required. The original complete stage 3 tree additionally supports running delivery.py verify from there. The reduced archive is covered by shipping.py instead.

## Full campaign if needed

The [host protocol](METHOD.md) describes the comparisons. The full command builds missing reference views, then runs six workers. The original pilots preceded qualification using the same stage 3 reference atlas. A fresh recreation can run the pilot command after atlas creation because the decision and seed are already fixed. Never share raw outputs across changed sources. The performance task runs alone, after all workers have exited and before launching PCSX2.

~~~powershell
py -3.14 -B campaign.py $src $work $out
py -3.14 -B pilot.py $src $work $out
py -3.14 -B views.py $src $work $out
py -3.14 -B safety.py $src $work $out
py -3.14 -B minimum.py $src $work $out
py -3.14 -B bands4.py $src $work $out
py -3.14 -B timing4.py $src $work $out
py -3.14 -B summarize.py $out
~~~

Use a fresh destination for a single case once the atlas exists, for example the following C1 run.

~~~powershell
py -3.14 -B campaign.py $src $work "$work\one" one C1 exchange
~~~

To pair a new PC timing run with the recorded guest, copy results/ee to $out\ee and run times.py $out. To measure a fresh guest instead, use the next section and leave $out\ee empty. The tables generated by times.py are specifically labeled for emulator results.

## Native build and PCSX2

The measured [H4.elf](ee/H4.elf) already contains the input. Its SHA-256 is b34887dc436c463eb202a3814a9b72e8362da864e29b658448782e1a01b21e8e. Use this file directly to repeat the run. The separate replay and witness files support verification and rebuilding. A rebuild from an independent path produced a different ELF hash and length, but an identical 41,675,532-byte check stream. Verify the fresh file against its own build receipt and the ordered witness. Avoid comparing timing across unrecorded builds.

Windows paths below are the observed installation. Adjust them for an equivalent installation. Use PS2DEV v2.0.0 Windows x86, EE GCC 15.2.0 and its 32-bit MinGW runtime DLL directory, plus PCSX2 2.8.2 with an existing legally obtained BIOS selected in the indicated INI. The [build receipt](ee/build.json) records compiler, SDK and library hashes, flags, target, symbols and sections. The [audit](ee/audit.json) records generated helper calls and frames. No downloaded BIOS, global configuration change or memory card is required. The runner reads the BIOS selection and copies the local BIOS to the private run directory. Keep that directory private.

~~~powershell
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:PS2SDK = "$env:PS2DEV\ps2sdk"
$env:TYRAX_EE_RUNTIME = 'F:\CD\PS2_ALT\tyraX\.tyrax-tools\msys64\mingw32\bin'
$env:TYRAX_PCSX2 = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2\pcsx2-qt.exe'
$env:TYRAX_PCSX2_INI = 'F:\CD\PS2_ALT\.tyrax-tools\PCSX2\inis\PCSX2.ini'
$env:PATH = "$env:PS2DEV\ee\bin;$env:PATH;$env:TYRAX_EE_RUNTIME"
~~~

**Optional rebuild only.** Use a disposable second extraction and change to its large-maps-4 directory first. Fixture regeneration rewrites the three input files under ee. It requires the media and host build above. Skip it to build from the supplied data. The build and audit update ee/H4.elf, ee/build.json and ee/audit.json in this second copy. The intermediate map, symbols, stack reports and disassembly are under $work\ee.

~~~powershell
# Optional regeneration of fixture data
py -3.14 -B fixtures.py $src $work .
# Build from ee/replay.bin
py -3.14 -B ee_build.py $work
py -3.14 -B audit_ee.py $work
~~~

Run the preflight first. Proceed to the longer run only after its successful comparison. The first four commands also work without any PC simulation, SDK or full map when using the supplied ELF. Use a new destination on every launch. The runner starts a private PCSX2 runtime with the [profile](benchmark-profile.ini), host filesystem, software GS and unmodified EE speed. It waits for H4.done, checks for H4.fail and closes only its own instance. A measured run includes preflight, warm-up and three repeats. The last reduction requires the host timing file.

~~~powershell
py -3.14 -B guest.py ee/H4.elf "$work\check" --check
py -3.14 -B collect.py emulator "$work\check\elf" "$work\check-summary"
if ($LASTEXITCODE -ne 0) { throw 'Preflight failed' }
py -3.14 -B guest.py ee/H4.elf "$work\measured"
py -3.14 -B collect.py emulator "$work\measured\elf" "$out\ee"
py -3.14 -B collect.py verify "$out\ee"
if (Test-Path "$out\host.json.gz") { py -3.14 -B times.py $out }
~~~

## Physical PS2 handoff

**No physical EE was available. This procedure remains untested on a console.** Use a PS2 running PS2Link with a reachable host filesystem, a 480p-compatible display and the SDK ps2client. Set PS2_HOST to the console address on the private development network. Keep the host directory writable and allow at least 50 MB per run. The ELF opens host:H4.bin, host:H4.check and host:H4.done relative to this directory. The test marker limits execution to the initial check. No DVD image or external heightmap is required.

~~~powershell
if (!$env:PS2_HOST) { throw 'Set PS2_HOST to the PS2Link address first' }
$client = "$env:PS2DEV\bin\ps2client.exe"
$check = "$work\console-check"
New-Item -ItemType Directory -Path $check -ErrorAction Stop
Copy-Item ee/H4.elf "$check\H4.elf"
New-Item -ItemType File -Path "$check\H4.test"
Push-Location $check
try { & $client -h $env:PS2_HOST execee host:H4.elf } finally { Pop-Location }
py -3.14 -B collect.py console $check "$work\console-verified"
~~~

Keep the host service available through completion. The guest sleeps after writing the marker. If the client stays open, end it only after H4.done has 48 bytes and all three outputs have closed. Return to large-maps-4 to run the collector. Keep all raw files on failure or any new discrepancy. Verify the hardware clock ratio and preflight before continuing. Restart PS2Link and run a second time without H4.test in a new directory.

~~~powershell
$run = "$work\console-full"
New-Item -ItemType Directory -Path $run -ErrorAction Stop
Copy-Item ee/H4.elf "$run\H4.elf"
Push-Location $run
try { & $client -h $env:PS2_HOST execee host:H4.elf } finally { Pop-Location }
py -3.14 -B collect.py console $run "$work\console-results"
py -3.14 -B collect.py verify "$work\console-results"
~~~

The collector stores emulated=false in measure.json.gz and distinct per-arm, per-case distributions under cases. Preserve the console revision, video mode, transfer path and exact ELF hash beside them. Use the actual clock calibration and [format notes](EE_METHOD.md) before interpreting the console results. Store these separately from results/ee. The current model gives no physical 10 ms claim.

## Repackage the reference

From a clean full checkout at the receipt commit, choose an unused output name. The manifest covers every included dependency and the exact virtual kit. Packaging writes a root receipt, checks every member, and writes a sibling SHA-256 text file. It excludes large images, prior ZIPs, DLL caches, installed SDK, emulator and BIOS.

~~~powershell
py -3.14 -B shipping.py verify
py -3.14 -B shipping.py pack "$work\TyraX_H2_duze_mapy_etap4.zip"
~~~
