# Stage 7 · Renderer spikes and terrain delivery

**Keep R123L as an experimental renderer with S5. The complete system fails qualification.** The smaller cache fits the measured footprint and removes the observed 10 ms overruns. Total work increases and T1 loses some on-time deliveries. Keep the control available. R1 is the direct reduction in construction cost. R2 saves some rebuilding, while R3 moves work away from reversals. The planner changes expose a second limit in simultaneous leases. The system still misses the near-depth and delivery targets.

[Per-boot timing, delivery, cache, RAM and scale tables](results/tables.md) · [Manifest and distributions](results/summary.json) · [Reproduction](README.md) · [Evidence checksums](results/SHA256SUMS)

## Test boundaries

All console results here are PCSX2 2.8.2 measurements with software GS, ISO9660 and HostFS off. They do not measure a physical PS2 or HDD. The 8 km tests run the selector and store on a Windows host. The baseline is the complete S5 experiment at `a4d4b8598298a5d17ee71ec88640c18172d9ee13`. The available Stage 6 archive had no download suffix. Its 25 file members matched that checkout. The Stage 4 manifest verifies 137 inputs. The extended control ELF matched `b40aa056cf4431660e44db036924616ca7032709aa49fc69d3dbbf035c177a82`. The quiet archive matched `174ad1161ec8916a67acb0c53cf701702682f55198fb6e84f1268cc6fc7a78d3`. Each executable's link command selects its actual archive. Baseline renderer objects had to reproduce before replacement.

The world, player, collision, sample spacing, R16/G0, 60° FOV, 448 × 448 viewport, 64 leases, 3 MiB arena and 15,000-triangle admission rule are fixed. There is no map export, reduced view, invisible terrain update during pacing, new DMA drain or cache flush. Each independent boot has a separate receipt. Matching camera hashes cover every index of each route. Differences in timing and free-running planner history remain visible.

The 64-bit guest clock extends Count across wraps and checks twelve vblanks per boot. All measurements use 4,920,115 ticks per position, about 16.683 ms, with 294,912 ticks per ms. Work is the complete loop less explicit pacing. Late arrivals shift subsequent pacing without changing the saved absolute target or skipping positions. The period is the difference of successive actual pose timestamps. Statistics exclude index zero. The compact trace retains foreground and waiting time, recorded and displayed buffer generations, absolute due and actual pose times, completion offsets and the original draw and cut hashes. A full-period overrun and work above 10 ms are separate counters. The per-boot files also count periods more than 0.1 ms above nominal so ordinary timer noise is visible separately.

Planner work is `(select + prepare - service) / 294912`. Service wraps the existing I/O and geometry loop. Decode is timed expansion within it. Stream accounts for the rest of that service and the preceding poll. Existing look-ahead outside service remains in planner time. Update includes the terrain call and any earlier R3 preparation. The additional terrain-plus-end column charges the whole shared endFrame to terrain. The zero controls compare work at matching camera indices before taking quantiles. They retain the same game and executable. Scheduling changes and asynchronous work still make this an estimate. Existing waits measure EE blocking only.

The light observer has no image or detailed cache history. The diagnostic T1 transfer occupies 13,725,108 bytes versus 2,556,940 light. Boot 1 work sums were 13.918 versus 13.726 seconds. The corresponding T2 values were 3.398 versus 3.352 seconds and 3,477,148 versus 648,380 bytes. The diagnostic main peak was higher. The circuit also changed delivery history. Use the light runs for qualification, the detailed runs for causal evidence, and each film's own state for its images. Sampling runs after loop accounting and its time is reflected in the next period. No performance claim uses a readback run.

## Cold construction, reuse and prewarming

The B2-style test flies the full approach, reverses at 1188, then locks the surface and repeats the same pose seven times. Within each boot the camera, slots, generations, ordered draw, masks, record count and command hash remained identical. Across builds the turn had the same semantic signature, 39 bags, four markers, 43 commands, 354 launches, 19,136 triangles and 366 packages. All four builds traversed the same sequence of 33 published and 114 submitted states after collapsing adjacent repeats. Earlier changes landed at different indices on 18 frames between B and R1. The pre-turn BBox, Baked and retained creation and exit counts matched for this pair. Raw addresses and pointer-bearing command hashes differ between builds.

