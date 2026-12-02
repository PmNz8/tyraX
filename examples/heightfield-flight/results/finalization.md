# Heightfield flight acceptance

These measurements describe the historical 384/128 configuration at 59337dc4. The [capacity follow-up](regression/capacity/README.md) records the wider views that changed the production limit.

The generated project boots from F5 with FP32/VU0 terrain, 384 logical tiles, 128 draw banks, 1× split distances, seven levels and full range. Distance and level controls work in flight. The scene and its ambience preset use a solid sky background. The compressed heightfield and bounds match the original bake.

## Gameplay after prewarm

PCSX2 2.8.2 Software GS ran the session-2 camera twice per rate, with four seconds of stationary prewarm and two 36-second laps. The reference used the terrain sources from `ff7f5334`. Both sides used the same freshly built engine and generated project with the dome off. Timing builds ran the full player, scene and HUD. Separate RAM builds sampled the allocator at allocation boundaries and frame ends and retained four phase summaries. Both used the same recorded camera. The times below cover the generated game's loop through `endFrame`.

| Route sampling | Gameplay frames | Mean frame, reference → final | Longest frame, reference → final | Peak EE RAM, reference → final |
|---|---:|---:|---:|---:|
| 30 Hz | 2,160 | 5.393 → 5.363 ms | 14.829 → 15.005 ms | 23,703,768 → 23,706,584 B |
| 60 Hz | 4,320 | 5.142 → 5.115 ms | 13.375 → 13.530 ms | 23,551,160 → 23,553,976 B |

Every gameplay frame met its 33.33 or 16.67 ms budget. At 60 Hz the first terrain preparation exceeded one frame budget on both builds. At the end of the second lap RAM was 256 B lower than the first at 30 Hz and 3,040 B higher at 60 Hz, matching the reference's changes exactly. Both peak differences were 2,816 B. The highest final reading was **22.608 MiB**. It includes the small measurement code. The ordinary F5 ELF and its RAM-measurement copy both had 706,524 B of BSS. The extra code and initialized data in the measurement ELF occupied 4,648 B. Neither ELF contained the old 1,996,800 B flight recorder or the 218,428 B heap-sample table.

In the separate terrain-only timing fixture the camera, selected patch signatures, triangle totals and all seven drawn-level counts matched on all 6,840 rows, including prewarm. The generated full game's per-lap triangle and LOD checksums also matched that fixture. Its 30/60 Hz workload peaks in the terrain-only fixture were 11.760/10.415 ms, compared with 11.870/10.488 ms in session 2.

## Image and ownership checks

- Both displayed framebuffers matched the earlier fixed captures. All 51 right-edge ground pixels at 0.75× and all 49 at 1× were present.
- With the sky dome off, the standard scene, the mixed scene, the 192/16 recycling control and the elevated horizon view matched the reference over their complete 448 × 448 images. Both runs hid the live profiler digits for this comparison and kept the LOD readout. The ordinary object changed 16,297 pixels between the standard and mixed views. [Elevated horizon view](../../../docs/img/heightfield-flight.png)
- The ordinary reset view submitted 11,008 triangles. The smaller pool rendered the same pixels and exercised 77 bank reassignments and five fences on its first draw.
- Clean engine and game builds retained the immediate framebuffer synchronization from `b6cb69bb` and the terrain-local whole-bag-cache policy from `ff7f5334`. Mutable terrain keeps the package and retained-command caches and its DMA ownership fences.

Fixed/MMI, GMC2, shadow/VIF16, compact grids, custom control, late VU1 morph, scheduling, prefetch and adaptive quality remained outside the playable sample. The EE reference, neutral tint and one-time scalar checks are available at the session-2 revision. All runtime results above come from PCSX2. Physical PS2 verification is pending.
