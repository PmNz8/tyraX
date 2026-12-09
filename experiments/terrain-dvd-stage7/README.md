# Terrain DVD · Stage 7

[Report](report.md) · [Per-boot tables](results/tables.md) · [Machine-readable results](results/summary.json) · [Status](status.md) · [Checksums](SHA256SUMS)

This experiment tests the renderer and detail delivery from the [Stage 6 baseline](../terrain-dvd-stage6/README.md) at commit `a4d4b8598298a5d17ee71ec88640c18172d9ee13`. Keep the three neighboring experiments, including the 137-file Stage 4 kit. The legacy archive available here was named `terrain-dvd-stage6.zip`, SHA-256 `0bb209ca24bb5da8d49db2c3100f2b644c24d5671acd40ee7088f1a15073f934`.

## Windows setup

Clone with line ending conversion disabled. The branch is `codex/quadtree-stage7-renderer-delivery`. If using the experiment-only ZIP, unpack it into the experiments directory at the listed baseline. Keep the adjacent experiments and vendor tree. No editor or world regeneration is needed.

Follow [Stage 4 prerequisites](../terrain-dvd/stage4/PORTABLE.md). Use Python 3.11+ with NumPy and Pillow, an x64 C++20 MinGW compiler, PS2DEV v2.0.0, the EE compiler's 32-bit runtime DLLs and PCSX2 2.8.2 configured with your own console BIOS. The BIOS and SDK are external. Set the following PowerShell variables for your installation, then run from this directory. The examples show the locations on the measurement machine.

```powershell
$python = "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe"
$env:CXX = "F:\CD\PS2_TEST\.tyrax-tools\mingw64\bin\g++.exe"
$env:PS2DEV = "$env:LOCALAPPDATA\tyra-editor\toolchain\ps2dev"
$env:TYRAX_EE_RUNTIME = "F:\CD\PS2_TEST\tyraX\.tyrax-tools\msys64\mingw32\bin"
$env:TYRAX_PCSX2 = "F:\CD\PS2_TEST\.tyrax-tools\PCSX2\pcsx2-qt.exe"
$env:TYRAX_PCSX2_INI = "F:\CD\PS2_TEST\.tyrax-tools\PCSX2\inis\PCSX2.ini"
$env:ZSTD_DLL = "C:\Program Files\Git\mingw64\bin\libzstd.dll"
$work = "F:\CD\PS2_TEST\stage7-runs"
$fresh = "F:\CD\PS2_TEST\stage7-reproduction"
```

Choose work directories outside the checkout. The first run verifies the inputs and reproduces the extended S5 ELF. Each case name specifies the arm, route, observer, field count and independent boot ID. Use one case for the reduced-cap renderer with S5.

```powershell
& $python -B campaign.py $work R123L-T1-light-1-1
& $python -B read7.py $work R123L-T1-light-1-1
& $python -B delivery.py $work R123L-T1-light-1-1
& $python -B audit7.py $work R123L-T1-light-1-1
```

For the controls, prepare these cases and reduce the collected runs in order.

```powershell
& $python -B campaign.py $work B-T1-light-1-1 B-T2-light-1-1
& $python -B campaign.py $work B-T2-trace-1-1 B-T2-resident-1-1 B-freeze-probe-1-1
& $python -B read7.py $work
& $python -B attribution.py $work
& $python -B delivery.py $work
& $python -B audit7.py $work B-T2-trace-1-1 B-T2-resident-1-1
```

The runner uses the Stage 6 wrapping Count clock and cadence. T1 is the full 9,780-pose legacy. T2 includes the stop and all 480 restart samples. T320 and T340 retain the original 1,500 indices. Circuit is three 3,660-pose loops. Only central and legacy film modes invoke diagnostic readback. Freeze repeats the reversal seven times without publication. T9 delays completion, cancels an active lease and forces one failed completion. Resident holds the exact 1,595,392-byte QGEOM payload after startup. Zero retains the camera and shared world but omits runtime terrain.

The compact series stores 64-bit deadlines, actual pose time, slot masks and timing deltas. Event 62 maps each new generation to slot, node, start and mask. The decoder checks all transitions and the submitted cost using those exact leases. Full detail adds timed admissions, grid acquisition, build, publication, donor, cancellation and disc events. Probe builds also count all query attempts, preserving the first eight detailed outcomes per frame and representative evaluation IDs. A sample is not a census of later denials. Cache events and per-scope self ticks cover the measured route. Arrays report overflow. RAM samples run after the loop clock and remain visible in actual periods.

## Renderer switches

R1 reserves the exact BBox part count and constructs those same parts in place. It reserves two stream runs per package and copies aligned quadwords in groups of four, with a tail and an unaligned fallback. The output arena and all original immutable span checks remain. R2 retains Baked streams for 720 renderer frames with a 131,072-qword active limit, choosing the oldest untouched entry with the existing eviction limit. The original two graveyard queues and bank-reader test still own pending storage. R12 combines them. R123 adds a trial with at most one recently unseen published bag per update, selected behind the current heading within 256 m. The 0.6 ms check is before each indivisible part, and the complete elapsed time remains in loop work.

```powershell
& $python -B campaign.py $work B-freeze-probe-1-1 R1-freeze-probe-1-1 R2-freeze-probe-1-1 R12-freeze-probe-1-1
```

## Delivery switches

P1 stores up to 64 cut-specific slot bounds and tests at most four further still-valid certificates during deferral. P2 keeps visible requests eligible through a cooldown, weighs age and demotes speculative work. P3 lets the existing builder start another atomic step until 486,605 ticks since preparation began, up from 126,812. None changes admission, ownership or final revalidation. A single runtime bit mask selects them. P123 selects the three flags and R123P123 also selects the renderer. The read service and payload layout are unchanged.

