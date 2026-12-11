# Resume stage 15

The archived stage 14 repository and private ANALIZA archive retain the reference binaries, runtime and input hashes. Use PR20-env.ps1 with a separate Etap15/kwalifikacja work directory, set H2ISO to the final stage 14 ISO and PYTHONPATH to the independent observer input directory. Run lab15.py pin, then lab15.py A14:nw-40-pre_10_1_3 A14x:interiorband-pre_10_1_3. Each optical receipt identifies the actual executable, profile and image. Keep the two optical drivers serial. The original FP32 master is required by the ray observer.

If interrupted, preserve completed run receipts and raw inputs. Continue from the named source commit. Independent host scoring can run concurrently with a single optical driver.

## Rebuild the selected release

The public PR stacks on PR 22. Commit 68ebd688 freezes the first held-out scenarios. Commit 724e9bb8 freezes the second independent flight, highbank. The constant 0.55 candidate was withdrawn after its projected surface jumped by 3.28 pixels. Its recordings are identified separately under screening15; the final build ramps from 0.40 to 0.55 over pitch 57–61 degrees. The release and measurement build receipts identify 6ae84a1b. The private analysis archive provides odtworzenie.zip, the generated source archive, build receipts, runtime code, base grid, scene and 170 anchors. Supply the matching toolchain and PCSX2 BIOS. On this workstation the persistent recovery root is E:/TyraX-PR20-restore. The independent 1,073,872,900-byte H2-32768.f32 master is under inputs/gen and the 1,481,896,960-byte pages64.bin is under inputs. pin15.json records their digests. Both DVD manifests specify the actual sector of PAGES.BIN. Its byte extent can restore the page file. The observer separately opens the original FP32 master.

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

The independently reproduced play ELF has SHA-256 7d1cadca08751077ecb3646ac51650de7e2b5229feedbeae85007b9bc95dc648. The timed full ELF has SHA-256 ff788de2284cfa2bb107574316163b9b97bd312799592f4127732f1e61f0ea33. The mastered DVD has SHA-256 95872d5580cc7c9e141a1e9a64d806e90b20aa114272817e19e2346a4ba6608b. The nominal profile has SHA-256 28a11a48331ae8434bd8edbb5e1fe96f5a82ef07ad4d4b6391dd47d7aedc105b.

## Replay measurements

For paired timing, set H2ISO to the final A14 DVD in Etap14. Restore each required arm to its manifest name and use lab15.py with arm:label from results/SOURCES.json. Each run validates its ELF, mounted image, configuration and nominal profile. Use matrix15.py high nw short edges state gs proof long memory film for the serial groups after restoring their builds. The gs group mounts candidate.iso from H2WORK in the B15-image cells. Standalone input uses the newly mastered disc. Release boot and diagnostic overrides have separate receipts.

Run observe15.py on a collected campaign, then inspect15.py slow high side matched profile, results15.py quality memory journeys campaign, gs15.py, films15.py and audit15.py. The independent reconstruction checks the complete ordered XYZ stream on witness frames. The private results/rays directory retains each short visible update and the long-route samples. Its observer provenance table distinguishes fresh evaluations from previously verified identical inputs.

The outer analysis archive contains the final reporting tools in large-maps-15. Use that directory from the PR checkout, or overlay its scripts on the large-maps-15 directory in an extracted runtime kit when replaying the whole campaign. The final long-route runner adds 600 updates of timeout headroom so the eastern return can remain stationary for 320 updates after the full 6,464 m. The final 256 are evaluated individually. The release executable is also supplied as PLAY.elf and its timed equivalent as POMIAR.elf with separate SHA-256 files.

The long20 and long40 timing controls are tripA and tripB. Restore their generated translation units and receipts from the final results directory in the analysis archive or the PR. Their 16 MiB deferred recorder accommodates the full moving trip plus its stationary tail. The first 14 MiB A14 trace ended at its recorder capacity and is archived separately. Both release binaries can be recovered directly from the independently tested inner kit.

Use the ZAPIS_GS ELF (filmB) to photograph the ordinary scene. The high-view commands use filmBX. Standard film runners use the matched private readback band on both sides. The legacy photography command on the timing B15 ELF aliases retained vertex positions. The unphotographed timed and minimal binaries have separate qualification receipts. native_picture15.py captures the emulator's own F8 images from the actual minimal programs on their DVDs with guest-side photography disabled. The raw comparison and retained first-attempt evidence are described in results/capture15.json.

For all populations run matrix15.py high nw short edges state, then finish15.py after the independent release rebuild. close15.py runs the extra archived terrain and startup controls, scores the optical traces and writes the Polish and English reports. Use pair_motion15.py, inspect15.py high, screen15.py pitch55, pitch_sweep15.py, inspect15.py slow and images15.py for the host measurements. The private screening15 subdirectory identifies the earlier constant lead, the terminated ordinary-input attempt and the diagnostic start whose host receipt was interrupted. Each is separate from results/SOURCES.json for the selected release.
