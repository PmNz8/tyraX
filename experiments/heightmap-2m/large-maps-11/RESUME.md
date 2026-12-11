# Reproduce H2 stage 11

[Draft 19](https://github.com/PmNz8/tyraX/pull/19) branches from [draft 18](https://github.com/PmNz8/tyraX/pull/18) at 072a70b435a74080ac5d60215a78918541ab5d25. Preserve both drafts. The release to continue is play, with policy 10, flags 799, entry 3 and 170 sites / 16 submissions. See [measurements](RESULTS.md), [individual build and run hashes](results/SOURCES.json), [exact translation units](results/source.zip) and [independent rebuilds](results/rebuilds.json).

| Local names | Source | Purpose |
| --- | --- | --- |
| original, base, before, bare | ad168e7e853577fcb06d72798cfe10e9119953af | stage 10 play, live, proof and terrain respectively |
| more, oldmore | a06908925b34d11086a4c841a0cbdb8c9cff46d9 | stage 10 fulllive and heavy1, 250 / 24 |
| gate, sweep, panel | see individual receipts | entry strategy screening and panel check |
| play, live, proof, terrain, memory, full, big, script | 7f2676f1 | release, timer, witness, minimal terrain, allocator, two larger builds and the old entry logic with new commands |
| meter | 4240be5e | panel clock in the signature field of a separate timer |
| tracedA, tracedB, oldids, colours | ac72ea67 | one split pair per speed and separate depth-tested ID captures |

Match the full commit, generated config, compiler flags, input, headers, libraries and ELF per row. The stage 10 arm once named base used an older selector. That arm does not participate here. The private analysis archive contains the Polish report, brief, sampled images, receipts, contexts, a selection of raw traces, the source archive, checked observer DLLs, scene.bin, both anchor tables and the playable ELF. The full Git draft adds the other raw records and heavy witnesses. Omitted dense observer, refusal and footprint caches can be regenerated. The analysis archive requires external inputs for new launches. Keep the BIOS, original models, scene, disc, executable and video material private.

## Run the release

Boot the stage 11 DVD normally without an ELF override or HostFS. The untextured H2 panel stays up while the nearby surface settles. Look for an uninterrupted transition to hover. Try the following with a mapped DualShock 2.

1. Hold forward through the panel, release after the first houses, then start again. Commands during preparation must not accumulate.
2. Use the left stick for motion, right for view and L2 to hold travel heading while looking back. D-pad up and down give full forward and reverse, left and right turn.
3. Switch between 20 and 40 m/s with Square. Use L1 to descend and R1 to climb. Inspect nearby roofs and foundations on a low pass.
4. Stop, press Triangle to land, walk at 4 m/s, take off with Triangle and return to the same buildings. Check the camera and foot contact at each transition.

The unattended boot reaches frame 900. Pad presence is only a connection check. The automated pad route drives the same decoded inputs in Pilot::drive as manual play. It bypasses USB, stick dead zones, edge detection and the human assessment of feel. The diagnostic relocation commands are unavailable on the controller. Physical console and human controller tests are outstanding.

## Environment and offline rebuild

Use PowerShell in the extracted large-maps-11 directory. Choose a fresh work directory. Stop on any nonzero exit and leave Python assertions enabled. Use CPython 3.14 with NumPy, Pillow and psutil, the recorded EE toolchain and Tyra headers and library, MinGW and the PCSX2 2.8.2 installation with the operator's BIOS. FFmpeg and ffprobe are needed for new videos. See [the tool inventory](../large-maps-9/results/offline.json) and [the pinned inputs](results/pin.json). In a source checkout set H9_MEDIA to the existing private scene directory, H2HOST to the stage 8 host directory and omit --analysis for all receipts. The release archive supplies the small anchor tables for offline rebuilding without the master grid. The original model directory and Blender are unnecessary.

~~~powershell
$parent = 'F:\CD\PS2_ALT'
$pack = (Resolve-Path ..).Path
$work = "$parent\ReplayStage11"
New-Item -ItemType Directory -Path $work -ErrorAction Stop
$env:H2ROOT = $parent
$env:H2WORK = $work
$env:H2SRC = "$parent\LargeMap-1"
$env:H9_MEDIA = "$pack\media"
$env:H2HOST = "$pack\host"
$env:H9_RESULTS = "$pack\large-maps-11\results"
$env:H9_FILMS = "$work\films"
$env:H2ISO = "$parent\TyraX_H2_duze_mapy_etap10_DVD.iso"
$env:H10_DISC = $env:H2ISO
$env:H11_DISC = "$work\stage11.iso"
$env:PYTHONPATH = "$env:H2SRC\py;$pack\large-maps-10"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:PS2SDK = "$env:PS2DEV\ps2sdk"
$env:TYRAX_EE_RUNTIME = "$parent\tyraX\.tyrax-tools\msys64\mingw32\bin"
$env:TYRAX_PCSX2 = "$parent\.tyrax-tools\PCSX2\pcsx2-qt.exe"
$env:TYRAX_PCSX2_INI = "$parent\.tyrax-tools\PCSX2\inis\PCSX2.ini"
$env:PATH = "$env:PS2DEV\ee\bin;$parent\.tyrax-tools\mingw64\bin;$env:PATH;$env:TYRAX_EE_RUNTIME"
py -3.14 -B release11.py check "$parent\TyraX_H2_duze_mapy_etap11_ANALIZA.zip"
py -3.14 -B restore11.py verify --analysis
py -3.14 -B restore11.py play "$work\builds" --analysis
~~~

For the whole matrix replace play with all in the last command, once per empty destination. Rebuilds restore the measured source files from the SHA-indexed ZIP, check the exact config and SDK and remap paths embedded in assertions. The layout file copied alongside a rebuilt ELF is the archived measurement. Only the matching stripped executable is accepted.

## DVD and launch protocol

Use the original 16385 by 16385 FP32 height grid and PAGES.BIN. The anchors use the same source triangles at the actual site coordinates. If inputs are missing see [the recovery notes](../large-maps-9/RESUME.md#master-and-dvd). Do not synthesize another world. Keep the writer JSON beside each image. The original control disc can also be recreated with this writer and the restored original/H6.elf in a separate directory. Check both image hashes against SOURCES.json. For new runs direct output to an empty tree.

~~~powershell
py -3.14 -B ../large-maps-6/disc6.py $env:H2SRC "$work\writer" "$work\builds\play\H6.elf" $env:H11_DISC
if ((Get-FileHash $env:H11_DISC).Hash -ne '127fd1cadff1862c4badfd72db2a1e622c20f44337284f8244961ea0446607ae') { throw 'DVD mismatch' }
$env:H9_RESULTS = "$work\results"
New-Item -ItemType Directory -Path $env:H9_RESULTS -ErrorAction Stop
Copy-Item -LiteralPath .\results\pin.json -Destination $env:H9_RESULTS
py -3.14 -u -B protocol11.py boot
~~~

The campaign originally used protocol11.py preflight to check the previous handoff, its kit, controls and optical inputs from the stage 10 workspace. In a restored matrix use the preflight launches below instead. Leave H2ISO and its JSON on the original release for screening. From boot onwards the protocol selects H11_DISC explicitly, including for the controls with external ELFs. The standalone boots never use an external ELF. HostFS carries only commands, traces and diagnostics for the instrumented runs.

~~~powershell
py -3.14 -u -B lab11.py original:disc base:speed40-check_10_1_3:start_10_1_3:blind_10_1_3 before:blind_10_1_3:start_10_1_3
py -3.14 -u -B protocol11.py screen
py -3.14 -u -B protocol11.py boot entry short terrain quality meter long1 long2
py -3.14 -u -B protocol11.py split20 split40 minimal larger witness pixels films
py -3.14 -u -B protocol11.py terrainReturn
~~~

Use a single PCSX2 process with the pinned software renderer, nominal EE and normal CDVD. Close compilers, reducers and encoders first. The timer only samples system CPU once a second. Preserve a stopped launch separately before repeating its label. An incomplete file cannot contribute a pass. Inspect [the timeline](results/schedule.json) and each host.json for actual ordering. The split runs are the single additional pair per profile and have different instrumentation. Finish the investigation after those two pairs.

Labels encode route, policy, camera, parts and optional capture stride. Camera 0 is the historic eye and 1 is chase. Parts 0 and 3 select terrain or the full scene. A stride above 1000 includes warmup and subtracts 1000. Dense observers cover every cut. Route observers use saved long cuts, including all installations, turns, periodic checkpoints and returns. Witnesses provide actual submitted vertices on a subset. Deadlines refer to the outside event, with observations on both sides of 500.5 ms and at step +30. The minimum quality score uses terrain hits only. The old retained field now records the panel in bit 0, contact safety in bit 1, an active readiness check in bit 2 and near progress in bits 8 and higher. Admission reason 16 can represent a safe request held by entry. It also retains its older fast-flight meaning outside entry. Keep the staging bit when classifying it.

## Offline checks

To repeat one representative observer from the extracted archive, use a fresh destination. The source grid and the original observer inputs are required.

~~~powershell
$env:H9_RESULTS = "$work\sample"
New-Item -ItemType Directory -Path "$env:H9_RESULTS\live" -Force
Copy-Item -LiteralPath .\results\live\build.json,.\results\live\map.json -Destination "$env:H9_RESULTS\live"
Copy-Item -LiteralPath .\results\live\pivot_10_1_3 -Destination "$env:H9_RESULTS\live" -Recurse
py -3.14 -B observe11.py live:dense:pivot_10_1_3
~~~

For full analysis, use H9_RESULTS pointing to a fresh set of complete runs. Preserve the checked-in measurements. The reference directories below index the desired cases and scopes. Work from a copy of the source tree when regenerating RESULTS.md. The film and pixel reductions require the separate private H6.gs dumps in H2WORK. Never use their durations to estimate frame pacing.

~~~powershell
$env:H9_RESULTS = "$work\results"
py -3.14 -u -B results11.py stats meter schedule paired
py -3.14 -u -B memory11.py
py -3.14 -u -B fences11.py
$obs = Get-ChildItem .\results\observer\*\*.json | ForEach-Object {
    $kind = (Get-Content -Raw -LiteralPath $_.FullName | ConvertFrom-Json).kind
    '{0}:{1}:{2}' -f $_.Directory.Name,$kind,$_.BaseName
}
py -3.14 -u -B observe11.py @obs
py -3.14 -u -B observe11.py live:vs-base:start-new_10_1_3:blind-new_10_1_3 live:vs-script:relocate_10_1_3:hover_10_1_3
foreach ($group in 'entry','placement') {
    $list = Get-ChildItem ".\results\$group\*\*.json" | ForEach-Object { '{0}:{1}' -f $_.Directory.Name,$_.BaseName }
    py -3.14 -u -B "$($group)11.py" @list
}
py -3.14 -u -B pixels11.py
py -3.14 -u -B film11.py
py -3.14 -u -B results11.py tables
py -3.14 -u -B checks11.py
~~~

Use restore11.py record only on the campaign checkout with its original build scratch. For the archived evidence use verify. Rebuilds can be verified with restored sources and the external toolchain without rerunning the whole experiment. Review [the entry windows](results/entry/live/relocate_10_1_3.json), [the placement records](results/placement/live/blind-new_10_1_3.json), [the memory account](results/memory.json), [individual incidents](results/incidents.json) and [the fence split](results/fences.json) before continuing. Preserve the distinctions between first presentation, visible play, full M1 credit, hardware and emulator evidence.
