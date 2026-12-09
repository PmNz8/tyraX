# Recover the qualified Stage 2 Compact build

[Draft backup PR 7](https://github.com/PmNz8/tyraX/pull/7) preserves the qualified tree at 961d370c06e277d02e19068182028ec19f41a87b and this recovery supplement. Leave the backup branch frozen. The [report](REPORT.md) covers the 12 boots, memory controls, traces, object, fault injection, pressure tests, 581 paired surfaces and 76 RGB pairs. Work averaged 2.728 ms with a peak of 8.894 ms in PCSX2. All 64,488 scored updates passed 10 ms. Terrain envelope reached 4,370,834 B. Distant silhouettes, local occlusions and coarse first coverage still differ from the full grid. Common 95% timing, physical hardware and controller acceptance are open.

## Exact binaries and offline recovery

From experiments/heightmap-2m/stage2 in the backup checkout, use 64-bit Python 3.14 with assertions enabled and a new destination. Keep the parent experiment alongside stage2.

~~~powershell
py -3.14 -B ../smoke.py D:\restore\parent
py -3.14 -B verify.py D:\restore\original
py -3.14 -B recovery/verify_backup.py D:\restore\compact
~~~

[Manifest](recovery/manifest.json) records the inputs, tool versions, engine tree, hashes of each archive member and independent hashes for the transport ZIP and both measurement archives. [Recovery archive](recovery/compact-recovery.zip) holds the complete generated game including scene, player, models and object data, the compact runtime, linked libtyra.a, build and static receipts, stripped ELF, qualification disc T1-1, layouts and configurations. The command restores play/H2.iso from [the original free-flight image](results/H2-compact.iso.gz). Both discs contain the same ebf8ba8e6577d47dc5ad376765b98fc795e14e38cac49895a3963ba0f90fd45d ELF and HEIGHT.BIN. H2.CFG is identical. Only T1-1 has STAGE2.CFG. Free flight allocates no measurement buffers. The runner can read the original stripped ELF's mailbox at 0x455fb8. For fresh builds use the new symbol file.

The [fixture](https://github.com/PmNz8/tyraX/blob/11db1fc65fd18f7ae529dd27fbc3a1230e95a95a/experiments/terrain-dvd/stage4/fixtures/stage4-inputs.tar.xz) supplies the frozen project, object files, compiler recipe, quiet library, disc resources and analysis tools. The recovery ZIP also contains the two input indexes under chain. The engine is vendor/tyra/engine in this checkout. Parent build.py replaces the QBuffer unit in the quiet library and links the generated scene. The extra double-sided triangle is injected by the parent object build. The [measurement archive](results/measurements.zip) includes the normalized profile, recorded configs, raw transfers, receipts and pictures. The [parent archive](../results/measurements.zip) supplies control data. Supply a local BIOS, PS2DEV v2 toolchain, MinGW and PCSX2 2.8.2 per the [environment guide](../README.md#windows-reproduction).

## Clean source recovery

Start in experiments/heightmap-2m with an empty external work location, Git, the parent environment variables and the same EE runtime path in PATH. Prepare the pinned fixture once. A fresh LF checkout of the Stage 7 hook gives an alternative directory hash. fixture.py derives the expected Windows form from the newly generated tree, checks the entire directory digest and leaves the original intact.

~~~powershell
$work = 'D:\restore\work'
py -3.14 -B prepare.py $work
Set-Location stage2
py -3.14 -B recovery/fixture.py $work
py -3.14 -B lab.py $work compact build quick
~~~

Repeat only the last command to resume that check. Use the [campaign instructions](README.md#reproduce-or-resume) for qualification, including fixture.py after preparation on a fresh machine. Never republish over this archive. Start future work from the final PR head on a separate branch.

## Observed recovery

One fresh, sparse remote clone at the initial checkpoint and a new external work directory fetched the pinned fixture from GitHub. All 137 fixture files, 51 parent and 62 Compact campaign receipts verified. Both short fixture builds matched their reference ELF hashes. The newly compiled Compact matched all 93 generated game and runtime files and the compiled source hashes. Its 240-update disc boot completed with the expected PINE entry, no HostFS, matching cameras and zero tracked workload differences against the archived T1 prefix. Mean work after index zero was 0.990125 ms against 0.990377 ms in that prefix. This narrow control does not replace the original qualification.

The clean ELF and archive hashes differ from the original build. The compiler embeds absolute source filenames and debug information. The alternate checkout changed those filenames and the .rodata size by eight bytes, while .text and .bss sizes matched. The [check record](recovery/restore-check.json) identifies the fresh ELF and [raw transfer](recovery/restore-check.zip). Use the archived binaries for byte-exact replay. No new optimization is part of this PR.