| Frozen diagnostic | First endFrame, ms | Median repeat, ms | Baked block builds | Scratch bytes | Copied bytes | Stamp hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B | 17.549 | 0.609 | 311 | 740,448 | 740,448 | 0 |
| R1 | 11.901 | 0.606 | 311 | 740,448 | 740,448 | 0 |
| R2 | 12.118 | 0.670 | 208 | 495,072 | 190,560 | 7 |
| R12 | 9.094 | 0.663 | 208 | 495,072 | 190,560 | 7 |

**R1 saved 5.648 ms** on identical cold block and byte counts. Exact part reservation and in-place construction preserved packet boundaries, coarse merges and culling. Box scan fell from 2.787 to 1.010 ms. Aligned quadword copies keep the original destination and immutable registration, with a tail and a fallback for unaligned input. Copy fell from 2.925 to 0.752 ms, block formatting self time from 2.166 to 0.768 ms and scratch from 3.073 to 2.564 ms. The output allocation and registration cost 0.137 and 0.038 ms in B. Removing their safeguards would attack a small component. No bounds were moved into the loader.

**R2 saved a further 2.807 ms** when added to R1 in this paired screen. It extends Baked retention from 250 to 720 renderer frames and limits active storage to 2 MiB. The return distance seen on the approach justified covering roughly 700 frames. Oldest untouched entries are eligible under the existing per-frame eviction bound. The two graveyards and immutable-reader checks still protect earlier work. BBox and retained entries keep their original lifetimes. R2 keeps the vertex, version, material and program distinctions. At B's turn, twelve exact post-expiry Baked entries represented 117 blocks, 276,288 copied bytes and 3.259 ms in the per-key spans. Thirteen first-observed addresses, five program or variant changes, two content or generation changes and one new mask caused the other new entries. R12 exchanged some expiry for pressure, including five misses after eviction. Savings from R1 and R2 interact. Their separate stand-alone deltas cannot be added.

**R3 spreads work across updates.** On light T1 boot 1, adding R3 to R12 reduced the reversal endFrame from 8.562 to 3.507 ms. It spent 218.56 ms earlier across the route. Total loop work rose from 13.754 to 13.939 s. On T2 endFrame at the turn fell from 5.773 to 2.482 ms at a cost of 40.96 ms of prewarming. The policy considers one recently unseen published bag behind the current heading within 256 m. It checks a 0.6 ms allowance before each indivisible stage. It never waits for cache preparation to publish. The 1,210-pose R123 trace recorded 102 attempts, 35 followed by submission of that generation within 180 positions, and 29 with no later submission before the trace ended. This is measured speculation. Earlier work cannot all be credited to that turn.

T4 adds a 120-frame and a 960-frame absence followed by a full rotation. B took 3.144 and 8.534 ms at the two returns. R12 took 2.257 and 5.772 ms. Both recorded 15 exact Baked TTL misses on the long return. R123 took 0.778 and 2.269 ms and recorded five such misses. The long pause exceeds 720 frames. Retention and prewarming do not pin geometry leases.

### Where the rest of the renderer time went

| Control probe, sums in ms | T1 | T2 | Circuit |
| --- | ---: | ---: | ---: |
| BBox lookup / allocation | 4.14 / 3.28 | 0.74 / 0.56 | 4.65 / 3.34 |
| BBox scan / coarse / recalc / sweep | 70.76 / 12.98 / 0.14 / 37.78 | 12.38 / 2.26 / 0.02 / 6.06 | 70.45 / 13.07 / 0.15 / 38.95 |
| Baked block self / scratch / copy | 71.48 / 108.75 / 101.52 | 13.22 / 19.58 / 18.27 | 79.53 / 118.50 / 110.74 |
| Arena allocation / registration / writeback | 5.27 / 2.02 / 24.31 | 0.95 / 0.27 / 5.98 | 5.94 / 2.18 / 27.36 |
| Retained lookup / build / sweep | 5.23 / 28.56 / 11.95 | 1.20 / 5.94 / 1.81 | 5.78 / 29.47 / 11.69 |
| EE submit / DMA wait / GIF wait | 691.30 / 0.80 / 1.60 | 186.12 / 0.20 / 0.48 | 652.06 / 0.89 / 1.77 |

