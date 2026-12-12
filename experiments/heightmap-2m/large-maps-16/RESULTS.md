# H2 stage 16 · Settlements at flight speed

**Use C16b for play.** At 96 m above ground, the market reads as a cluster about a kilometre out in a clear view. At 1,051 m the GS still shows pixels from all 18 buildings. At 1,661 m a single four-pixel remnant survives. Closer in, all 25 model families have three authored levels. On the 790.8 m control route the additional mean frame time over B15 is 0.147 ms at 20 m/s and 0.126 ms at 40 m/s. The four visible C16b overruns and the inherited northwest terrain pressure remain open.

![Measured market visibility by distance and added cost of forcing each tier](results/settlements16.svg)

[Build and replay](RESUME.md) · [Design and screening](README.md) · [Source and disc identities](results/SOURCES.json) · [Per-run settings and trace digests](results/RUNS.json)

## Baseline and scope

Before implementation, a clean reconstruction of [PR #23](https://github.com/PmNz8/tyraX/pull/23) at `befd4d45560ebbf0e5ffb9e7b4daafd3409279b9` verified its measured source `6ae84a1b076f968878f043728c4ff8d357ac4533`. Both EE programs and all DVD sectors matched. The ordinary DVD ran with HostFS and ELF override disabled. The PAD control reached 29,300 updates, 3 animation clips, 16 buildings, 51 terrain slots and 132 distinct page reads observed in flight. Separate timed flights averaged 6.913 and 7.645 ms. See [the gate receipt](results/gate.json).

The [source comparison](results/inherited16.json) covers all 12 new configurations and their B15 parents. The map is 32,768 m square. Terrain stays at 2 m finest spacing, 4,096 m horizon, 7,168 triangles, per-frame M1, the existing selector, morphing and contact, and the same DVD page stream. Both ordinary discs support live play. Timed runs use the ELF override and HostFS for configuration and trace files. They still fetch the terrain pages through the optical path. The profile uses nominal EE settings in PCSX2. The host can run uncapped. No physical PS2 was available.

## What changed

B15 used 170 fixed sites, a single detail level and a range near 170 m. C16b has 236 lots in 30 settlements. [The asset audit](results/models.json) checks every triangle corner and texture coordinate in 75 GLB and OBJ pairs. There are 3,960 / 1,935 / 478 triangles across one copy of each family. Origins and floor planes stay shared. A lossless indexed atlas, packed FP32 coordinate references, group rejection and reuse of unchanged spans keep the library resident. No model file is opened during flight.

The [catalogue](results/catalogues/anchored.json) controls thresholds by projected importance. Distances are to the joint box. Entry bounds across models are 76–174 m, 228–518 m and 1,188–1,700 m. Exit ranges grow by 10%, 10% and 5%. An independent [conservative search](results/envelope16/anchored-3584-catalogue.json) closed 370,049 camera cells at 3,584 triangles. No qualified update invoked the emergency reduction or drop path. Recompute that bound if a scene or threshold changes.

Short screens covered scalar expansion, aligned loads, relocation in both directions, deferred submission, cache and hysteresis controls, thresholds, placement and encoding. The first span optimization preserved 68/68 native captures and cut peak approach preparation from 1.181 to 0.296 ms. Access lanes removed 9 and 157 obstructed sight lines. Packing saved 41,856 bytes without disturbing 110/110 frames. [Timings](results/screen16.csv) · [Movement](results/shifts.json) · [Thresholds](results/schemes16.csv) · [Lanes](results/lanes16.csv)

The initial C16a long trip revealed gaps at two distant foundations. The windmill at site 45 reached 1.6454 m. C16b translates 13 groups rigidly and fits each skirt to the entire footprint over seven terrain grids through 128 m. Exterior decoration has no general building collision. Away from the tested lanes a player can fly through a wall. [Earlier gaps](results/returnChecks16.json) · [All 1,652 site/grid checks](results/foundation16.json) · [C16a retained separately](results/pilot16.json)

## Comparable frame times

The following table draws on 22 triplets with identical camera, character, actual terrain, requested terrain and triangle count at 23,348 steps. Each triplet shares the same disc. The two short repeats use B15 and C16b media respectively. Custom routes hold their first 150 updates for admission. Those updates remain in the full tables. Times are EE milliseconds from update start through release and panel handling before the blocking flip. Percentiles use individual samples. Lost presentations are estimated from complete flip intervals against 1001/60 ms. Step zero has no prior interval.

| Route | Matched | B15 mean | Dragon only | C16b mean | P95 | P99 | Max | Over period / lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 m/s | 4,744 | 6.952 | 6.711 | 7.099 | 8.349 | 9.223 | 22.685 | 1 / 1 |
| 40 m/s | 2,374 | 7.656 | 7.419 | 7.782 | 9.036 | 9.891 | 12.381 | 0 / 0 |
| First village | 170 | 6.199 | 5.941 | 6.724 | 6.882 | 7.528 | 7.703 | 0 / 0 |
| Market | 210 | 6.734 | 6.665 | 7.212 | 7.354 | 7.656 | 7.931 | 0 / 0 |
| Valley | 130 | 4.843 | 4.675 | 5.242 | 5.690 | 6.063 | 6.357 | 0 / 0 |
| Dense | 1,260 | 7.950 | 7.671 | 8.602 | 9.774 | 10.142 | 10.786 | 0 / 0 |
| 96 m flight | 3,960 | 6.257 | 6.147 | 6.585 | 7.502 | 9.239 | 11.359 | 0 / 0 |
| Approach and retreat | 2,320 | 7.220 | 7.002 | 7.689 | 8.685 | 9.157 | 9.899 | 0 / 0 |
| Landing | 930 | 7.404 | 7.152 | 7.602 | 9.390 | 10.162 | 10.844 | 0 / 0 |
| Short reversals | 660 | 7.003 | 6.737 | 7.672 | 8.487 | 8.798 | 34.142 | 1 / 2 |

[Match counts](results/matched16.csv) · [All routes](results/routes16.csv) · [Three arms and phase distributions](results/breakdown16.csv) · [Paired changes](results/effect16.csv) · [Extreme differences](results/largest16.csv)

With 18 buildings forced to one level, each row covers 420 matched updates in two orders. The 2,295 / 1,175 / 310 triangles required 6 / 3 / 1 building batches. C16b added 0.712 / 0.358 / 0.107 ms over the same trial program with terrain and dragon. In the fixed valley comparison with 260 matched updates, 170 m submitted 5 buildings for +0.243 ms. C16b submitted 51 for +0.503 ms. A uniform 2,100 m test submitted 77 for +0.681 ms. [Tier and range controls](results/isolated16.csv)

## Renderer and rare waits

The complete visible full-scene timing population covers 52 runs per build. C16b has 115,251 updates, mean / P95 / P99 / max of 6.966 / 8.996 / 10.089 / 37.515 ms and four over-period frames costing six presentation periods. B15 has 115,252 updates, 6.818 / 8.852 / 10.007 / 17.206 ms and one overrun costing one period. The single-frame count difference reflects admission timing. At P99, C16b leaves about 6.59 ms to the next period. This is statistical headroom. There is no guarantee of a locked refresh rate.

| C16b visible, ms | Mean | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: |
| Group and site selection | 0.031 | 0.081 | 0.088 | 0.099 |
| Preparation and relocation | 0.016 | 0.039 | 0.169 | 0.504 |
| Village submission and deferred flush | 0.193 | 0.653 | 0.819 | 1.057 |
| Combined village path | 0.239 | 0.784 | 0.994 | 1.467 |
| Combined on 1,254 steps with tier switches | 0.726 | 1.195 | 1.285 | 1.467 |
| Combined on 48,321 steps with no submission | 0.007 | 0.008 | 0.016 | 0.026 |

Mean service deltas versus buildings off were 0.003 / 0.228 / 0.528 / 0.716 ms for 0 / 1–16 / 17–48 / over 48 submissions on matched routes. Work follows triangle count as well as building count. The heaviest geometry step had 3,219 triangles in 71 buildings, taking 8.825 ms total. Peak direct building cost occurred elsewhere, on the 40 m/s return with 3,101 triangles in 68 buildings, total 8.009 ms. The 74-building peak took 9.528 ms with 2,957 triangles. [Peak coordinates](results/outliers16.json)

Scene initialization averaged 0.135 ms with buildings and 0.122 ms with the dragon alone. This clock surrounds `scene.init` after the embedded scene is in memory. All 36 first nonempty lists fell during admission or preparation. The worst cold fill used 1.562 ms in preparation and 3.006 ms in total for 69 rebuilt sites. [Initialization](results/init16.json) · [First populated step](results/cold16.csv)

| Renderer measure | B15 mean | B15 max | C16b mean | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Batches for buildings | 0.6588 | 2 | 1.8389 | 6 | 7 | 8 |
| Queue entries | 14.9335 | 20 | 16.1685 | 22 | 24 | 26 |
| Terrain submit, ms | 1.5306 | 2.3131 | 1.5305 | 2.0153 | 2.1333 | 2.3127 |
| Model submit, ms | 0.2352 | 0.5521 | 0.3619 | 0.8241 | 0.9916 | 1.2308 |
| Model release, ms | 0.0031 | 0.0170 | 0.0051 | 0.0129 | 0.0154 | 0.0276 |
| Queue drain, ms | 0.0056 | 0.0254 | 0.0059 | 0.0054 | 0.0254 | 0.0255 |
| Alignment, ms | 0.1458 | 9.2007 | 0.1568 | 0.4129 | 0.7725 | 30.1778 |
| Streaming service, ms | 0.1132 | 0.7932 | 0.1144 | 0.1326 | 0.2023 | 0.7970 |

These are EE observations of overlapping EE, VIF, VU and GS work. Village submission is part of model submission. Selection and preparation are part of object CPU time. No standalone VU or GS clock is inferred. Packet counters disabled in this profile cannot measure DMA bytes.

The four full-scene overruns were speed20 k341, south40 k2106, northeast40 k3110 and the market reversals k621. The respective align waits were 15.20, 15.50, 30.18 and 27.28 ms. No read, list change or rebuild occurred in those steps. The northeast case had zero submissions. Within the 23,348 matched updates, B15 / off / C16b had 0 / 4 / 2 overruns. No tier-switch frame exceeded 11.36 ms. Long synchronization waits also occurred on admission screens. Across all 121,066 full-scene updates per build, including preparation and panels, B15 had 12 overruns and 5 lost periods, C16b 12 and 8. Keep the existing fences. This profile times the complete `align3D` call. [Stage 15](../large-maps-15/results/gs15.json) used a separate FINISH probe.

[All timing populations](results/strata16.csv) · [Individual incidents](results/waits16.csv) · [Initial updates](results/openingSpikes16.csv) · [Every route and phase](results/phases16.csv)

### Independent replay of the four visible overruns

The six repeat routes used fresh builds on another drive and the same PCSX2 2.8.2 executable, CPU, GS, boot options, profile and corresponding DVD hash. EE cycle rate and skip were zero, fast CDVD was off and the profile retained threaded and instant VU1. There was no readback or concurrent campaign workload. Each event matched the same camera, actor, terrain triangles, active and requested cuts and building list for two consecutive steps. Outside the alignment call the EE counters matched **to the tick** in all four cases, as did the village cost. The difference in measured service time was entirely within `align3D`.

| Event | First service | Repeat | First align | Repeat align | EE ticks outside align, both runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 m/s q1 k341 | 22.685 | 7.570 | 15.198 | 0.083 | 2,208,070 |
| South 40 k2106 | 24.340 | 8.903 | 15.504 | 0.067 | 2,605,921 |
| Northeast 40 k3110 | 37.515 | 7.481 | 30.178 | 0.143 | 2,163,910 |
| Market reversals k621 | 34.142 | 6.918 | 27.283 | 0.059 | 2,022,797 |

No overrun or lost presentation occurred on the 13,894 visible steps of these repeats. A shorter 7.31 ms alignment wait still appeared on the southern flight. These runs are deliberately separate from the campaign statistics. The observations weaken a deterministic LOD-work explanation and are compatible with timing variability in emulation. The counter includes waiting for prior asynchronous work. Neither the host scheduler, emulator timing, GS backpressure nor game scheduling has been isolated. A comparable hardware trace would be needed before assigning a cause or promising a hardware result.

[Unrounded counters and controls](results/recoveredSteps16.csv) · [Six independent runs](results/recoveredRuns16.csv) · [Step 341 across both discs and controls](results/step341.csv)

## Visible geometry and stability

A depth-coded atlas changes only the village colour lookup. The private evidence also has ordinary captures at the same camera. The capture uses a separate aligned 448 × 16 RGBA band after the flip, keeping both live terrain banks intact. Timed runs disable readback. A marker must be opaque, satisfy the colour-bin checks and identify a submitted site. Across 528 sampled views, 4,393,217 opaque building pixels were classified. Another 1,579 candidates at mixed edges were excluded. The 11 distance pairs require an ordinary colour change at every decoded pixel. The largest opaque difference outside the mask was two codes on 17 samples on the dragon in the nearest shot.

| Level | Submitted per visible timing step | Max sites | Mean triangles | Max triangles | Submitted / seen in 429 linked images |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 1.145 | 13 | 153.8 | 1,859 | 2.746 / 2.564 |
| 1 | 3.208 | 22 | 218.6 | 1,320 | 5.977 / 5.492 |
| 2 | 15.292 | 60 | 273.0 | 1,042 | 26.592 / 22.942 |

Level maxima occur at different steps. Visibility uses a separate sample of settlement routes. Of the 505 marker frames on those routes, 40 were in the lead-in and 36 missed the strict timing match. Link the remaining 429 frames to a timing run only when two consecutive camera and actor poses, actual and planned cuts, and the complete building lists match. The mean is 31.0 visible out of 35.3 submitted. Sites with zero identified pixels account for 12.2% of submissions and 9.2% of their triangles. The strongest dense sample has 64 visible of 74 submitted. The 96 m route averages 42.5 of 46.9 and 6.2 settlements with any pixels. Requiring at least three surviving buildings and 50 pixels per group leaves 3.9 groups on average, up to 6. This is a descriptive proxy for recognition, specific to the art and camera.

[Per-frame pixel counts](results/depth16.csv) · [Linked timing and visibility](results/linked16.csv) · [Sampled sight lines](results/visibility16.json)

A second depth-coded run holds the view and hides the dragon. In 504 matched frames, 2,406 of 18,643 submissions originally had no marked samples. Hiding the actor uncovered 521 of those occurrences and 170,943 pixels. It never erased or reassigned an existing opaque building sample. Landing k240 had a different active terrain cut and was excluded. The independent camera rays sampled 466 zero-pixel occurrences. All 59 blocked only by ground and all 228 blocked only by another structure remained hidden. All 68 with open rays became visible without the actor, as did 13 of the 111 mixed cases. The tests cover the chosen vertices and centroids. A point ray alone cannot predict pixel coverage. [Depth controls](results/cover16.json) · [Per-frame comparison](results/coverFrames16.csv) · [Sampled targets](results/coverRays16.csv)

At the 11 fixed poses, distance means the 3D camera-to-market-centre distance. The oblique approach and altitude make it different from the route name and the nearest-box LOD test. In the 448 × 448 colour images, roofs separate from towers on the approach and the distant lines of houses read as villages. Around 1.2 km, isolated light roofs are easier to distinguish than their shape. The repeating ground texture makes tiny silhouettes hard to separate from the slope. The last few pixels are a poor indicator of a village. [Native mask dimensions](results/range16.csv) · [Ordinary colour versus off, B15 and 2,100 m](results/readable16.csv)

At 1,051 / 1,213 / 1,434 / 1,661 / 1,947 m, the market covers 135 / 85 / 44 / 4 / 0 pixels. Of these, 126 / 77 / 42 / 4 / 0 change at least one colour channel by 32 levels relative to the dragon-only image. Extending all draws to 2,100 m adds 17 / 26 / 27 / 38 / 38 submissions and changes 38 / 60 / 70 / 100 / 94 pixels at that threshold **over the entire frame**. In the 1,661 m comparison it restores a line of small pale marks. The far group is difficult to identify without a reference. A coverage search for that alternative closes with 3,840 triangles and is inconclusive at 3,584 and 3,712. This does not demonstrate a runtime overflow. The higher allowance would use another 24 KiB just for position and UV vectors. [Range bounds](results/reachBound16.json)

Forced detail clarifies why both near tiers matter. From 95 m, LOD1 and LOD2 change 724 and 4,776 high-contrast pixels relative to LOD0 on the same 17 submissions. LOD1 retains most window colours while LOD2 simplifies façades and towers. By 668 m, the corresponding differences are 23 and 128 pixels across 18 submissions. These are isolated comparisons. In play each building has its own distance test. [Photograph and tier receipts](results/readable16.json)

The [independent replay](results/continuity16.json) checks 28,571,576 decisions on the 121,066 full-scene updates. A full double-precision camera differs in three decisions within 0.69 mm of a boundary. Rounding just the eye coordinates to FP32 as in the guest gives zero differences. No step skips a level, no consecutive three-step sequence switches tiers and immediately switches back, and the list stays stable across all 16,587 repeated camera steps, 5,328 of them with buildings.

There were 1,281 individual tier events on 1,254 visible steps. Including the entry phase brings the event count to 1,297. There was one isolated submission at the frustum edge. The windmill at site 45 entered for one update during the controller route at k485. The closest projected vertex was 2.19 pixels outside the left edge. A capture matching the list and pose at k484–486 confirmed zero ID pixels at k485. [Single-update probe](results/edge16.json) · [Selection per route](results/continuity16.csv)

The optical transition control changes only the selected level on a switching frame. All 282 exposures match over two steps. The mean / P95 / P99 / peak numbers of pixels changing by at least 32 in any RGB channel are 14.42 / 50.85 / 75.95 / 85 out of 200,704. Any change peaks at 533 pixels. The 101 reach events average 2.79 strong pixels and peak at 10. The 67 near transitions peak at 80 and the 111 middle-to-far transitions at 85. Three cases contain several types of change. Roof and tower details can still change in one update. No geometric crossfade is used. [Transition pairs](results/switch16.csv) · [Distribution and worst frames](results/contrast16.json)

## DVD and ground checks

For each full-scene build the complete 52-run optical trace has 1,929 issues, 36,427,776 bytes, 1,851 installs, 77 stale completions and one intentional invalid read on the fault route. No missing or pending page remains at the end. The same 12 visible requested moves were withheld by the entry latch in each build. This includes one step at the start of each long flight. For short q1 at 20 m/s the reveal is k90 in B15 and k91 with or without the C16b houses. Movement starts at k181 in all three. No asset paging occurs for the settlements.

| Return route | Distance | Read / installed | Evictions | Reread / reused | Mean / P95 / P99 / max in ms |
| --- | ---: | ---: | ---: | ---: | --- |
| 20 m/s | 6,464 m | 185 / 182 | 131 | 65 / 65 | 6.935 / 7.995 / 8.560 / 10.910 |
| 40 m/s | 6,464 m | 185 / 182 | 131 | 65 / 65 | 7.569 / 8.698 / 9.312 / 10.625 |
| East 40 m/s | 6,464 m | 113 / 102 | 51 | 24 / 24 | 7.339 / 8.815 / 9.565 / 11.790 |

All 154 returning pages appear in recorded active cuts before the slot is overwritten. Sparse long-route telemetry directly observes the pre-issue demand list for 7, 24 and 3 of those chains. The other chains use the actual issue, completion, slot generation and active-cut evidence. No overrun or lost presentation on these visible routes. All 256 stopped updates at each end pass G95. [Optical totals](results/optical16.csv) · [Readmission chains](results/chains16.csv) · [Travel details](results/journeys16.json) · [Admission](results/entry16.csv)

The G95 test checks the requested geometric detail, actual hit, availability, presentation and vertical error against the reference. At least 95% of the reference hits must pass. There are 9,180/9,180 high-view passes, minimum 95.226%, and 31,055/31,055 passes at the eight boundaries, minimum 98.911%. Another 135 boundary frames have no reference hit. All 17,395 scored full-scene settlement views and 2,747 recorded long-flight samples pass. The independent stricter M1 result stays at 5,413/9,180 high-view passes. The deliberately overloaded terrain-only control fails 115 of 460 scored steps in both builds. [All denominators](results/geometry16.csv) · [Independent source identities](results/audit16.json)

Fifteen verification runs checked 2,389,051 guest triangles. The reconstructed grids after triangle limiting contained 9,754,796 triangles across 485 frames, including faces outside the view. Their 14,594,012 paired edges and 76,364 boundary edges account for every triangle side, with zero area error. Across the complete evaluation the largest seam difference was 0.0306 mm, height-witness difference 0.0611 mm and contact discrepancy 0.0039 mm. On 44 routes the pose check reconstructed 65,121 poses and 18,689,727 vertices. Thirteen sampled poses dipped below zero by up to 0.831 mm. None exceeded 3 mm or left the camera frame.

**Topology correction.** An independent replay without a ray cache exposed 15 incorrect edge counts in revision `e4c479f8`. A diagnostic that measures the effect of removing the triangle limit sometimes left the uncapped grid in memory. Thirteen samples were in the overload test, one in NW40 and one in high orbit. The [per-frame checks](results/boundTopology16.json) now reconstruct the selected grid from each trace, verify the guest vertices and count edges before running that diagnostic. Repeating the reconstruction after the diagnostic reproduced the selected coordinates for all 20 pressure samples. G95, the original traces, timings and release binaries are unchanged.

Across 18 routes, 22,416 consecutive-pose matches had zero difference in the measured maximum inter-frame ground displacement. The match keys round the two poses to four decimal places. The 48 × 48 screen probes cover depths through 800 m. Refining selected peaks and neighbours to 144 × 144 gives 2.8031 px for NW40 and 2.7333 px in high orbit, identical in both builds. Those are existing changes of the rendered terrain surface. The building anchors stay fixed. [Motion, foundations and pose checks](results/spatial16.json) · [Topology](results/topology16.csv)

The 9,894,516 foundation intersections show no exposed sampled point. All 387 in-frame misses were hidden by intervening terrain. The route set reached 219 distinct buildings. All 236 were also checked offline over the seven source levels. No tested sight line from the chase camera to the dragon centre hit a house. [A separate clearance check](results/clearance16.json) uses the sphere enclosing every animation and all 708 mesh boxes on every visible full-scene time step. It leaves at least 0.386 m for the actor and 1.743 m for the camera, including numeric allowances. These results apply to the sampled positions.

The **10 ms terrain budget still fails in the northwest**. With both scene components off, the 20 m/s comparison gives 201 / 13,074 over budget in B15 and 227 / 13,075 in C16b. At 40 m/s the counts are 233 and 205 over 7,875 in each. All 102 pressure entries (70 at 20 m/s and 32 at 40 m/s) exceed 10 ms in each build. Mean C16b entry service is 11.337 / 11.672 ms. No visible terrain-only NW step missed the presentation period. The short terrain-only C16b routes peak at 9.385 / 9.983 ms. [Pressure states](results/nw16.csv) · [Matched frames](results/nwPairs16.json)

| Visible terrain control | Steps | Mean | P95 | P99 | Max | Over 10 ms | Over period / lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B15 · 20 m/s | 4,744 | 6.348 | 7.585 | 8.393 | 9.203 | 0 | 0 / 0 |
| C16b · 20 m/s | 4,744 | 6.336 | 7.585 | 8.438 | 9.385 | 0 | 0 / 0 |
| B15 · 40 m/s | 2,374 | 7.050 | 8.174 | 8.923 | 9.840 | 0 | 0 / 0 |
| C16b · 40 m/s | 2,374 | 7.033 | 8.154 | 8.920 | 9.983 | 0 | 0 / 0 |
| B15 · NW 20 m/s | 13,074 | 5.976 | 9.321 | 10.254 | 16.363 | 201 | 0 / 0 |
| C16b · NW 20 m/s | 13,075 | 5.993 | 9.373 | 10.277 | 12.763 | 227 | 0 / 0 |
| B15 · NW 40 m/s | 7,875 | 6.124 | 9.732 | 10.506 | 14.910 | 233 | 0 / 0 |
| C16b · NW 40 m/s | 7,875 | 6.138 | 9.712 | 10.407 | 12.619 | 205 | 0 / 0 |
| B15 · All | 29,327 | 6.195 | 9.230 | 10.197 | 16.363 | 435 | 0 / 0 |
| C16b · All | 29,328 | 6.203 | 9.256 | 10.174 | 12.763 | 433 | 0 / 0 |

The last two rows also include the standalone stress and reserve cases. Including preparation and panels raises both terrain-only over-10 ms counts to 517 in 30,658 updates per build. Their all-step period overruns and missed presentations are 6 and 1 for B15, 8 and 2 for C16b. The main table and the [complete strata](results/strata16.json) keep those populations apart.

## Memory

Before choosing a variant, the [design allowance](README.md#incremental-allowance-fixed-before-rendering-trials) capped new EE usage at 256 KiB above the recorded 6,340,608-byte minimum process and required zero growth on the GS. The 58 allocation runs use PLAY configurations without trace or validation arrays. Figures below are bytes. EE process totals include the loaded image, BSS within that image, heap high-water mark and a full 131,072-byte stack allowance.

| Charge | B15 reference | B15 in this campaign | C16b | Limit | Spare |
| --- | ---: | ---: | ---: | ---: | ---: |
| Whole minimum EE process | 6,340,608 | 6,352,896 | 6,541,312 | 6,602,752 | 61,440 |
| Inherited terrain account | 4,184,813 | 4,188,909 | 4,188,909 | 4,499,327 | 310,418 |
| GS high water | 2,998,272 | 2,998,272 | 2,802,688 | 2,998,272 | 195,584 |

The common terrain-only executable peaks in the NW at 20 m/s. Its 4,188,909-byte charge includes 1,670,208 B of terrain BSS, 209,019 B linked, 66,564 B base, 532,480 B heap above the renderer and 1,710,638 B shared allowance. Count that reserve once. The terrain charge is a separate accounting view of the same process. The fresh minimum B15 peak occurred on NW20 and exceeds its historical measurement by 12 KiB. C16b peaks on the pressure route, 196 KiB above the reference and 184 KiB above the current B15 peak. On the *same* NW20 route it uses 6,496,256 B.

| Component | B15 measured | C16b measured | Change |
| --- | ---: | ---: | ---: |
| Embedded library | 873,920 | 753,512 | −120,408 |
| Scene object | 159,360 | 416,640 | +257,280 |
| Rest of image | 4,408,076 | 4,411,748 | +3,672 |
| Loaded image total | 5,441,356 | 5,581,900 | +140,544 |
| Heap peak | 780,468 | 828,340 | +47,872 |

C16b embeds 592,552 B for the actor, 72 B header, 78,264 B building meshes, 16,064 B for the sites and groups and 66,560 B for the indexed atlas and palette. The village stream uses 344,064 B for positions and UVs and 1,344 B overhead. The actor stream uses 54,912 B. The remaining 16,320 B of the scene object include transformation scratch, choices and history. Disabling buildings skips their submissions but retains the compiled storage. On the pressure route that control peaks at 6,443,008 B.

The GS starts with 2,457,600 B reserved. Terrain reaches 2,473,984 B, the actor adds 262,144 B and the village adds 66,560 B. This leaves 1,391,616 B within 4 MiB. On EE the difference from a 20 MiB net target is 14,430,208 B, with the separate 8 MiB reserve untouched. This difference is available to the rest of the future game under that accounting assumption.

[All 58 runs](results/memory16.csv) · [Ledger and allocator stages](results/memory16.json) · [Per-launch GS counters](results/vram16.json)

## Selection and recovery

C16b is the recommended disc. The earlier C16a disc left seven exposed foundation samples. The uniform 2,100 m range buys a few more distant marks at additional submission and stream cost. In dense scenes, culling every submission with zero samples would address only a fraction of the triangle work, and their visibility changes when the camera or dragon moves. A new occlusion system, longer draws and a rendering rewrite have little support in these measurements.

The next gameplay task is collision and camera handling around buildings away from the test lanes. Keep the existing tier set. If settlements need a recognizable outline beyond about 1.5 km, first test an impostor of **one whole group** against the 2,100 m reference. It would need a fixed layout, floor and pivot, transparent silhouettes at several azimuths and elevations, a scale reference, an atlas budget and a mask suitable for the existing depth test. The supplied meshes are enough for the present target. The test should include parallax, skyline contrast and hills cutting through the group.

The main [launch inventory](results/RUNS.json) covers 345 optical launches, including 146 timed runs, 15 additional geometry runs, 58 allocation runs and 7,480 raw exposures across all capture modes. The [pilot](results/pilot16.json) has a separate 370-launch archive. The [interruption log](results/INTERRUPTED.json) is empty for the selected campaign.

The owner delivery has a Polish report, flight guide and interactive offline page with 30 paired views, 11 fixed poses, four sets of forced detail, four transition examples and 13 H.264 movies. The comparison movies match the same two successive actor and terrain states in all 2,044 pairs. Clips sample every third or fourth simulation step at the simulation time scale. They cannot establish frame pacing. The [cross-check](results/checks16.json) ties the recorded streams, film hashes, frame counts and numerical tables together.

The [independent restore](results/rebuild16.json) used Git receipts at `c562e65b9c60fbc72903a39113730430168e2d38`, the owner kit and verified map inputs. It reproduced 58 EE programs and both discs. The C16b source revision is `47de9c55069e953f35d32b6c97e734bf2adaf316`. A separate [portable rebuild](results/portable16.json) used local map and compiler copies with a restricted search path and no Python site packages. Both release programs and the complete 1,485,963,264-byte disc matched again. The recovery procedure, required private files and hashes are in [RESUME.md](RESUME.md).

On the independent disc, the ordinary boot passed k900. The ordinary input sequence reached k29,280 with no lost holds, no axis disagreement and no rejected movement across 1,411 steady single-direction samples. It sampled 21 poses across three animation clips, up to 69 buildings, 51 terrain slots and 151 distinct in-flight page identifiers. The 35 native F8 screenshots are separate from the raw GS comparisons. HostFS, PINE and the ELF override were disabled. This route uses live keyboard-to-PAD feedback and is independent of the deterministic timing routes.
