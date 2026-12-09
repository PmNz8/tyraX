# Terrain DVD · Stage 7

This experiment tests the renderer and detail delivery from the [Stage 6 baseline](../terrain-dvd-stage6/README.md) at commit `a4d4b8598298a5d17ee71ec88640c18172d9ee13`. Keep the three neighboring experiments, including the 137-file Stage 4 kit. The legacy archive available here was named `terrain-dvd-stage6.zip`, SHA-256 `0bb209ca24bb5da8d49db2c3100f2b644c24d5671acd40ee7088f1a15073f934`.

Use the Windows prerequisites and environment variables from Stage 6. Run from this directory. Choose a work directory outside the checkout. The first run verifies the inputs and reproduces the extended S5 ELF. Each case name specifies the arm, route, observer, field count and independent boot ID.

```powershell
& $python -B campaign.py $work B-T1-light-1-1 B-T2-light-1-1
& $python -B campaign.py $work B-T2-trace-1-1 B-T2-resident-1-1 B-freeze-probe-1-1
& $python -B read7.py $work
& $python -B attribution.py $work
& $python -B delivery.py $work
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

The frozen design in [all7.py](all7.py) has 84 primary boots. It includes the P123 interaction, the P3 follow-up and a separate long hold for the two renderer lifetimes. An X suffix selects the dwell adapter, with returns after 120 and 960 camera positions. Only its pose schedule differs. The main 183 s circuit remains unchanged. The short verification uses a separate work directory.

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

See [status](status.md) for checkpoints.