The scope ledger uses exclusive ticks. The separate per-key spans include nested work and must not be added to them. B T1 copied 26,285,664 Baked bytes and wrote 425,200 retained command bytes. There were 90,180 stamp hits and zero direct retained hits in that trace. Retained storage is small but can coexist with Baked data. R12 recorded 267 direct retained hits. B T1 exact expiry misses accounted for 230 entries and 5,151,072 bytes. First-observed addresses accounted for 269 and 6,395,136 bytes. Program or variant changes at known addresses accounted for 514 and 11,486,016 bytes. These labels give the first distinguishing field. They do not imply that changing a program was unnecessary or that a newly observed address was new since power-on. Refresh and exit rows do not carry a second construction charge. The renderer log covers endFrame. Prewarming is recorded separately as an update duration and a generation event.

## Delivery and the storage control

A demand is an uninterrupted visible node and mask in the independent Stage 6 target. Changing masks ends the old episode. Rejection, reranking and retry preserve age. Compatibility follows the inherited same-node mask subset or submitted finer descendant test. The timer runs from the birth pose through the first compatible submission's frame end. Held means at least 30 observed positions. Late, expired and open held demands stay in the denominator. Short open tails cannot yet qualify. The details retain exact node hits, contributing descendants, first publication, lease and transaction IDs, reads, completion, timing and unsuccessful paths. A first-ranked ancestor is an observation of priority. It need not precede the first evaluation of a lower-ranked candidate.

| Source control | On time | Late | Expired | Open | Measured physical requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reversal, DVD | 29 / 123 | 7 | 84 | 3 | 27 |
| Reversal, resident | 27 / 123 | 8 | 85 | 3 | 0 |
| Restart, DVD | 58 / 392 | 6 | 325 | 3 | 23 |
| Restart, resident | 60 / 392 | 7 | 323 | 2 | 0 |

The resident control loaded the same 1,595,392-byte QGEOM before measurement and serviced the original offsets, range checks and CRC path. Terrain boot rose from about 0.898 to 8.837 s. It used 124 and 123 in-memory lookups respectively. The free scheduler could react to earlier completions. A two-demand change in opposite directions gives no evidence that faster storage alone would approach 95%. This is a minimum-latency source control with extra RAM.

On T2 the camera remains still from 1320 through 1919. After movement resumes, B first admits and publishes the split of node 13 at 1986. Eight variants are already ready. No new read is needed for this gain. The first later read is at 2125. The resident run first gains at 1984. The 66-frame gap before B's first gain is a selection or feasibility gap, separate from the already-resident publication. On T1 a merge at parent 139 starts at 1905 and publishes at 1908. Its beneficiary 136 runs from 1914 to 1944 and gains node 569. The donor gets no direct delivery credit.

The B T1 probe observed median and P95 published transaction spans of 25 and 38 positions inclusive. On T2 they were 24 and 36.1. Another active transaction accounted for 603.1 and 180.2 seconds of aggregate unresolved demand, slot pressure for 454.6 and 121.0, and a mismatched stitch or neighbour for 281.5 and 95.2. Direct disc exposure was 10.5 and 1.0 seconds. A position contributes at most one observed state to a single waiting need. Many needs can wait together, so these are demand-seconds. They are neither CPU time nor a proof that removing one condition frees the whole interval.

On T1 node 596 mask 0 existed from 4950 to 5443, was seen under evaluation at 4975 and received a lease at 5336. It never reached compatible submission. Node 767 in the same interval did not acquire a lease. T2 node 190 mask 0 waited from 1268 to 2001 with a different stitch requirement. The logs keep such failures. The per-frame sample preserves the first eight detailed query responses, the aggregate attempt count and representative journal IDs. Of 71,827 T1 attempts, 41,235 are outside that detail sample. Rank or unobserved, combined refusal flags and pending evaluations are distinct from a confirmed refusal. A continuing transaction is distinct from a journal resume.

The T1 and T2 probes saw hypothetical peaks of 70 and 69 leases, versus 64 actual slots. Maximum protected plus incoming bytes in those sampled transitions were 1,566,720 and 1,507,328, well below 3 MiB. The ledger reports the largest available span and total free space. There was no sampled arena refusal on these routes. This supports a descriptor bottleneck, with no evidence for a new packer or more speculative DVD traffic. Physical page reads took about 83 ms at P95. Existing look-ahead already scans later unread members of the admitted transaction. The trace assigns 655,360 T1 read bytes to subsequently cancelled jobs. A later page hit can still reuse those bytes.

## Selection and integration

