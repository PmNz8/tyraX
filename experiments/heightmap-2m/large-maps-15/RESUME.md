# Resume stage 15

The archived stage 14 repository and private ANALIZA archive retain the reference binaries, runtime and input hashes. Use PR20-env.ps1 with a separate Etap15/praca work directory, set H2ISO to the final stage 14 ISO and PYTHONPATH to the independent observer input directory. Run lab15.py pin, then lab15.py A14:nw-40-pre_10_1_3 A14x:interiorband-pre_10_1_3. Each optical receipt identifies the actual executable, profile and image. Keep the two optical drivers serial. The original FP32 master is required by the ray observer.

If interrupted, preserve completed run receipts and raw inputs. Continue from the named source commit. Independent host scoring can run concurrently with a single optical driver.

## Rebuild the selected release

The public PR stacks on PR 22. Commit 68ebd688 freezes the held-out scenarios. The release and measurement build receipts identify 9e6fe727. The private analysis archive provides odtworzenie.zip, the generated source archive, build receipts, runtime code, base grid, scene and 170 anchors. Supply the matching toolchain and PCSX2 BIOS. On this workstation the persistent recovery root is E:/TyraX-PR20-restore. The independent 1,073,872,900-byte H2-32768.f32 master is under inputs/gen and the 1,481,896,960-byte pages64.bin is under inputs. pin15.json records their digests. Both DVD manifests specify the actual sector of PAGES.BIN. Its byte extent can restore the page file. The observer separately opens the original FP32 master.

Extract odtworzenie.zip to a clean directory such as F:/CD/PS2_ALT/Etap15-kit and enter its large-maps-15 directory. Use a new work directory for the following commands. The preserved SDK and VU libraries, compiler, emulator and flat-file media are identified in the receipts and runtime manifest.

~~~powershell
. 'E:/TyraX-PR20-restore/PR20-env.ps1' -WorkDirectory 'F:/CD/PS2_ALT/Etap15-replay'
$env:H2HOST = (Resolve-Path ../host).Path
$env:H9_MEDIA = (Resolve-Path ../media).Path
$env:PYTHONPATH = 'E:/TyraX-PR20-restore/inputs/py'
$env:H2ISO = Join-Path $env:H2WORK 'candidate.iso'
py -3.14 -B ../large-maps-12/restore12.py minB "$env:H2WORK/builds/minB" --source results
py -3.14 -B ../large-maps-12/restore12.py B15 "$env:H2WORK/builds/B15" --source results
py -3.14 -B ../large-maps-6/disc6.py $env:H2SRC "$env:H2WORK/writer" "$env:H2WORK/builds/minB/H6.elf" $env:H2ISO
py -3.14 -B input15.py
~~~

The independently reproduced play ELF has SHA-256 00ffc901f48422ddeb7a03caf70f2db4c34b607131c3090b2fa32ff2a209073a. The timed full ELF has SHA-256 c2c9ffe1d1031bff67344e30d5a77f6d5c3b0d78d0bd4bfafb625e1b8b163f65. The mastered DVD has SHA-256 4abd6d94bd4499265652e514080ab7b63d1062491fe299a0ab8a6844d1d0bd4b. The nominal profile has SHA-256 28a11a48331ae8434bd8edbb5e1fe96f5a82ef07ad4d4b6391dd47d7aedc105b.

## Replay measurements

For paired timing, set H2ISO to the final A14 DVD in Etap14. Restore each required arm to its manifest name and use lab15.py with arm:label from results/SOURCES.json. Each run validates its ELF, mounted image, configuration and nominal profile. Use matrix15.py high nw short edges state gs proof long memory film for the serial groups after restoring their builds. The gs group mounts candidate.iso from H2WORK in the B15-image cells. Standalone input uses the newly mastered disc. Release boot and diagnostic overrides have separate receipts.

Run observe15.py on a collected campaign, then inspect15.py slow high side matched profile, results15.py quality memory journeys campaign, gs15.py, films15.py and audit15.py. The independent reconstruction checks the complete ordered XYZ stream on witness frames. The private results/rays directory retains each short visible update and the long-route samples. Its observer provenance table distinguishes fresh evaluations from previously verified identical inputs.
