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