| Trial | Decision and evidence |
| --- | --- |
| R1 | Keep the construction path. Same frozen bytes and block count, 5.648 ms saved. |
| R2 | Keep byte-bounded retention for testing with the smaller ceiling. The 2 MiB policy cut cold builds to 208 but the process footprint exceeded the RAM target. |
| R3 | Keep as a smoothing option. It reduces reversal cost, adds work and often prepares a generation that leaves without another draw. |
| P1 | Reject as a standalone solution. A 64-entry cache of cut-specific bounds and at most four alternate valid certificates cut T2 planner P99 to 1.100 ms. On-time delivery moved from 58 to 59. With P3 the count fell to 49. |
| P2 | Reject. Age and visible priority through cooldown yielded 59 on T2, with a higher planner tail. The full combination recurred during a long stationary host run. Removing P2 from that combination removed the cycle. |
| P3 | Retain only as an experiment. Increasing the preparation slice from 126,812 to 486,605 ticks between atomic expansions raised T2 on-time deliveries to 64 and total service to 89. Full work rose to about 3.93 s. Integration degraded the held camera. No extra speculative request policy was justified by the resident test. |

The initial comparison below uses two light starts per cell. Each pair reports successful on-time needs followed by the larger maximum work among those starts. The denominator is 1,867 on T1 and 392 on T2. The complete appendix also gives the independent confirmation boots.

| Arm | T1 on time | T1 worst, ms | T2 on time | T2 worst, ms |
| --- | ---: | ---: | ---: | ---: |
| B | 400, 413 | 18.334 | 58, 58 | 11.376 |
| R123 | 403, 403 | 5.486 | 58, 58 | 4.290 |
| P123 | 456, 456 | 18.925 | 72, 72 | 9.602 |
| R123P123 | 445, 451 | 5.586 | 46, 72 | 5.578 |
| P3 | 412, 412 | 19.073 | 64, 64 | 9.986 |
| R123P3 | 412, 412 | 6.675 | 64, 64 | 5.553 |

On T2 the poorer R123P123 start first differs from P123 in the timing of a published state at index 38. The first different operation in order is a merge of parent 141 at 723 versus parent 36 at 758. It then uses 39 versus 41 measured reads. The other start follows P123's operation order. There is no field overrun here. The interaction is sensitive to scheduler history even at matching nominal pace. The extra probe reproduces 46. The combined T1 and T2 probes shortened median published jobs from 25 and 24 positions to 10 and 9. After that change, slot limits dominate unresolved demand at 557.1 and 174.7 demand-seconds. Faster individual jobs alone cannot overcome transition pressure.

In the 3,200-step host hold at 500 m, P123 with the renderer-independent host adapter returned to ten canonical states and published 90 or 82 times in the last 1,600 steps with immediate or delayed data. B, P13 and P3 remained at one state with zero such publications. This is a persistent regression. The P3-only follow-up also increased T1's integrated triangle maximum to 20,096 and changed the held view from 0.00013 to 0.53130 m. It receives no production recommendation despite its modest T2 delivery gain.

## Seven views

The RGB readback, pose words, cut, active masks, recording generation and timestamps come from the same boot. The two central and legacy film schedules are kept outside the timing runs. The images use the actual previous real framebuffer after checking its address and generation. Depth is reconstructed from each submitted terrain list using its own R16 grids and stitch templates, the inherited camera and sky test and the frozen native meshes. It is not a readback of GS depth. A missing reference pixel may be caused by silhouette or representation changes. Independent cell ownership, neighbouring depth and exact mask tests check cracks structurally.

B, R123 and R123L have identical submitted node masks and identical RGB hashes at all seven poses. The table gives the common actual values. The oracle uses the Stage 6 60-position motion projection and 15,000 visible triangles with transition checks from the root. The triangle-only comparison removes only the two storage limits. The finest comparison uses the full-resolution grid in the same visibility region without admission. All surfaces and per-mask counts are in the appendix.

