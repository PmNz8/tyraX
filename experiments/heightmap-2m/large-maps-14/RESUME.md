# Resuming the stage 14 DVD study

Use the stage 13 archive at f2cb2ccb255dea3be03b9dcbaf32a60c6991e3f4. The development base is B13 (called A13 here). Keep draft PRs 20 and 21 and their result trees. The public source archive maps every generated translation unit by SHA-256. The private analysis archive contains optical traces, witnesses, media excerpts and the inner portable runtime. The external FP32 master is required by the independent observer.

On the original workstation, use this environment before running the tools from this directory.

~~~powershell
. 'E:/TyraX-PR20-restore/PR20-env.ps1' -WorkDirectory 'F:/CD/PS2_ALT/Etap14/praca'
$env:H2ISO='F:/CD/PS2_ALT/Etap13/TyraX_H2_duze_mapy_etap13_DVD.iso'
$env:PYTHONPATH='E:/TyraX-PR20-restore/inputs/py'
py -3.14 -B lab14.py pin
~~~

On another machine, point H2SRC to the directory containing gen/H2-32768.f32, pages64.bin, pages.json and supporting input metadata. The preserved source on this workstation is E:/TyraX-PR20-restore/inputs. The frozen master and page hashes and lengths are in results/pin14.json. The contiguous pages can also be extracted from the PAGES.BIN extent identified in either disc manifest. Use the private runtime's host and media directories for H2HOST and H9_MEDIA. H2WORK and H9_RESULTS identify the new work and results directories. Set PS2DEV, PS2SDK, TYRAX_EE_RUNTIME, TYRAX_PCSX2 and TYRAX_PCSX2_INI to the matching independent tools and original nominal emulator configuration. Python 3.14 x64, NumPy, Pillow, psutil, MinGW g++, ffmpeg and ffprobe are required for full replay. Supply your own BIOS. The control builds can be reconstructed from their recorded source and receipts with restore12.py.

In a newly extracted private runtime, this is the release build and mastering procedure. Use a short fresh work directory.

The outer analysis archive contains the final reporting and comparison scripts. For analysis on another machine, overlay its `large-maps-14` directory on the extracted runtime and use the outer `results` directory as H9_RESULTS. The nested runtime alone contains everything unique to rebuilding the two release binaries. Each optional historical or screening arm can be restored with the same restore12.py command, using its manifest key as both first argument and build directory name.

~~~powershell
py -3.14 -B ../large-maps-12/restore12.py finalPlay "$env:H2WORK/builds/play" --source ./results
py -3.14 -B ../large-maps-12/restore12.py finalLive "$env:H2WORK/builds/live" --source ./results
py -3.14 -B ../large-maps-6/disc6.py "$env:H2SRC" "$env:H2WORK/writer" "$env:H2WORK/builds/play/H6.elf" "$env:H2WORK/candidate.iso"
$env:H2ISO="$env:H2WORK/candidate.iso"
py -3.14 -B lab14.py play:disc live:nw-40-fresh_10_1_3
py -3.14 -B ../large-maps-13/dvd13.py
~~~

The normal controller driver waits for the titled game window and the guest speed acknowledgement. It captures the guest coordinates, entry panel and page state during the flight. The separate optical timing and witness runs mount the same DVD while loading the specified instrumented ELF. Their run.json receipts identify the profile, application, image, ELF and HostFS setting.

Use `freshgs14.py cross` after the two fresh NW observations to reproduce the unchanged A13 diagnostic on the release DVD and the integrated diagnostic on the archived DVD in the same fresh runtime. H2ISO in the outer environment points to the archived B13 DVD.

On this workstation a held mapped direction stopped producing movement during the independent ordinary-controller run. Running `pad14.py` from the outer analysis scripts while dvd13.py was active released and re-pressed the same key on the exact game window. The receipt gives the stationary coordinates, key edges and next observed movement. The optional helper is scoped to the fresh release ISO and its own PCSX2 data directory. After completing that trip, `freshgs14.py run` repeats the hard NW diagnostic on the same rebuilt DVD and compares the large visible synchronization event with both trials at the same camera.

The service budget is 10 ms for terrain alone and 1001/60 ms for the full scene. The `lost` column in phases.csv comes from intervals between presentations and is shared by the timers in that frame population. Visible counts include every post-reveal update in the requested series. Zero-denominator ray images remain N/A. A geometry score, the first ready plan and meeting the same percentage with fully morphed samples are separate fields.

The original extended A13x/B14x comparison preserves the five/nine high-view failures. finalmatrix14.py repair isolates the selector correction (repairX), then enables the integrated contact and camera changes (finalX). Its interiorband scenario is a new post-selection holdout. The historical integrated arm is finalLive, and the final memory arms are finalPlay and finalBare. The earlier play/live research binaries identify the pre-repair trial.

The new builds use build14.py with arm, strategy, logger, render, dragon and route arguments separated by a colon. Strategy 0 is the B13 algorithm with extra routes or profiling when requested. Strategy 5 is the finalist. Logger 0 is the minimal release, 1 records timings and 2 checks the emitted geometry. Use historical for unchanged controls, extended for frozen route IDs 50–53, return for the sparse east circuit and profile for the separate traversal counters. Individual source manifests are authoritative for every exploratory revision.

Run `matrix14.py nw edges fresh state short witness long` for the historical-camera comparisons and `finalmatrix14.py repair profile integrated memory high-memory film` for the final selector, actor and release. Run only one optical driver at a time. The extended minimal high-view measurements use the recovery and global-recovery route sets, logger 0, on the same images as their normal minimal counterparts. Build minHighA, minHighFinal, bareHighA and bareHighFinal from the source receipts when reproducing those measurements. The private analysis records each optical start and finish.

Feed completed receipts to qualify14.py for the ray oracle and emitted-stream comparison, timing14.py for per-phase and pressure populations, and extra14.py for exact cameras, moving surfaces and the 256-step east return. Use sweep14.py final for the stateful thresholds. dragon14.py accepts arm:label arguments and evaluates every animated vertex in each recorded visible pose, including landing and walking. films14.py encodes the actual optical GS excerpts. travel14.py computes controller admission and travelled distance. Run compare14.py all, resources14.py memory vram threshold scene, events14.py overhead journeys scene gs schedule and decision14.py profile decision after the independent replay. public14.py final and package14.py evidence export the final receipts and verify each private archive member.

The runner reuses completed matching receipts and validates ELF, ISO and profile. Interrupted attempts should be preserved separately before retrying incomplete labels in a fresh scratch directory. The private rebuild archive is checked member-by-member. replay14.py prepare and run compare the rebuilt binaries and entire optical image and verify ordinary controller input on the rebuilt DVD.

seed14.py can accelerate independent offline scoring with the 48 previously verified stage 13 observer runs. It verifies their raw traces, ray records and quality receipts against the private archive manifest. Reuse requires equality of the floating-point camera, contact samples, actual and selected triangle counts, cap, ordered keys and morph phases, planned cut and optical page set. Actual ordered XYZ witnesses always go through a fresh reconstruction. Omit the seed to repeat the independent oracle from scratch. compare14.py reports exact-pose matches and separate over-budget episodes. resources14.py aggregates the entire qualified VRAM campaign and the minimal process high-water marks. A separate profile build also counts visibility-certificate checks, hits and topology rebuilds.
