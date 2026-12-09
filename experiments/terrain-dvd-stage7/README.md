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

See [status](status.md) for checkpoints.