| Frame | Actual near P95, m | Actual triangles / packages | Missing near / beyond both silhouettes | Target P95, m | Target triangles | Transition slots, target / triangle-only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1088 | 0.56344 | 5,544 / 116 | 0 / 0 | 0.54737 | 6,520 | 63 / 111 |
| 1092 | 0.56234 | 5,544 / 116 | 0 / 0 | 0.00010 | 8,064 | 62 / 104 |
| 1096 | 0.53130 | 5,544 / 116 | 0 / 0 | 0.00009 | 8,064 | 62 / 109 |
| 1104 | 0.44728 | 5,032 / 108 | 0 / 0 | 0.00009 | 7,560 | 63 / 112 |
| 1696 | 0.00013 | 7,568 / 152 | 0 / 0 | 0.00009 | 8,064 | 62 / 109 |
| 1188 | 0.83818 | 19,136 / 366 | 1,359 / 483 | 0.00063 | 13,568 | 61 / 83 |
| 1980 | 0.83818 | 19,104 / 369 | 1,359 / 483 | 0.00063 | 13,568 | 61 / 83 |

All seven finest and triangle-only near-depth estimates are below 0.001 m. The 2 m sampling interval alone does not explain the error. At 1088 the greedy bounded target misses, while the triangle-only target needs 111 concurrent slots in its simulated construction. This is evidence about one heuristic. It is not an optimality proof. At six poses the bounded target meets the depth threshold and has no near gaps. Reaching it from the evolving live state can still require different protected leases. On the reversals the actual image loses 1,359 near pixels, of which 483 are outside both two-pixel silhouette bands. Thus both transition feasibility and timely delivery matter. The R123P3 held camera loses the one passing actual view.

[Control reversal panel](results/B-1188.png) · [Reduced-cap reversal panel](results/R123L-1188.png). Top row from left to right shows the GS image, native reference depth, submitted depth and coverage. Pink is missing, amber is extra. The bottom row shows bounded target, triangle-only and finest depth followed by the submitted near-error map. Green is within 0.10 m, amber is above and pink is missing.

The visible triangle test governs admission. A new camera pose can expose more geometry. On the first B T1 run every one of seven excursions began on an unchanged cut. Position 1188 revealed 19,136 triangles, followed by 61 consecutive over-budget poses. Other excursions began at 1980, 2335, 2385, 5958, 6750 and 6801. Across its three starts B exceeded admission on 174–186 frames and R123 on 176–185. No chunk was removed just to force the metric below the threshold.

## Final comparison at the 1.5 MiB limit

The 2 MiB active allowance failed the reserved-memory test. R123L changes only that allowance to 98,304 quadwords. It keeps R1, the 720-frame retention window, R3 and the S5 planner. Two further independent starts with P3 confirmed the trade. R123LP3 delivered 412 and 412 on time on T1, and 65 and 64 on T2. Maximum work was 6.657 and 5.527 ms respectively. The T1 peak reached 20,096 triangles again. R123L alone delivered 397, 400 and 397 on T1 and 58 in each of the three T2 runs. Given the earlier image regression with P3 and the additional T1 work, we keep the S5 planner.

| Route and starts per arm | Worst work B → R123L, ms | Worst planner P99 / max R123L, ms | Total work B → R123L, s | On time B → R123L / held |
| --- | ---: | ---: | ---: | ---: |
| T1 × 3 | 18.334 → 6.043 | 1.177 / 1.294 | 41.226 → 41.487 | 1,213 → 1,194 / 5,601 |
| T2 × 3 | 11.376 → 4.537 | 1.274 / 1.393 | 10.056 → 10.121 | 174 → 174 / 1,176 |
| T3 at 19.98 m/s × 2 | 5.591 → 4.298 | 1.182 / 1.245 | 4.355 → 4.407 | 34 → 34 / 418 |
| T3 at 39.96 m/s × 2 | 11.375 → 4.556 | 1.304 / 1.400 | 4.492 → 4.516 | 62 → 62 / 584 |
| T4–T8 × 2 | 9.239 → 3.896 | 1.016 / 1.142 | 27.661 → 28.205 | 518 → 624 / 2,372 |

### All 12 light boots per arm

| Measure | B | R123L |
| --- | ---: | ---: |
| Work P50 / P95 / P99 / max, ms | 1.361 / 1.871 / 2.595 / 18.334 | 1.392 / 1.877 / 2.290 / 6.043 |
| Work above 10 ms | 25 / 64,488 (0.0388%) | 0 / 64,488 |
| Work above 16.683 ms | 7 / 64,488 (0.0109%) | 0 / 64,488 |
| Maximum actual period, ms | 18.356 | 16.712 |
| Update plus endFrame P99 / max, ms | 2.527 / 18.267 | 2.217 / 5.975 |
| Planner P99 / max, ms | 1.201 / 1.400 | 1.196 / 1.400 |
| Total work, s | 87.790 | 88.737 |
| On time / held | 2,001 / 10,151 (19.71%) | 2,088 / 10,151 (20.57%) |
| Late / expired / still open | 410 / 7,665 / 75 | 436 / 7,552 / 75 |
| Above 15,000 triangles | 562 | 539 |

