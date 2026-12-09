# Terrain DVD · Stage 6

The pilot tests whether the time available to streaming changes the legacy reversal and attributes S5 `endFrame` on two routes. All changes live here. The original overlays, editor, game, assets and renderer sources remain unchanged.

[Findings](report.md) · [Measurements and limitations](details.md) · [Timing contract](protocol.md) · [Per-boot IDs](results/summary.json) · [Evidence ZIP](results/measurements.zip) · [SHA-256](results/SHA256SUMS)

## Reproduce from a clean checkout

Clone `codex/quadtree-stage6-timing-endframe` with `git -c core.autocrlf=false clone --config core.autocrlf=false --branch codex/quadtree-stage6-timing-endframe https://github.com/PmNz8/tyraX.git`. Keep this directory beside `terrain-dvd` and `terrain-dvd-stage5`. Run PowerShell from the repository root. Choose new work directories outside the checkout. The defaults below show the tools on the measurement machine. Adjust their locations for your installation.

Follow the [Stage 4 Windows prerequisites](../terrain-dvd/stage4/PORTABLE.md). Use Python 3.11+ with NumPy and Pillow, an x64 C++20 MinGW compiler, PS2DEV v2.0.0, the 32-bit EE runtime DLLs and PCSX2 2.8.2 configured with your own console BIOS. Install the SDK and BIOS locally. The runner verifies the 137 committed inputs and rebuilds the exact Stage 5 controls without a running editor or map generation.

```powershell
$python = "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe"
$env:CXX = "F:\CD\PS2_TEST\.tyrax-tools\mingw64\bin\g++.exe"
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:TYRAX_EE_RUNTIME = "F:\CD\PS2_TEST\tyraX\.tyrax-tools\msys64\mingw32\bin"
$env:TYRAX_PCSX2 = "F:\CD\PS2_TEST\.tyrax-tools\PCSX2\pcsx2-qt.exe"
$env:TYRAX_PCSX2_INI = "F:\CD\PS2_TEST\.tyrax-tools\PCSX2\inis\PCSX2.ini"
$env:ZSTD_DLL = "C:\Program Files\Git\mingw64\bin\libzstd.dll"
$s6 = ".\experiments\terrain-dvd-stage6"
$s5 = ".\experiments\terrain-dvd-stage5"
$work = "F:\CD\PS2_TEST\stage6-runs"
$fresh = "F:\CD\PS2_TEST\stage6-reproduction"
```

For the single clean reproduction used in this delivery, run just these three commands.

```powershell
& $python -B "$s6\run.py" --work $fresh --test B1 --fields 3 --probes --route legacy
& $python -B "$s6\read6.py" $fresh
& $python -B "$s6\endframe.py" $fresh
```

The result is in `runs\B1-3-S5-legacy-probe-1\legacy\decoded\components.json` under `$fresh`. The measured library, stripped ELF and ISO matched byte for byte. Startup and optical timing may vary. Each new boot ID gets an isolated disc and emulator profile. Reusing an ID verifies and resumes a completed run. Use `--boot 2` for an independent boot and `--build-only` to stop at the ELF.

## Recorded run order

Run the emulator serially. The first A1 trial failed at pose 1204 in S2b64. That is why the three-field fallback appears below. A2 always uses one interval. The light control measures observer cost. Only the probe builds need the additional renderer compilation.

```powershell
& $python -B "$s6\run.py" --work $work --test A1 --fields 2 --arm S2b64 S4 S5
& $python -B "$s6\run.py" --work $work --test A1 --fields 3 --arm S2b64 S4 S5
& $python -B "$s6\run.py" --work $work --test A2 --arm S4 S5
& $python -B "$s6\run.py" --work $work --test B1 --fields 3 --route legacy restart
& $python -B "$s6\run.py" --work $work --test B1 --fields 3 --route legacy restart --probes
& $python -B "$s6\run.py" --work $work --test B2 --fields 3 --route legacy restart --probes
& $python -B "$s6\run.py" --work $work --test B1 --fields 3 --light
& $python -B "$s6\read6.py" $work
$captures = Get-ChildItem -Path "$work\runs\A*\legacy" -Directory | Select-Object -ExpandProperty FullName
& $python -B "$s5\depth.py" $work @captures --cxx $env:CXX
& $python -B "$s6\spatial.py" $work
& $python -B "$s6\endframe.py" $work
& $python -B "$s6\publish.py" $work $fresh "$work\publication"
```

