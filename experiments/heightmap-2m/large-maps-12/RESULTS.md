# Stage 12 measured decision

**Decision 3. Retain the faster stage 12 play build for further work, with a reproducible geometric coverage limitation near the eastern boundary.**

All paired short and long full-scene mean service times improved. The 6464 m returns read the same optical pages and completed with drained I/O. The minimal full process peaked at 6,262,784 B, 8,192 B above stage 11. Terrain peaked at 4,085,412 B with the shared reserve. GS peaked at 2,998,272 B. All 7,118 controlled terrain-only B updates stayed within 10 ms. The main full-scene B long 40 m/s pair lost one refresh. The independent held-out border route passed 462 of 951 visible updates in each arm.

The timer and minimal execution use the same scene, projection, optical inputs and phase rules. Values below cover the controlled portions. The per-run appendices retain preparation, all outliers, logger classes and actual frame intervals.

| Route · m/s | Build | Frames | Mean ms | Median | P95 | P99 | Maximum | Over | Lost refreshes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Short 20 | A | 7116 | 7.219 | 7.170 | 8.225 | 8.787 | 9.692 | 0 | 0 |
| Short 20 | B | 7116 | 7.016 | 6.991 | 8.043 | 8.718 | 10.585 | 0 | 0 |
| Short 40 | A | 3561 | 7.806 | 7.840 | 8.722 | 9.408 | 10.321 | 0 | 0 |
| Short 40 | B | 3561 | 7.668 | 7.672 | 8.634 | 9.330 | 10.210 | 0 | 0 |
| Long return 20 | A | 39110 | 6.962 | 6.898 | 7.845 | 8.391 | 10.344 | 0 | 0 |
| Long return 20 | B | 39110 | 6.776 | 6.754 | 7.634 | 8.227 | 10.229 | 0 | 0 |
| Long return 40 | A | 19738 | 7.518 | 7.538 | 8.402 | 8.995 | 10.582 | 0 | 0 |
| Long return 40 | B | 19737 | 7.373 | 7.367 | 8.300 | 8.915 | 16.949 | 1 | 1 |
| Terrain only 20 | A | 4744 | 6.619 | 6.551 | 7.726 | 8.399 | 14.636 | 1 | 0 |
| Terrain only 20 | B | 4744 | 6.427 | 6.414 | 7.557 | 8.308 | 9.110 | 0 | 0 |
| Terrain only 40 | A | 2374 | 7.216 | 7.263 | 8.211 | 8.946 | 10.092 | 1 | 0 |
| Terrain only 40 | B | 2374 | 7.074 | 7.056 | 8.127 | 8.861 | 9.910 | 0 | 0 |

## Evidence

The full-speed incident had a 10.114 ms align wait, a 16.949 ms service and a 33.367 ms presentation interval. Three same-position peers performed the same geometry and packets with no optical activity and 0.102–0.298 ms alignment. A separate instrumented flight caught a 7.967 ms FINISH wait with both guest clocks agreeing, empty sampled GIF/VIF FIFOs and inactive VIF1 DMA. Only disabling MTVU removed all waits over 0.25 ms in two short diagnostic runs, compared with 301 in the two nominal runs including preparation. The 34.787 ms historical event remains causally unresolved. The nominal release keeps its fences and original emulator settings.

The two exploration sites passed every visible update, 920/920 on the slope and 927/927 on the ridge. Known difficult entry passed 726/726. The withheld border missed on 489/951 visible updates in each arm, including the final 256. At rest it passed 1,111/1,235 reference hits with 68 active nodes and 13 slots. On failing visible updates, 52,173 misses were classified as coarse spacing and 17,782 as unavailable source data. The same-camera control and independent cuts preserve the historical quality denominator. At −37°, geometric coverage passed 800/800 and full phase 206/800. Sampled terrain height changes at fixed XZ remained below 0.147 pixel there. Stationary building anchors had zero drift and the camera checks found no clipped actor at playable pitch.

The standalone DVD accepted 30 mapped keyboard edges through its ordinary emulated pad, changed flight speed and position and reached frame 900. A detailed 278.94 m session recorded all four clips, release and reapplication, independent look and a first 0.334 m move on the update after reveal. The minimal full process flew a 2936.64 m return with 31 evictions and parked 19.06 m from its start. The earlier visibility-only negative control recorded zero delivered edges and zero movement. A human-operated physical analog pad and a physical PS2 were outside the measured exposure.

See [every measured source and executable](results/SOURCES.json), [paired times](results/pairs.json), [matched incidents](results/matched-incidents.json), [memory](results/memory.json), [quality checks](results/checks.json), [selected release](results/release.json) and [portable reproduction](RESUME.md).

There are 122 serial launches and 7 private GS sequences. Physical PS2 and a human-operated analog controller remain unmeasured.

A fresh extraction produced the identical playable ELF and complete optical image. The packaged raw pivot trace independently reproduced 180/180 geometric passes. [Reproduction evidence](results/replay.json)