Strictly more than 4,920,115 ticks elapsed between 30,655 pairs of poses in B (47.54%) and 30,851 in R123L (47.84%). This includes one-tick differences. The P99 periods were 16.6872 and 16.6865 ms. By frame index alone 2,013 and 2,100 needs would count as on time, 12 too many in each arm.

The totals weight every recorded position or demand equally, including repetitions. The gain comes from the circuit. T1 loses 19 deliveries and neither restart nor speed route improves. Time spent in the complete loop rises by 1.08%. At position 1188 on the first light start, endFrame fell from 16.712 to 4.663 ms. R123L spent 231.93 ms on advance preparation through that T1 run and 1.377 s across the twelve runs, peaking at 0.422 ms per frame. No period exceeded nominal by 0.1 ms in the finalist. All 539 triangle excesses occurred on T1, with 176, 187 and 176 frames, seven excursions per boot and a longest run of 61. The worst conditional planner P99 was 1.397 ms on frames with abandoned work at the higher T3 speed.

In the detailed T1, T2 and circuit probes, respectively, 199 of 818, 10 of 146 and 144 of 469 prewarm attempts had a matching submission within 180 positions. Another 418, 115 and 254 had no later submission before measurement ended. No sampled preparation exceeded its allowance. These counts track generations and cannot guarantee reuse of the prepared packet. The main observed delay remains another active transaction, accounting for 552.9, 180.5 and 508.0 demand-seconds. Slot bounds account for 464.9, 120.7 and 174.9. Median time to publication was 25, 24 and 22 positions. On T2 the first gain was again at 1986 with no read until 2125. Sampled hypothetical lease peaks were 70, 69 and 70. This is a reason to address feasible transitions and transaction duration together.

### Motion, stationary states and recovery

T4's 120- and 960-position absences yielded 0.776 and 2.268 ms endFrame in R123L. At the long return five exact Baked expiries accounted for 42 rebuilt blocks and 102,912 copied bytes. The separate long absence exceeds the largest retention window. Each T8 boot repeats the same 3,660 camera poses three times in about 183.168 s. All camera words matched across laps. The first R123L light boot visited five published cuts and four submitted lists on its first T5 boundary segment. At the corner both stayed at one. Inside a cell there was one cut and three draws. Rotation in place gave 52 draws with the same cut. T6's high segment produced 28 cuts and 77 draws. Across the T7 edge and altitude segment the figures were 47 and 210. Direction and altitude affect the submitted set even when the cell is fixed.

The stationary test compares ordered runs of canonical node and mask sets, independent of slot and generation. Neither B nor R123L revisited a departed cut during any of the three 540-position holds in either light circuit boot. The finalist ended these holds with unchanged runs of 15, 26 and 25 positions. This alone would be weak evidence of convergence. The T2 halt ended with the same cut for 506 positions in all six light boots. The longer host hold below tests delayed recurrence. Returns during motion are retained in the log. The partition, adjacency, mask, generation and submitted triangle checks passed throughout the collected runs.

For T9, request 2 issued at 71, the transaction cancelled at 72, and a delayed failed completion arrived at 76. Request 3 retried the same range at 77 and succeeded at 82. The decoder checks this ordering against the physical generation and checks that no ready, publication or draw of that generation predates recovery or survives slot reuse. Slot 22 passed from generation 23 to 77 at 326 in B and 327 in R123 and R123L. Each trace contains 139 later publication member events. No stale publication or deadlock appeared. The injected delay and failure are excluded from the timing population.

## Memory

Pair each light boot with a zero-terrain run of the same executable and camera. At every 32nd frame, around the turn and at each lap end, record live heap, free allocator space, available system RAM, arena occupancy and renderer ownership. Add the charged ELF symbols and the stack watermark at instrumented points. The allocator high-water series also covers unsampled frames. The envelope charges the entire process peak above the smallest sampled live control heap, plus symbols and observed stack depth. This allows for free space and different allocation histories. It cannot prove a hard bound on stack depth or resolve every shared allocation. The diagnostic histories, images, in-memory DVD payload and shared benchmark observer are separate costs.