`publish.py` verifies the specific pilot matrix and the successful three-interval comparison, then writes an empty destination. It requires the complete work trees including their locally built ISOs. It creates a new evidence package, independent of the checked-in one. The final package contains results for 15 primary boots and one clean reproduction. It excludes a pre-scene bring-up failure, unused builds and emulator installation files.

## Evidence layout

The archive has `primary` and `fresh` roots. Each contains per-build manifests and `runs/<test>-<intervals>-<arm>-<route>-<detail>-<boot>`. In the actual linker command `-L` selects the directory of the recorded `libtyra.a` and `-ltyra` consumes it. The field `stock_library_sha256` in the reused builder is the selected archive's hash. Check it against `identity.json`. `library.json` records the actual probe object commands, baseline matches and replacement hashes. The compiler's macro prefix mapping reproduces the original packet2 assertion strings. That path is a literal embedded in the control objects and need not exist.

| File under the route directory | Meaning |
| --- | --- |
| `guest/run.json` and `guest/payload.bin` | ISO, embedded entry, emulator command, optical evidence and original single PINE transfer |
| `STAGE2.CFG`, `QTEST.CFG` and `invocation.json` | Exact disc options and boot invocation. The rich flag encodes intervals plus 10 for B1 or 20 for B2. |
| `decoded/startup.json` and `timeline.csv.gz` | Initial slots, page state, 12 vblank samples, pose bits, waits, generations, transfer and flip association, QDR1 and planner counters |
| `decoded/events.csv.gz` and `stream/derived` | Timestamped transactions, generations, physical reads, topology and submission audit. Event 60 is labeled to distinguish admission from S2b's older variant diagnostics. |
| `decoded/legacy.json`, `legacy-1188.png`, `depth.png` | Actual pose, cut and draw masks, RGB readback and native / submitted / coverage comparison |
| `spatial/episodes.csv.gz` and `progress.json` | Independent demands, births, service, expiration, active needs, linked donor gains and focus-node history |
| `decoded/keys.csv.gz`, `commands.csv.gz`, `cache.csv.gz`, `spans.csv.gz` | Draw versions, command and bank IDs, cache changes and raw nested / exclusive ticks. Detailed renderer data exists only for B probes. |
| `decoded/components.json` | Twelve-frame renderer breakdown, identity checks and warm medians |

`read6.py` verifies the original transfer, separates its QDR1 prefix and runs the existing audit. The older analyzer's intermediate `loop` console output includes pacing. Use `decoded/timing.json` for work and actual period. The image is the final completed real target, including the capture synchronization. The other presentation timestamps mark the last flip of the iteration. Cache type 1 is BBox, 2 Baked and 3 retained. Event actions 1–6 mean insertion, key change, TTL expiry, eviction, hit and refresh. Only the narrow observation window records hits. Off-window changes provide the lifetime history.

## Verify the checked-in package

```powershell
$results = Join-Path $s6 "results"
foreach ($line in Get-Content -LiteralPath (Join-Path $results "SHA256SUMS")) {
    $expected, $file = $line -split "  ", 2
    $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $results $file)).Hash
    if ($actual -ne $expected) { throw "Checksum mismatch for $file" }
}
& $python -B -m zipfile -t "$results\measurements.zip"
```

The ZIP also contains a SHA-256 inventory of every member. The publisher rereads the archive and verifies each entry after writing it. The project is still a PCSX2 diagnostic. No physical-disc or console result is implied.
