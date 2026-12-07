# Reproduce the Stage 4 planner experiment on Windows

The branch contains the experiment sources, a frozen map and guest build kit, and the runners for the reference and candidate planners. A clean checkout supplies the Tyra headers and ISO writer. The 1,024 × 1,024 m terrain has one sample every 2 m. The existing R16 pack and native-A collision heights are the authoritative map inputs for these runs.

## Set up the second machine

Use Windows x64, Python 3.11 or later with NumPy and Pillow, a MinGW-w64 C++20 compiler and the Windows PS2DEV v2.0.0 SDK with GCC 15.2.0. The archive digest for that SDK is `bab98ee210c62aa3bd98d9bdda2af3f92a628e6e3d63e4b52f243ae56e3eb4ce`. The extracted kit records the compiler digest, the SDK release URL and the original toolchain inventory at `inputs/kit/reference_native/toolchain/versions.json`. Use the version-matched SDK from the [PS2DEV release](https://github.com/ps2dev/ps2dev/releases/tag/v2.0.0).

The Windows SDK uses a 32-bit EE compiler backend. It loads `libisl-23.dll` and `libmpc-3.dll` from the MSYS2 **MINGW32** profile. The reference machine has packages `mingw-w64-i686-isl` 0.28-1 and `mingw-w64-i686-mpc` 1.4.1-1. Install those two packages in MSYS2 when setting up a new machine (`pacman -S --needed mingw-w64-i686-isl mingw-w64-i686-mpc`). The runner detects MINGW32 next to a UCRT64 host compiler. For a separate installation, set `TYRAX_EE_RUNTIME` to its `mingw32/bin` directory. Only EE compiler subprocesses use the 32-bit DLLs. [MSYS2 ISL package](https://packages.msys2.org/packages/mingw-w64-i686-isl) · [MSYS2 MPC package](https://packages.msys2.org/packages/mingw-w64-i686-mpc)

For optical tests, install the reference Windows x64 PCSX2 2.8.2 build, complete its setup and select a BIOS from your own console. The executable digest for the measurements is `982c7c62600a999cf15a25c18349426166c785e7867b2fcc5018d733245b71a3`. The runner reads the BIOS selection from that installation's INI and applies the archived benchmark profile to a fresh temporary data directory per boot. The PINE port is allocated on loopback per boot. All disc tests run with HostFS disabled. The ordinary DVD input and IOP inventory test uses a local x64 `libzstd.dll`. [PCSX2 release](https://github.com/PCSX2/pcsx2/releases/tag/v2.8.2)

From the repository root in PowerShell, replace the example tool paths with paths on your machine. Choose a writable scratch directory outside the clone. All commands below share this directory. The host checks need only Python, its two packages and `CXX`.

```powershell
$runner = ".\experiments\terrain-dvd\stage4\portable.py"
$work = "D:\tyrax-runs\stage4"
$env:CXX = "C:\msys64\ucrt64\bin\g++.exe"
$env:PS2DEV = "D:\sdk\ps2dev"
$env:TYRAX_PCSX2 = "D:\emulators\PCSX2\pcsx2-qt.exe"
$env:TYRAX_PCSX2_INI = "$env:USERPROFILE\Documents\PCSX2\inis\PCSX2.ini"
$env:ZSTD_DLL = "C:\msys64\ucrt64\bin\libzstd.dll"
py -3 -m pip install numpy pillow
py -3 -B $runner prepare --work $work
py -3 -B $runner host --work $work
py -3 -B $runner controls --work $work
py -3 -B $runner smoke --work $work
```

`prepare` verifies the archive and each of the 137 manifest entries and materializes raw S2b, S3b, the instrumented S3b profile, the intermediate planners, final, and both light timing overlays. The outer archive, its per-member checksums, protected build IDs and reference compiler/PCSX2 hashes are in [fixtures/inputs.json](fixtures/inputs.json). The independently verified Q2 checkpoint, lease table and frozen optical targets are included.

`host` restores the checkpoint, drives six 780-frame scenarios, compares admission against exact recomputation, exercises lease/cache edge cases, and runs the catalogue scaling and corner cases. It writes detailed CSVs and JSON under `host/final`, `audit-final`, `cache-tests/final`, `safety/final`, and `scale/final`. `controls` rebuilds both protected guest binaries and verifies their stripped ELF hashes.

`smoke` builds final, authors an ISO, boots central from reset and verifies 180 frames, the boot ELF, both packed terrain files, positive optical reads and the planner counter trailer. Inspect `smoke/central-smoke/guest/run.json` and `results/smoke/summary.json`.

## Review a recorded run

The experiment report links the integer timing rows, per-boot optical receipts, independent spatial deadlines, seven GS views, memory ledger and ordinary game disc. Extract the reference measurements into a separate directory to work with the original observations. For example, these commands recalculate the matched clocks from the retained integers without opening an emulator.

```powershell
$observed = "D:\tyrax-runs\stage4-reference"
Expand-Archive ".\experiments\terrain-dvd\stage4\reference\measurements.zip" -DestinationPath $observed
py -3 -B .\experiments\terrain-dvd\stage4\aggregate4.py $observed --arm S2b
py -3 -B .\experiments\terrain-dvd\stage4\aggregate4.py $observed --arm final
```

## Full campaigns

Run each command serially on the emulator. With the setup above, the end-to-end command is `py -3 -B $runner all --work $work`. It includes host/scale, protected builds, smoke, the S3b profile, Q2, all cold/rich/film runs, and the candidate RAM and ordinary-game controls. For separate jobs use the commands below.

| Command after `py -3 -B $runner` | Output relative to the scratch directory |
| --- | --- |
| `build --arm both --work $work` | `build-S2b` and `build-final` contain the independently linked timing ELF, symbols and build manifest. |
| `profile --work $work` | `baseline-hot` and `profile-runs` replay the two hot windows from boot. `results/profile` includes the bounded COP0 regions, paired overhead and a separately timed checkpoint restored into the 64-slot host store. The bounded optical probe uses 96 slots. |
| `q2 --work $work` | `q2/q2-pace40` reruns the historical 1,500-frame paced control. `host/Q2` restores the checkpoint and checks that the old 52/55-leaf cycle repeats. `inputs/stage3/stability/Q2` contains the independently captured full checkpoint. |
| `cold --arm both --work $work` | `matched/{S2b,final}` hold three separate cold boots each for legacy (9,780 frames), central (8,220), paced 20 and paced 40 (1,500 each). `results/timing` contains all joined integer rows, per-boot quantiles and pooled distributions after startup. |
| `rich --arm both --work $work` | `runs/{S2b,final}` records stop/resume, both routes and both paced tests. `results/{stability,deadlines,quality}` contains the surface signatures, outstanding spatial needs and reconstructed depth checks. |
| `film --arm both --work $work` | `film/{S2b,final}` holds software GS captures from instrumented guests. `results/quality` contains frame/cut IDs, captured RGB hashes and seven-camera visibility measurements. Run `rich` first for the camera references. |
| `ram --arm final --work $work` | `ram/final` contains paired six-cycle terrain/no-terrain optical runs, sparse memory samples and high-water ledgers. This phase checks the selected guest's symbol table. |
| `game --arm final --work $work` | `game/final` holds the ordinary playable image, independent image, build and flight/IOP proof. The two ISO files must match byte for byte. `Skalna-Dolina-etap3.iso` is the inherited writer filename for the selected Stage 4 overlay. The test drives ordinary controls in a Windows desktop session. Verification copies the Stage 4-named ISO and ELF to `results/game/final`. |

The `diagnostics --work $work` command replays the final eight-case pilot, checks the fault injection (five-frame delay, fail every fourth read, CRC node six) and the 2,040-frame light hold. The `restart --work $work` builds and boots the 2,400-frame extended restart. It writes receipts and canonical cut/progress checks under `results/pilot`. The extended route keeps moving for 480 frames after the hold. `all` includes them. Completed rich cases can be reused by the rich study.

The expected stripped timing ELF hashes are `5eb8fb2be8ab291a12320fc76a0e80ee233f00bcb756b9ef1ef4af949247a6cb` (matched S2b) and `12baa0dbd7bb2e44ef801b8ed65f0f70861c4cfd962129d7d391b681b557af57` (final). S3b's bounded probe is `2cf70b3296da44ada3066658483d16257f8d4422b7b400c8a74a4ec10d5bacc2`. Compiler debug symbol files include local build paths. Each optical receipt links the actual ISO and embedded stripped ELF. Repeated timings remain observations and can vary between boots.

## Postprocess retained raw data

`post` reads the existing optical payload, CSV, disc configuration and symbol files from the same scratch layout. It regenerates results without booting PCSX2. For rich and film, the offline helpers rebuild from source using `CXX`. Run the rich postprocessor first so the film postprocessor can resolve its camera references.

```powershell
py -3 -B $runner post --phase cold --arm both --work $work
py -3 -B $runner post --phase profile --work $work
py -3 -B $runner post --phase rich --arm both --work $work
py -3 -B $runner post --phase film --arm both --work $work
py -3 -B $runner post --phase ram --arm final --work $work
```

After a fresh `all` run, compare the authored discs, embedded guests, terrain hashes, workload lengths and measured outcomes with the reference archive. Optical timing and cuts have separate values for each boot. The comparison records both measurement populations, verifies the RGB pixels against the corresponding draw-list receipt for every repeated camera, and compares held cuts and spatial deadlines. The supplementary tables in the reference report show the independent clocks and seven camera observations side by side for S2b and final.

```powershell
py -3 -B .\experiments\terrain-dvd\stage4\compare4.py --reference $observed --work $work --out "$work\comparison"
py -3 -B .\experiments\terrain-dvd\stage4\archive4.py verify .\experiments\terrain-dvd\stage4\reference\measurements.zip
```

Each command accepts `--cxx`, `--ps2dev`, `--pcsx2`, `--ini`, `--nm`, `--ee-runtime` and `--zstd` instead of environment variables. The default `nm` is under `PS2DEV/ee/bin`; an explicit `NM` overrides it. The default Zstandard DLL is adjacent to `CXX`. Each command verifies frozen inputs. Successful builds and optical captures are reusable. To measure a new independent campaign, pick a fresh scratch directory. After an interrupted capture or build, preserve its partial directory for diagnosis, move that directory aside, and rerun the same command.