```powershell
& $python -B campaign.py $work P1-T2-light-1-1 P2-T2-light-1-1 P3-T2-light-1-1 P13-T2-light-1-1 P123-T2-light-1-1
```

## Integrated validation

The frozen design in [all7.py](all7.py) has 110 primary boots, including 26 for the memory follow-up. It includes the P123 interaction, the P3 follow-up and a separate long hold for the two renderer lifetimes. An X suffix selects the dwell adapter, with returns after 120 and 960 camera positions. Only its pose schedule differs. The main 183 s circuit remains unchanged. A short R123 verification uses a separate work directory.

```powershell
& $python -B all7.py $work
& $python -B all7.py $work --resume
& $python -B all7.py $work --offline
& $python -B all7.py $fresh --replay
```

The first invocation builds and boots any missing cases, checks existing receipts, then reduces all of the data. Resume also keeps finished offline output. Use it with unchanged inputs and scripts. Offline redoes the analyses without starting PCSX2. All three commands are alternatives. The last command builds and runs one 1,210-pose R123 trace in a separate directory.

The host scaling adapter in [scale7.py](scale7.py) retains the decision functions and checks every change using an independent ownership grid. Isolate a single pair with `python -B scale7.py $work B R123`. The table provider uses a constant rough patch. Only in this fixture, data completion is immediate or delayed six frames and hardware ticks are disabled. The additional 3,200-position hold checks whether a recurring split and merge is just a late convergence.

[quality.py](quality.py) compares the actual seven submissions with Stage 6 targets and two diagnostic ceilings. [memory7.py](memory7.py) pairs controls by frame and checks exact camera bits and binaries. [audit7.py](audit7.py) follows physical generations, world-space cuts, long holds, fault recovery and cross-build command semantics.

## Memory follow-up

With a 2 MiB active Baked cap, the live allocation samples fit but the paired allocator footprint exceeded 8 MiB. R123L changes only that cap to 98,304 qwords (1.5 MiB). L does not enlarge the terrain arena or lease table. Paired reserved bytes include allocator free space. The all-frame watermark difference is a separate measurement.

```powershell
& $python -B campaign.py $work R123L-T1-light-1-1 R123L-T1-zero-1-1 R123L-T2-light-1-1 R123L-central-film-1-1 R123L-legacy-film-1-1
& $python -B memory7.py $work R123L
```

## Packaging and inspection

After a completed main design and the one short clean replay, publish into an empty folder. The publisher verifies the input manifest, optical payloads, PINE checks, link command and archive hash, same-route cameras, paired controls, held outcomes and the replay's ordered surface history. Every inner ZIP has a separate SHA256SUMS. The top-level checksum lists cover the distributed files.

```powershell
& $python -B publish7.py $work $fresh "$work\publication"
```

| Evidence | Contents |
| --- | --- |
| [summary.json](results/summary.json) | Commit chain, tools, source hashes and each boot's binary identity, disc checksum, thresholds, delivery counts and timing distributions |
| [metadata.zip](results/metadata.zip) | Input hashes, per-build commands, actual link and replacement lists, guest receipts, configuration, target files, summaries, transactions, same-boot screenshots and audit results |
| [Raw control](results/raw-control.zip), [renderer](results/raw-renderer.zip), [trials](results/raw-trials.zip) | Original guest transfers with the same primary or fresh path prefix as the metadata |
| [Control series](results/series-control.zip), [renderer](results/series-renderer.zip), [trials](results/series-trials.zip) | Gzipped frame, event, cache, scope, lease, memory and episode tables |
| [validation.zip](results/validation.zip) | B2 comparison, owner-level RAM, quality panels and depth metrics, 8 km structural matrices, cut maps and extended hold histories |

The measurements use a single field. The rich flag adds 10 for ordinary collection, 20 for a frozen turn, 30 for a film, 100 for detailed events, 1,000 for resident payloads and 2,000 for the failure fixture. The long field carries P1, P2 and P3 as bits 0, 1 and 2. Each build directory depends on the generated source hash and actual linked archive. The SDK and BIOS paths recorded in invocations are evidence. The runner constructs fresh paths from the current environment.

For a new boot with the same switches, choose another numeric boot ID. A changed build needs a new work directory or a distinct ID. A failed or partial run never counts as a successful receipt. Avoid concurrent PCSX2 processes. Stage 7 does not use or change the closed Stage 6 publisher.

### Reading a trace

Join by boot and frame. Timing values in raw tables are Count ticks. The series includes slot bitmaps, camera words and the actual and scheduled clocks. Event 62 supplies the slot, generation, node and start plus mask. The decoder reconstructs every frame and exports canonical changes independently of generation. It checks the world partition, neighbouring levels, masks and actual submitted template counts. The memory table shows both heap use and free allocator space, cache ownership, geometry roles and stack samples.

Full events use 60 for admission, 61 for the lease's prior loaded bytes and state, 1 for reservation, 2 for grid acquisition, 3 for ready, 4 for publication, 5 for first draw, 6 for cancellation and 7 for CRC failure. Events 8 and 9 are physical issue and completion. Event 11 joins request sequence and lease. Events 52 and 53 record funding and resolution, 63 records release, 64 resident lookup, 65 the injected failed completion, 66 cancellation while pending and 67 prewarming. A read can be shared across grids. Missing exact-node fields in an episode can mean a finer contributor or data already present. The first compatible frame, deadline and outcome come from the complete draw series even in light mode.

In the probe files, scope values are self ticks. Per-key spans in cache.csv.gz describe one cache path and can include children. The scope totals and key spans are alternative views. The lookup sample is limited to eight outcomes per frame. An empty rank or evaluation field is not proof of no attempt. The occupation and final quality checks use the complete lease stream.
