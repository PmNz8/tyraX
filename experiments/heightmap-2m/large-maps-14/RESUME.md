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

~~~powershell
py -3.14 -B ../large-maps-12/restore12.py play "$env:H2WORK/builds/play" --source ./results
py -3.14 -B ../large-maps-12/restore12.py live "$env:H2WORK/builds/live" --source ./results
py -3.14 -B ../large-maps-6/disc6.py "$env:H2SRC" "$env:H2WORK/writer" "$env:H2WORK/builds/play/H6.elf" "$env:H2WORK/candidate.iso"
$env:H2ISO="$env:H2WORK/candidate.iso"
py -3.14 -B lab14.py play:disc live:nw-40-fresh_10_1_3
py -3.14 -B ../large-maps-13/dvd13.py
~~~

The normal controller driver waits for the titled game window and the guest speed acknowledgement. It captures the guest coordinates, entry panel and page state during the flight. The separate optical timing and witness runs mount the same DVD while loading the specified instrumented ELF. Their run.json receipts identify the profile, application, image, ELF and HostFS setting.

The new builds use build14.py with arm, strategy, logger, render, dragon and route arguments separated by a colon. Strategy 0 is the B13 algorithm with extra routes or profiling when requested. Strategy 5 is the finalist. Logger 0 is the minimal release, 1 records timings and 2 checks the emitted geometry. Use historical for unchanged controls, extended for frozen route IDs 50–53, return for the sparse east circuit and profile for the separate traversal counters. Individual source manifests are authoritative for every exploratory revision.

matrix14.py runs the nw, edges, fresh, state, short, long, witness, integrated, memory and film groups sequentially. Feed completed receipts to qualify14.py for the original ray oracle and emitted-stream comparison, timing14.py for per-phase and pressure populations, and extra14.py for exact cameras, motion and the real 256-step east return. The independent offline threshold sweep is sweep14.py. dragon14.py evaluates every animated vertex in every recorded visible landing, walking and flying pose. films14.py encodes the actual optical GS excerpts. Source and pose hashes, raw intervals, quality denominators, ready and M1 statistics travel with the analysis.

The runner reuses completed matching receipts and validates ELF, ISO and profile. Interrupted attempts should be preserved separately before retrying incomplete labels in a fresh scratch directory. The private rebuild archive is checked member-by-member. replay14.py prepare and run compare the rebuilt binaries and entire optical image and verify ordinary controller input on the rebuilt DVD.

seed14.py can accelerate independent offline scoring with the 48 previously verified stage 13 observer runs. It verifies their raw traces, ray records and quality receipts against the private archive manifest. Reuse requires equality of the floating-point camera, contact samples, actual and selected triangle counts, cap, ordered keys and morph phases, planned cut and optical page set. Actual ordered XYZ witnesses always go through a fresh reconstruction. Omit the seed to repeat the independent oracle from scratch. compare14.py reports exact-pose matches and separate over-budget episodes. resources14.py aggregates the entire qualified VRAM campaign and the minimal process high-water marks. A separate profile build also counts visibility-certificate checks, hits and topology rebuilds.