| Arm and route | Highest paired live with stack, bytes | Highest paired reserved, bytes | Process envelope, bytes |
| --- | ---: | ---: | ---: |
| B T1 | 7,824,794 | 8,045,354 | 8,159,922 |
| R123 T1 | 8,008,650 | 8,710,506 | 8,821,970 |
| R123L T1 | 7,568,538 | 8,030,570 | 8,142,034 |
| R123L T2 | 7,385,546 | 7,661,738 | 7,773,026 |
| R123L circuit | 7,436,298 | 7,956,842 | 8,069,170 |

The 2 MiB policy exceeded 8,388,608 bytes once allocator slack was included. This is why the campaign tested a 512 KiB reduction. The worst measured paired reservation with the smaller ceiling is 7.66 MiB and the envelope is 7.765 MiB. The per-boot ledgers include unrounded measurements and the zero-terrain work deltas. They cover T1, T2 and the long circuit. T3 has light heap and arena samples but no separate matched zero boot.

At the R123L T1 live peak, boot 2 position 4000, the process used 12,285,228 heap bytes versus 6,373,884 in the control. Available RAM fell by the same 5,911,344 bytes. Add 1,642,746 charged ELF bytes and 14,448 observed stack bytes for 7,568,538. The following entries partition those first two amounts.

| Owner | Bytes | Contents |
| --- | ---: | --- |
| Collision | 1,052,676 | Frozen 513 × 513 float grid |
| Store | 245,384 | 83,456 for slots with grids, 131,072 for two I/O pages, 30,848 other store bytes and 8 guard bytes |
| Edge and strip templates | 72,720 | Static topology |
| Other terrain static | 79,382 | Includes proof cache, journal, queues and 512 bytes of warm history |
| Terrain and enclosing generated code | 192,584 | Charged even in the same-ELF comparison |
| Arena | 3,145,728 | Full reservation, including all free, active, pending and protected subranges |
| Catalog | 109,200 | 1,365 entries at 80 bytes |
| Renderer heap delta | 2,647,412 | Matched BBox, streams, stamps, retained data, scratch and tables |
| Remaining heap delta | 9,004 | Includes unassigned costs and allocator overhead |

Existing shared renderer symbols account for another 245,904 text and 93,402 static bytes in both arms of the paired comparison. They are reported separately. At the same live peak the absolute cache sample included 1,551,072 active stream bytes, 187,260 awaiting safe release, 8,941 retained, 300,624 boxes, 528,420 stamps and 57,984 scratch. Matching the zero control removes shared use from the table. The highest active stream sample reached exactly 1,572,864 bytes. Incoming geometry peaked at 194,560 sampled bytes on the circuit. Retired geometry peaked at 186,368 bytes on T1. Both are inside the arena. No sampled arena refusal occurred in the paired finalist boots.

Both R123L circuit starts ended their three laps with live totals of 7,347,978, 7,359,898 and 7,363,562 bytes. Reservations were 7,870,826, 7,956,842 and 7,928,170. Geometry awaiting release was zero at each endpoint. Renderer graveyards held 20,188, 20,188 and 30,556 bytes. The cut history recorded 1,424 slot replacements and 1,108 address reuses per boot, with a queue peak of ten. Live usage rose by 15,584 bytes over two lap boundaries while reservations fell on the final lap. No unbounded accumulation was observed over this interval. Three laps cannot exclude slower growth.

## T10 · Structural scale

The host adapter ran 20 conditions for each of six arms, 1,280 positions per condition plus two 3,200-position holds per arm. The adaptive selector and store run against a uniform rough test provider. Completion is immediate or six steps late. The independent verifier checks the full leaf partition and 2:1 balance at every change. The host excludes the console renderer and real I/O. There was no complete large optical image among the inputs.

| Side at fixed 512 m radius, 30 m AGL, immediate | Logical nodes | Peak visits | Peak metadata reads | Smallest tile at the hold | Leaves needed for the near 32 m tile |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1,024 m | 1,365 | 390 | 1,657 | 32 m | 43 |
| 4,096 m | 21,845 | 422 | 1,799 | 64 m | 79 |
| 8,192 m | 87,381 | 438 | 1,770 | 128 m | 97 |

