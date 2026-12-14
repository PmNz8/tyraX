# Ship Merlin with 51 slots

Merlin trades a small change in elevation for faster terrain updates. EE memory falls by 332,672 B and the optical world shrinks by 357,892,096 B. The larger cache saved nine reads in three return trips, with the same number of steps short of the planned grid count.

## Frame service

PCSX2 2.8.2, nominal EE clock, normal optical timing, 448 × 448, CP0 Count / 294,912 per millisecond. One period is 1001/60 ms. The acceptance runs use the same controls as the retained stage 21 results. The table excludes preparation, entry panels and image captures. A late step exceeds a period. Lost periods come from measured presentation intervals.

| Route | Build | Steps | Mean ms | P95 | P99 | Max | Late / lost |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full game, paired | Cirrus | 16,063 | 8.910 | 13.652 | 14.868 | 27.480 | 4 / 4 |
| | Merlin | 16,063 | 8.619 | 12.968 | 13.908 | 18.009 | 2 / 2 |
| Terrain only | Cirrus | 10,708 | 6.824 | 10.570 | 12.262 | 42.488 | 3 / 4 |
| | Merlin | 10,708 | 6.532 | 9.851 | 11.373 | 17.644 | 1 / 1 |
| Two demanding turns | Cirrus | 1,584 | 12.316 | 14.993 | 15.528 | 16.378 | 0 / 0 |
| | Merlin | 1,584 | 11.667 | 13.976 | 14.459 | 16.455 | 0 / 0 |

[Full timing table](results/times.csv) · [Component costs](results/costs.csv) · [Scene workload](results/scene.csv)

- Both paired full runs averaged 191.895 active grids. Mean terrain triangles rose from 5,476.83 to 5,478.59. Earlier reveal added 11 tail steps in two legacy routes. Including them gives 16,074 steps, mean 8.619 ms and P99 13.907 ms.
- The 40 m/s run improved from 8.728 to 8.408 ms on average. P99 at 96 / 176 / 256 m fell from 15.478 / 14.619 / 12.112 to 14.200 / 13.727 / 11.195 ms. Dive P99 fell from 11.117 to 10.715 ms. Terrain exceeded 10 ms **505 times**, down from 767.
- [Two late full steps](results/incidents.csv) remain over snow and the ridge. Entry is separate. Its longest Merlin step took 35.607 ms, including 31.403 ms at graphics synchronization. Entry lost six periods versus five for Cirrus. Emulator timing alone cannot establish the cause.

[Paired probes](results/probes.csv) run outside the acceptance campaign. They time dirty height updates after tint processing. Fresh grids include their envelopes. M1 includes moving seams. Bake includes both plus linkage and lighting. Pack includes culling, budget decisions and writing geometry. These times overlap.

| Mean per step (ms) | Fresh | M1 | Bake | Pack |
| --- | ---: | ---: | ---: | ---: |
| Straight, Cirrus | 0.092 | 0.277 | 0.881 | 2.682 |
| Straight, Merlin | 0.081 | 0.124 | 0.694 | 2.670 |
| Active pan at 176 m, Cirrus | 0.316 | 1.032 | 1.973 | 3.289 |
| Active pan at 176 m, Merlin | 0.281 | 0.453 | 1.336 | 3.281 |

The 274 active pan steps averaged 68.84 updated grids in both runs and 5,911.27 versus 5,911.24 triangles. [Raw CP0 ticks](results/m1-turn.csv) cover the entire 480-step sequence, including holds. The gain comes mainly from M1.

## Page service and memory

[Optical totals](results/stream.csv) include a whole-run population with startup. The full game requested 7,795 → 6,543 sectors (15,964,160 → 13,400,064 B). Both installed 588 pages with zero invalid reads and zero blocked replacements. Installation averaged 0.754 → 0.316 ms. Issue to first successful poll averaged 73.38 → 70.17 ms, including frame granularity. Its P99 stayed near 116.8 ms. The smaller transfer leaves most of the access time intact.

[Cache trials](results/cache.csv) cover 10,246 active steps per capacity. At 51 → 63 slots, evictions fell 54 → 22, reissued keys 16 → 7 and reinstalls 14 → 6. The queue was nonempty on 779 → 733 steps. Both had 15 steps below planned membership, an aggregate deficit of 82 grids and no movement holds. The larger cache would use 371,456 B more in the final game.

[Memory](results/memory.csv) uses the stripped load segment, 131,072 B stack and 782,324 B historical heap allowance. The total is 10,245,376 → **9,912,704 B** against 20 MiB with a separate 8 MiB project reserve. GS stays at 3,281,920 B of 4 MiB. A slot including tint and environment is 38,400 → 30,464 B. The grid pool grows by 62,272 B including alignment. The packed root saves 33,280 file bytes and adds a 66,564 B FP32 output buffer. Charging the cache, grid pool and root changes against the old core, without taking code savings, gives 3,849,521 B of 4,499,327 B. The slope mask belongs to fauna and is included in the EE total.

## Geometry and gameplay

The original 2 m lattice spans 0–841.5 m. [World and boundary checks](results/checks.csv) cover all 87,376 pages. A global 0–2,000 m scale bounds source rounding to 15.2591 mm. All 17 phases were observed. On 17,257 EE grids the largest arithmetic difference versus quantized FP32 was 0.0611 mm or less. The independent replay of original Cirrus heights matched its EE grid values. No Merlin sample escaped its envelope. All repeated XZ vertices in the 390,123 submitted triangles agreed exactly.

[Sampled G95](results/quality.csv) uses the stage 1 ray tracer with the camera's FOV, original FP32 first hits, resident pages and the 48-square stage 13 geometry rule. A hit needs suitable spacing, a shown surface, and vertical error at most the greater of 0.25 m and 0.8% of horizontal distance. Replacing just the heights with original FP32 at identical poses, phases and cuts gave **the same passing hit count on every Merlin view**. Two of 90 fell below 95% because of coarse spacing over the village at 176 m. The minimum was 93.88%. Cirrus had five misses in 88 separately sampled views. Different reveal times prevent interpreting that difference as an improvement. The observer tests the cover and shared edges. Vertex continuity is checked separately on actual submissions.

The first version changed 762 ground habitat choices at the slope cutoff. The final L2 mask restores the original decision. Both selectors then agreed on all ground and bird homes. All 5,590 building foot probes remained below native terrain. Across 7,261 scenery anchors, native support changed by at most 14.76 mm. [Hunts and flight](results/play.csv) retained the same catch IDs, the 256 m cap, the horizontal speed limit and all nine modes.

One campaign was followed by [nine targeted retests](results/retests.csv) for L2 delivery, hunting and flight. The table uses those replacements and keeps unaffected results. Capacity trials, M1 probes and geometry witnesses precede the habitat fix. Its scope is the L2 metadata, page installation and ground animal selector. The final ELF sizes include it.

[Standalone DVD](results/disc.csv) reported 3,024 steps, two catches, a powered climb to 256 m, dive and landing, with no late steps, lost periods or invalid pages. A single clean rebuild matched both ISO and ELF SHA-256 values and booted separately. Both used the retail program on disc with HostFS disabled. Physical PS2 timing and optical drive behavior remain unverified.
