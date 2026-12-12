# H2 stage 16 recovery

The checkpoint starts from the final integrated release of [PR #23](https://github.com/PmNz8/tyraX/pull/23), archived at `befd4d45560ebbf0e5ffb9e7b4daafd3409279b9`. Its PLAY and measurement translation units are from `6ae84a1b076f968878f043728c4ff8d357ac4533`. Both commits are in this branch's history. This experiment runs on Windows in a separate directory from every stage 15 build.

## Reproduce the baseline

Run the following from the checked-out `experiments/heightmap-2m/large-maps-16` directory in PowerShell. Use an empty target directory. The baseline uses the PR's generated-source archive, the build receipts and the layouts from Git. The authenticated inner kit provides the 170 anchors, packed scene, base height field, headers, engine and VU library, DVD writer, compiler driver, profile and PAD scripts. Its 856 members have separate hashes. The outer stage 15 analysis ZIP belongs in `Etap15` under the workspace root. The inner kit's source receipts for both selected programs must agree with Git.

The recovery directory `E:/TyraX-PR20-restore` supplies the original 1,073,872,900-byte FP32 master under `inputs/gen/H2-32768.f32`, the 1,481,896,960-byte stream under `inputs/pages64.bin`, Python dependencies under `inputs/py`, MinGW and the EE runtime DLLs under `tools`. The loader checks both map hashes. PR20-env.ps1 locates the installed PS2DEV SDK in the local Tyra editor toolchain and the local PCSX2 binaries, profile and BIOS under `.tyrax-tools/PCSX2`. The original EE compiler, library, header set and SDK inputs are checked by the recorded build recipe. The PCSX2 harness checks the BIOS, emulator, speed hacks, GS and CPU settings for each start. The private disc is mastered using the real page stream and a fresh executable.

~~~powershell
$base16 = 'F:/CD/PS2_ALT/Etap16/baza'
. 'E:/TyraX-PR20-restore/PR20-env.ps1' -WorkDirectory "$base16/replay"
$env:H2HOST = "$base16/kit/host"
$env:H9_MEDIA = "$base16/kit/media"
$env:PYTHONPATH = 'E:/TyraX-PR20-restore/inputs/py'
$env:H2ISO = "$base16/replay/candidate.iso"
$env:H16_INPUT = "$base16/kit/large-maps-15"
py -3.14 -B gate16.py unpack build
py -3.14 -B disc_input16.py
py -3.14 -B "$env:H16_INPUT/lab15.py" 'B15:speed40-q1_10_1_3:speed20-q1_10_1_3'
py -3.14 -B confirm16.py
~~~

`disc_input16.py` runs the archived PAD sequence with its own PCSX2 process and native F8 hotkeys for optical evidence. The two ordinary starts have HostFS disabled and use the DVD startup executable. The two measured routes mount that same rebuilt DVD with the timed ELF override and emit binary traces. The receipt in `baza/gate.json` identifies both modes. Keep these tests serial. Preserve the completed baseline directory as a read-only input for the experiment.

The [verified baseline](results/gate.json) reproduced both ELFs and the complete DVD byte for byte. PCSX2 reached step 29,300 on the standalone PAD route. The logs show three animation clips, 20 distinct sampled poses, up to 16 buildings, 51 terrain slots and 132 distinct in-flight page identifiers during movement. The two 790.8 m control flights averaged 6.913 ms at 20 m/s and 7.645 ms at 40 m/s on the nominal EE profile. The profile, input hashes, disc sectors and raw trace hashes accompany the receipt. The private evidence includes the control traces, log and 35 native screenshots.

## Recover C16 outside the working directories

The [source manifest](results/SOURCES.json) identifies the measured source, generated unit archive, program builds, scene variants, sector layouts and SHA-256 values. The 58 build receipts cover all controls and trials. The selected C16b source is `47de9c55069e953f35d32b6c97e734bf2adaf316`. The previous set at `d62d0eb77afbeff0cf1ab7843b63b798e14b2395` is C16a. The supported foundations in C16b use the same timed EE program with a new packed placement table. The unit archive contains source only. The public JSON files document the private inputs. The PR contains no model, game texture, BIOS or disc image.

The owner copy of `odtworzenie.zip` is in `E:/TyraX-PR20-restore/Etap16`. A second copy is inside `TyraX_H2_duze_mapy_etap16_ANALIZA.zip`. Verify the archive hash against the release receipt before extracting into an empty directory. The private kit includes the 75 mesh pairs and shared atlas, the base scene, generated data, engine objects, headers, EE compiler, SDK subset, tool DLLs, launcher, boot and camera scripts and the exact code used to reproduce the measurements. The two large inputs are external to the build kit. Both are also inside the separate private offline archive.

| Relative to E:/TyraX-PR20-restore | Bytes | SHA-256 |
| --- | ---: | --- |
| inputs/gen/H2-32768.f32 | 1073872900 | `f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30` |
| inputs/pages64.bin | 1481896960 | `71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23` |

Use Windows x64, CPython 3.14.4, NumPy 2.5.5 and Pillow 12.3.0. The kit provides psutil 7.2.2. For host checks keep the MinGW installation in `tools/mingw64`. PCSX2 requires the owner's existing installation, profile and legally obtained BIOS. The expected hashes are in `PACKAGE16.json`. Supply `-RecoveryRoot` or `-Pcsx2Dir` to change those roots. Never point `-WorkDirectory` at a previous test. In the following example run the commands from this stage's checkout. The first four lines select the private kit and the public receipts independently.

~~~powershell
$release = 'E:/TyraX-PR20-restore/Etap16'
$bundle = 'F:/H16-test/inputs'
$work = 'F:/H16-test/rebuilt'
$source = (Resolve-Path -LiteralPath 'results').Path
py -3.14 -m zipfile -e "$release/odtworzenie.zip" $bundle
Set-Location -LiteralPath "$bundle/kit/large-maps-16"
. ./environment16.ps1 -WorkDirectory $work
py -3.14 -B restore16.py --source "$source" --art --dvd minC C16 CX
py -3.14 -B disc_input16.py minC
py -3.14 -B lab16.py 'C16:speed20-q2_10_1_3:speed40-q2_10_1_3:speed40-q2_10_1_1:speed40-q2_10_1_0' 'CX:soar-q1_10_1_3'
~~~

Omit `--source "$source"` to use the same receipts directly from the kit. The rebuild checks every package member, both external map files, SDK and compiler, every archived translation unit, the linker and source receipts, the ELF binaries and all sectors of `candidate.iso`. The `--art` path also rebuilds the scene from GLBs, verifies it against the corresponding OBJ inputs and regenerates the twelve release variants before compilation. Reference ELFs are included only for identification. The rebuild writes fresh programs under `$work/builds`. The PAD script uses the executable on the new DVD with HostFS, PINE and ELF override disabled, then holds and releases keys in the test window and records guest feedback and native F8 screenshots. The last line uses timed ELF overrides with real optical reads.

Use the final C16b identifiers below. The private evidence also retains the superseded C16a records as an independent comparison.

| Program | SHA-256 |
| --- | --- |
| PLAY minC | `924b0349cb3ffa7479257b531399f7412f44bc06f4ee536ffa5845941764980f` |
| Measured C16 | `8bacd8424e42f1af9845ae188146b6017ba64c0b603f30b4f77eb94e19b6bdb3` |
| DVD (1,485,963,264 bytes) | `dab04801045b543a22a80af133f33ab461d89ad03109cac275aefdf96cd38e3c` |

The optical stream is unchanged. PAGES.BIN starts at sector 1984 on this disc and 2041 on the reconstructed B15. For comparisons use the same disc on both sides of each pair. The analysis archive includes the raw traces and configurations for this reason. Frame times come only from the timed variants with no GS readback, verification or capture delay.

## Repeat the entire qualification

For the long form, use the same environment with another empty work directory. Start in the verified build kit. After the controller run, change to a separate copy of the current experiment for **all** matrix and analysis steps. The frozen kit predates the conservative alpha filter, so its original pixel decoder will reject a mixed dragon-edge sample in the complete run. The later host tools operate on the original raw images. The first command compiles all the archived inputs, including the control and rejected experiments, through the same receipt checker. It masters the stage 15 disc as `baseline.iso` and stage 16 as `candidate.iso`. Provide enough space for intermediate objects, raw captures and the local PCSX2 runtimes. Limit execution to one PCSX2 instance. Host-only assessment can run concurrently in a separate terminal with the same environment.

~~~powershell
py -3.14 -B restore16.py --all --source "$source"
py -3.14 -B foundation16.py
py -3.14 -B disc_input16.py minC

# Use the new analysis code and the archived dependencies, preserving the kit.
$analysis = Join-Path (Split-Path -Parent $env:H2WORK) 'review'
Copy-Item -LiteralPath "$env:H16_BASE/kit" -Destination $analysis -Recurse -ErrorAction Stop
py -3.14 -m zipfile -e "$release/checkout.zip" "$analysis/analysis16"
Set-Location -LiteralPath "$analysis/analysis16"
py -3.14 -B matrix16.py short disc high edges state dvd world travel proof memory depth switch film
py -3.14 -B cost16.py run isolated pairs
py -3.14 -B observe16.py
py -3.14 -B geometry16.py motion foot pose
py -3.14 -B rollup16.py final travel
py -3.14 -B ledger16.py
py -3.14 -B strata16.py final spatial
py -3.14 -B visibility16.py depth changes
py -3.14 -B media16.py
~~~

For these host reductions use the bundled interpreters and the external native toolchain. Movie encoding uses FFmpeg with libx264 and FFprobe, tested with 8.1.1. A film and a depth-coded frame are causal probes only. The game and every timed run bypass readback. The analysis archive stores raw EE streams, unabridged populations, summaries, screenshots, movies and source receipts separately. Script names with earlier stage numbers inside the kit are pinned dependencies.

## Cross-checks for independent recovery

The final rollup runs `topology16.py` automatically. To replay only this check after scoring, use `py -3.14 -B topology16.py`. It reads the 15 proof runs including `H6.bin.gz`, `H6.xyz.gz` and their `quality13` reports. Use the stage 16 scripts even if you called the inherited ray scorer directly. They recompute the selected grid before reading its edges. The older diagnostic could leave an uncapped grid in memory on a cache miss. Only a matching uncapped incidence record can be replaced. A different unexplained result aborts the check.

The full validation also runs `py -3.14 -B evidence16.py` after the timing/terrain reductions and `py -3.14 -B record16.py runs` after the last guest. These commands create `chains16.csv` (individual readmission intervals), `audit16.json` (geometry controls and oracle identities) and `RUNS.json` (launch receipt, streams and capture digests). A host pause before guest startup is kept apart with its reason and evidence of an identical retry. The run inventory requires a complete host record.

To reproduce the release check, use a fresh directory with subdirectories `bundle`, `receipts` and `game`. Extract the private zip into `bundle`. From the Git **root**, archive `c562e65b9c60fbc72903a39113730430168e2d38:experiments/heightmap-2m/large-maps-16/results` with `git -c core.autocrlf=false archive --format=zip`. Extract its contents into `receipts`. Use the full restore example with `$source` pointing to these receipts and the work directory set to `game`. The two independent sources of build metadata must agree. From the extracted stage directory run the following after `restore16.py --all`, `foundation16.py` and `disc_input16.py minC`.

~~~powershell
$check = Split-Path -Parent $env:H2WORK
py -3.14 -B verify16.py "$check" "$release/odtworzenie.zip" --public c562e65b9c60fbc72903a39113730430168e2d38 --controller
~~~

`verify16.py` checks the candidate and reference discs and every rebuilt binary, input, receipt and size map. The final switch enables the DVD and PAD evidence checks. It compares stable directional commands with the decoded axes, separately from any denied movement, and binds the log and native screenshot manifest. A controller run needs the owner's local PCSX2 and BIOS. A rebuild alone does not. Keep both game images and the zip private.

## Owner evidence and package

The verified private kit has 3,460 files in its internal inventory. The SHA-256 of the entire 147,378,185-byte zip is `2b349767d03fd04038715747869c8e24f967355c13859536a04c12414747cc7f`. An independent directory built all 58 EE programs, reconstructed the 12 release inputs from the private art, then re-created both optical images. The recovery script compared every build input as well as the final binaries. The release DVD and the kit are duplicated under `E:/TyraX-PR20-restore/Etap16`. Keep that directory outside scratch cleanup.

The zip is an immutable build snapshot. This checkout also contains post-build analysis tools. Copy those tools to a separate sibling tree, or run them from the checkout with the same environment after using the build snapshot. Do not edit an extracted kit in place before checking it. The owner analysis archive includes `recovery/checkout.zip`, `recovery/receipts.zip`, an independent `recovery/results` set and the first campaign inside `C16a.zip`. The owner directory also has the same `checkout.zip` side by side with the private kit. After the matrix and `continuity16.py final`, execute the following from the current stage. Keep all guests serial in the same work directory. The programs select the original media used by each control.

~~~powershell
py -3.14 -B edge16.py project run check
py -3.14 -B readable16.py run report
py -3.14 -B occlusion16.py run report
py -3.14 -B study16.py coverage fixture
py -3.14 -B record16.py runs
~~~

`C16b/results` holds complete traces and metadata. The GS buffers under `C16b/runs` keep the original relative paths. For reanalysis, set the work directory to `C16b` and supply the matching external inputs. `RUNS.json` contains the exact guest configuration string and frame-buffer hash for each launch. Use `archive16.py --validate FILE` on either evidence zip to read every file and compare its length and SHA-256 to the embedded index. Also check the published digest of the zip itself before unpacking. The raw captures and the private archives must stay out of public Git.

## Offline dependency check

The owner folder and `TyraX_H2_duze_mapy_etap16_ANALIZA.zip` also contain [the CPython 3.14 library snapshot](results/modules16.json) as `python314.zip`. Only its receipt ships publicly. It contains the original Windows x64 NumPy and Pillow runtime files and their licences, checked against their distribution metadata. It excludes user configuration, unrelated packages and local launchers. The SHA-256 is `a49a678da262a4a7e8e03620987e5c1b9b10113080f7e28e527a95815180be9a`. The interpreter is required. The additional offline archive described below can supply the map inputs and native compiler.

After extracting the game kit and setting the environment with a new work directory, execute the following from the extracted stage directory. Provide the public receipts as in the earlier example. Including `-S` keeps global and user site-packages disabled. The [result](results/standalone-build16.json) reproduced both ELFs and regenerated all twelve release inputs. The compiler emits unused variable and function warnings in reduced variants. Preserve the compiler exit status when redirecting diagnostics under Windows PowerShell.

~~~powershell
$modules = Join-Path (Split-Path -Parent $env:H2WORK) 'modules'
py -3.14 -m zipfile -e "$release/python314.zip" $modules
$env:PYTHONPATH = "$modules;$env:PYTHONPATH"
py -3.14 -S -B restore16.py --source "$source" --art minC C16
~~~

`inherited16.py` requires access to the prior stage's receipts in its sibling directory. The private kit has those dependencies. `continuity16.py final` compares the recorded decisions for all full-scene timing runs. Use `waits16.py` after the timing reductions. To keep the isolated repeats independent, use a fresh full rebuild, set its environment, and run these two commands from its stage directory. Neither command changes the normal campaign.

~~~powershell
py -3.14 -B -c "from matrix16 import *; use_disc(False); launch('C16','speed20-q1_10_1_3','south-40-q1_10_1_3','ne-40-q1_10_1_3')"
py -3.14 -B -c "from matrix16 import *; use_disc(True); launch('C16','speed20-q2_10_1_3','speed40-q2_10_1_3'); launch('CX','bob-q1_10_1_3')"
~~~

Switch back to the full timing environment for `waits16.py repeat=PATH` and `study16.py repeat=PATH`, with PATH the parent of the separate recovery `game` directory.

Run `py -3.14 -B paired16.py final opening` and `py -3.14 -B northwest16.py` after the standard timing matrix. The former also writes `routes16.csv`, `effect16.csv`, `largest16.csv`, `cold16.csv` and `init16.json`. The latter produces `nw16.csv` and `nwPairs16.json`. Keep the independent comparisons on the original gate DVD for q1 of the speed and edge routes. For q2 of the speed routes and the short market reversals use the candidate DVD.

## Build on another drive

The owner folder contains [the offline map and compiler archive](results/offline16.json). Its private copy is `offline16.zip` beside `odtworzenie.zip` in the analysis archive. It contains both large terrain inputs and the Windows MinGW-w64 C++ build tools and licences. The 1,862,568,257-byte file has SHA-256 `5260a37af7c369af916573b4ee823dc426d86230867828da4314f4b5f9531dc4`. Its internal `INDEX16.json` binds all 3,877 files. Verify it and the other hashes above before extracting. Use the same Windows Python 3.14 interpreter. A build does not require the emulator.

Here `$z` is the root of the extracted owner analysis archive. For a smaller extraction take just the three top-level dependency archives and `recovery/receipts.zip`. Use a new directory for `$r`. To launch a guest later, supply the existing PCSX2 directory through `-Pcsx2Dir`. The stage's working tree is unnecessary for this build.

~~~powershell
$z = 'F:/A16'
$r = 'F:/H16-local'
if (Test-Path -LiteralPath $r) { throw 'Choose a new target for the offline restore' }
New-Item -ItemType Directory -Path $r | Out-Null
py -3.14 -S -B -m zipfile -e "$z/odtworzenie.zip" "$r/bundle"
py -3.14 -S -B -m zipfile -e "$z/python314.zip" "$r/modules"
py -3.14 -S -B -m zipfile -e "$z/offline16.zip" "$r/local"
py -3.14 -S -B -m zipfile -e "$z/recovery/receipts.zip" "$r/receipts"
Set-Location -LiteralPath "$r/bundle/kit/large-maps-16"
. ./environment16.ps1 -WorkDirectory "$r/game" -WorkspaceRoot $r -RecoveryRoot "$r/local"
$env:PYTHONPATH = "$r/modules;$env:PYTHONPATH"
py -3.14 -S -B restore16.py --source "$r/receipts" --art --dvd minC C16
if ($LASTEXITCODE -ne 0) { throw 'Rebuild failed' }
py -3.14 -S -B foundation16.py
Get-FileHash -LiteralPath "$r/game/candidate.iso"
~~~

The [portable build](results/portable16.json) passed with an initial PATH restricted to Windows components. The setup script prepended the extracted compiler. `portable16.py` from the **current** checkout verifies the above two-program build, every extracted offline member, compiler and Python module locations, authored resource regeneration and the entire DVD. Invoke it from the current stage with the same environment and Python options. For a full rebuild use `--all` instead of `--art --dvd minC C16` in another empty directory, then run `verify16.py` as above. The two build variants write different receipt names.

For an archival refresh, `archive16.py --offline DESTINATION` creates a new dependency zip from the existing authenticated assets. The immutable inputs, recovery checks and all run streams have different verification paths. Keep the delivery private.

## Final visibility and accounting checks

In the analysis directory after the timing matrix and media runs, use the following order. The first three commands start additional optical guests. Preserve their profiles separately from the six independent repeats. The analysis archive places those six repeated traces, the independent boot and the live PAD evidence under `recovery/`. It checks both binary streams of every repeat against the original uncompressed guest files. Each image probe uses capture-only data. Run the independent recovery and its six repeat routes as described above before any `repeat=` reductions. `$check` points to the separate recovery root. `rebuild16.json` and `portable16.json` are the independent checks produced above. Supply them to the analysis results directory before running the final consistency audit.

~~~powershell
py -3.14 -B edge16.py run check
py -3.14 -B occlusion16.py run report
py -3.14 -B readable16.py run report
py -3.14 -B study16.py coverage "repeat=$check"
py -3.14 -B waits16.py "repeat=$check"
py -3.14 -B paired16.py final opening
py -3.14 -B northwest16.py
py -3.14 -B continuity16.py final
py -3.14 -B clearance16.py
py -3.14 -B envelope16.py extended
py -3.14 -B evidence16.py
py -3.14 -B ledger16.py
py -3.14 -B record16.py runs
py -3.14 -B audit16.py
~~~

`checks16.json` reconciles route samples, the complete timing population, read events, matched effects, the allocation ledger, exposure counts and the image and film digests. It binds the separate disc checks to the source records. Expect the [recorded result](results/checks16.json) only for the original inputs. A fresh emulator run can differ in page arrival, time, PAD feedback and exposure matching.

## Audit the archived data without an emulator

First check the outer digest and the private dependency hashes. Extract into a short, fresh path. Use the same `$z` and `$r` conventions as the offline rebuild above. This example needs the complete `C16b/results` directory, `media`, `recovery/checkout.zip`, the extracted build kit and the Python libraries. The optional archive-wide validation below reads the entire ZIP64 file. Set `$evidence` to the original large archive path before running the last command. The code only writes to the new extraction. Keep the original ZIP unchanged.

~~~powershell
$review = "$r/review"
Copy-Item -LiteralPath "$r/bundle/kit" -Destination $review -Recurse -ErrorAction Stop
py -3.14 -S -B -m zipfile -e "$z/recovery/checkout.zip" "$review/analysis16"
Set-Location -LiteralPath "$r/bundle/kit/large-maps-16"
. ./environment16.ps1 -WorkDirectory "$z/C16b" -WorkspaceRoot $r -RecoveryRoot "$r/local"
$env:PYTHONPATH = "$r/modules;$env:PYTHONPATH"
Set-Location -LiteralPath "$review/analysis16"
$before = (Get-FileHash "$env:H9_RESULTS/checks16.json").Hash
$grid = (Get-FileHash "$env:H9_RESULTS/boundTopology16.json").Hash
py -3.14 -S -B topology16.py
if ($LASTEXITCODE -ne 0 -or (Get-FileHash "$env:H9_RESULTS/boundTopology16.json").Hash -ne $grid) { throw 'Post-budget grid mismatch' }
py -3.14 -S -B audit16.py
if ($LASTEXITCODE -ne 0 -or (Get-FileHash "$env:H9_RESULTS/checks16.json").Hash -ne $before) { throw 'Evidence mismatch' }
py -3.14 -S -B archive16.py --validate $evidence
~~~

To derive the coverage and stability tables again, also extract the raw GS streams from `C16b/runs`. In a separate extraction run `visibility16.py depth changes`, `edge16.py check`, `occlusion16.py report`, `readable16.py report` and `study16.py coverage` before the audit. The analysis uses the same MinGW and map inputs as the offline rebuild. The Polish offline viewer is generated with `py -3.14 -S -B "$z/reader/podglad.py"` in this environment.