B and R123L share S5's structural behavior. At 8,192 m with 4,096 m radius, 30 m AGL and immediate data, maxima were 438 visits, 419 child tests, 1,254 neighbour tests, 16,692 hash probes, 1,814 metadata reads and 496 misses. The 128-entry metadata cache uses 10,752 bytes. No table exceeded 443 occupied keys in that case. The largest evaluation had eight atoms and two frames deferred work across the run. The queue rose from zero to eight with delayed data. At 500 m AGL there were at most 186 visits and 828 or 832 metadata reads. The appendix includes both 4,000 and 4,096 m radii. Coarse coverage persisted. In the 1 km extended hold the finalist last changed at 518 and 608 for the two latencies, with a single state and zero publications over the last 1,600 steps.

Near detail fails at scale. At 1119 in the large 30 m immediate case all 13 candidates hit the slot constraint with an empty queue, 58 leaves and 64 occupied slots. Forcing only the path to the tile under the stopped camera at (−100, 100) and splitting coarser neighbours until 2:1 holds requires 97 leaves for a 32 m tile. A 64 m tile needs 64 leaves before retaining the pinned root. A 128 m tile needs 52. Reducing the radius to 512 m still produced no 32 m tile. This structural limit applies to this location and full-world coverage contract. Changing far priority alone cannot satisfy that local requirement in 64 slots.

## Qualification

| Target | Decision | Evidence for R123L |
| --- | --- | --- |
| Planner P99 ≤ 1 ms and max ≤ 2 ms | Fails P99, passes maximum | Worst route P99 1.304 ms, maximum 1.400 ms. Abandoned work is expensive on the fast route. |
| Complete work ≤ 10 ms after start | Pass in the measured light boots | Maximum 6.043 ms. No field-length work overrun. The period still includes pacing jitter. |
| Terrain ≤ 8 MiB | Within observed budget | Peak paired reservation 8,030,570 bytes, envelope 8,142,034. Limited stack and owner sampling prevent an unconditional bound. |
| At least 95% of held needs in 30 fields | Fail | 20.57%. The largest observed wait is another active transaction, with slot pressure close behind on T1. |
| Near P95 ≤ 0.10 m and required coverage in seven views | Fail | One passing view. Worst 0.83818 m. Two reversals have missing near pixels beyond both silhouette bands. |
| Visible triangles ≤ 15,000 | Fail as a hard cap | Admission preserved. Maximum 19,136 and 539 over-budget positions. |
| Stability and scale | Recovery and bounded structures observed, near detail fails | T9 recovered. No recurrent held cut in the finalist. Long-loop memory stayed bounded during the test. The 8 km world retained coarse coverage but lacked the near 32 m leaf. |

The most promising isolated change is R1. The combined renderer is a measured smoothing option with costs in total work, speculative preparation and T1 delivery. No planner replacement passed the joint checks. At the two T3 speeds, the first light finalist boots published 37 and 33 changes and reached queues of ten and eight. Their P95 delays among successes were 4,798 and 2,534 ms, with just 34 of 418 and 62 of 584 on time across both starts. On the T1 probe the leading wait for 568 failed deadlines was another transaction and for 413 it was slots. Of 68 donors, 63 linked to a beneficiary and 21 links produced a measured gain. The corresponding T2 figures were 148 and 96 missed deadlines, six donors, six links and two gains. Remaining categories, including unexplained or unsampled responses, are in each delivery ledger.

## Delivery check

The [runner](all7.py) verified the saved design of 110 boots and 554,210 positions. The [publisher](publish7.py) also checked a single independent 1,210-pose R123 trace from an empty work directory and a clean checkout of integration commit `3e78da7d90f09b9c25e38a2bf8ae44e52c9f52e6`. This was the changed renderer before the smaller cap. It exercised the non-stock library and the full lead-in to 1188. The input kit, library, ELF, ISO, all camera bits, all ordered published and submitted surfaces, and 29 of 123 on-time deliveries matched. Timing equality was not required. The reduced-cap variant has its own independent confirmation boots in the main design.

See the [status](status.md) for early failed attempts and the [README](README.md) for commands, switches and evidence layout. The [manifest](results/summary.json) records per-boot identities, configuration, build hashes, input and tool hashes, thresholds and distributions. Raw transfers and decoded series have individual checksums. No physical-console, HDD or 4 km optical-rendering qualification is claimed.
