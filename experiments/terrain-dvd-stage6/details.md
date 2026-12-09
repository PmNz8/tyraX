# Evidence for the Stage 6 DVD pilot

[Summary](report.md) · [Raw boots with internal checksums](results/measurements.zip) · [Comparison data and all image, payload and ELF IDs](results/summary.json)

## Provenance and boundaries

The checkout starts at `051d16f961f5b26baf110a2e38e22cdb8da02413` on `codex/quadtree-stage5-progress`. All 17 files in the local Stage 5 delivery ZIP (SHA-256 `9b458951caf911b77413d36e697ef05c50fe0f8fe82ab1ba5eb0eea89d7c14b7`) matched that publication. The runner is from `4193b1cb5667c16c3be14383fb7dc5c02d0b1c1d`, with PR #6 at `161efdc45e34ca39b1637fd2746aa00615eeba08` and frozen producer `775d87c9ff4035815e4fcbcd79c0be9b144552c6`.

The [137-input kit](../terrain-dvd/stage4/fixtures/inputs.json) has archive hash `4777f08ca44f754c63529e7a5ff8a20bb64d2beafb427e79ba4b2db6dde5dc68`. The three original extended ELFs reproduce the hashes in [run.py](run.py), including `b40aa056cf4431660e44db036924616ca7032709aa49fc69d3dbbf035c177a82` for S5. A0 remains the [separate unpaced stress record](../terrain-dvd-stage5/results/measurements.zip). No A0 clock samples entered A1, A2 or B.

The map remains 1,024 m square with 2 m sampling, the original collision and player, R16/G0 strips, 64 slots, 3 MiB arena, 15,000 visible triangle admission, original service limits, 60° FOV and 448 × 448 camera. All images booted from ISO9660 with the embedded entry verified through PINE and HostFS disabled. The host ran unlimited and software GS. The guest renderer used two buffers, NTSC and progressive 480p. No changes were made to packet sizes, the VU packer, masks, publication guards, TTL or DVD policy.

## Clock and ownership

Twelve vblank intervals before pose zero measured about 4,920,120 EE ticks each (16.68335 ms). A single schedule used 4,920,115 ticks per video interval on every arm. `timeline.hpp` accumulates unsigned Count increments at 294,912 ticks/ms in 64 bits. The largest observed sample gap in strict A1 was 580.70 ms including startup. Count wrapped four times, compared with two in A2. A pose is installed once, just before the camera assignment. An overrun beyond 0.10 ms shifts subsequent starts by that excess, with the original absolute deadlines intact. No additional updates run in the wait.

The clock starts at terrain startup. The scene load is also timed from the existing earlier scene boundary. After scene loading, the runner takes the slot snapshot and calibrates vblank. The pose-zero deadline is set after this initialization. A discarded bring-up run initialized before the scene read its configuration, which gave a zero period. It was excluded before comparison. The runner now fails that condition explicitly.

| Strict A1 | Scene / terrain init, ms | Terrain start to t0, ms | Maximum lateness, ms | Read start / finish relative to pose deadline, ms |
| --- | ---: | ---: | ---: | ---: |
| S2b64 | 896.574 / 894.793 | 1,108.577 | 0.02136 | 42.00013 / 42.35328 |
| S4 | 897.548 / 895.624 | 1,107.954 | 0.01770 | 42.00012 / 42.35325 |
| S5 | 897.890 / 896.139 | 1,108.001 | 0.01730 | 42.00015 / 42.35329 |

The 22 startup events include page 0, root generation 1 and the initial atomic split. All three snapshots contained 5 ready slots, 59 empty slots and 97,280 live geometry bytes. Quadrants 1–4 (generations 2–5) were published. The root remained cached. Page 0 was tagged, the other page invalid and no read active. `decoded/startup.json` retains the complete per-slot snapshots and the raw initialization events for each boot.

All 1,210 six-word cameras matched in all eight A boots. The 33.367 ms group missed the strict gate only after the shot, beginning at pose 1204 in S2b64. There were six late poses and one long interval. At 50.050 ms each arm reached pose 1188 at t0 + 59,459.398 ms and pose 1209 at t0 + 60,510.447 ms. Capture completion spread was 0.0000373 ms. Both A2 arms reached the reversal at t0 + 19,819.799 ms. The nominal speed fractions were 99.9911% and 99.9884%. Both ended with 21 shifted poses following one overrun, without a burst or skipped sample.

The internal frame limiter is off. `endFrame` flushes the **current** StaPip list and normally consumes the **previous** pipeline sequence before submitting the new bank. The flip hook records the rotating context and framebuffer address. In A the single capture then uses the existing `synchronizeFrame` path to finish the current job before reading `getPreviousRealFrameBuffer`. Generation 1309, context 0, its address, the final real flip target and the capture target agree for pose 1188. It is the current pose. In strict A1 the submitted sequences were 9700, 9677 and 9676 in arm order. The capture iteration has two flips, the subsequent iteration none. The row preserves the flip count and the last flip timestamp, so the intermediate flip has no standalone timestamp in that row. Handoff to display logic does not timestamp physical scanout.

A2 S4/S5 reached the real target at +18.074 / +18.614 ms and finished the read at +18.438 / +18.977 ms. The read itself took about 0.353 ms. These diagnostic delays are visible in the next period. The raw loop metric excludes the post-loop capture. The augmented payload preserves both clocks, including raw end-to-end periods, without moving capture waits to a different boot.

## Surface history

Every rich trace passed the inherited checks for complete coverage, 2:1, stitch masks, reservations and published costs. The mailbox reported no I/O or CRC error, and no buffer dropped an entry. This was normal playback without fault injection. Reference depth comes from the same frozen native heightfield and the existing [Stage 5 raster comparison](../terrain-dvd-stage5/depth.py). For the single actual pose it checks the camera and reconstructs the submitted cut, using the sky mask and both two-pixel silhouette bands. Of 128,321 near reference pixels, 126,962 were shared. S2b64 had 8,156 extra terrain pixels overall and S4/S5 had 8,157. The camera, capture and event time in each record come from a single guest payload.

In strict A1, S2b64 published its first split at 14 and S5 at 15. The first different operation in publication order was split 6 at 430 versus split 13 at 465. S4 first drew a different list from S5 at 242. The first different operation in their sequences was merge 9 at 655 versus merge 19 at 625. Later events explain the different cuts despite a common near score.

| Arm | Observed path to 1188 |
| --- | --- |
| S2b64 | Split 34 published at 763, 35 at 923, 33 at 1044 and 142 at 1062. At 1188 donor 142 had just been admitted for 135 and was still split. |
| S4 | Split 34 published at 774. At 1096 donor 35 merged for 33. The split of 33 was admitted at 1099 and published at 1126. At the turn 35 remained coarse and a merge of 146 was pending. |
| S5 | Split 34 published at 767, 35 at 987 and merge 146 at 1082. Split 33 reserved eight variants at 1090. Node 135 generation 203 received its grid at 1100, became ready at 1103 and appeared at publication 1124. Node 142 remained coarse. |

On S5, a merge of 34 reserved generation 209 at 1183. Disc sequence 32 read LBA 2702 for 32 sectors. The transfer completed at 1185, geometry was ready at 1188 and the transaction was cancelled at 1205. Its cancellation happened **after** the shot. At pose 1188 the independent target for 142 with mask 2 was met by S5 and by finer descendants in S2b64, and remained unmet in S4 through its exit at 1198. That 10-index episode is outside the persistent subset.

## Spatial deadlines

The independent budgeted oracle uses actual camera words, the original lead window, 15,000 triangles and the original strip topology. A need keeps its birth while the same node and edge requirement remains in the target. Retry, denial, donor operations and re-admission do not reset it. A drawn compatible node or visible finer coverage suffices. Each route generated 226 episodes, 123 persisting for at least 30 indices. Elapsed delivery runs from installation at birth to the end of the first frame with sufficient submitted detail. The ledger also keeps index and pose-to-pose latencies. All failures remain in the denominator.

| Route | Delivered / expired / still pending, persistent | Delivered within 30 indices | P95 of delivered only, ms |
| --- | ---: | ---: | ---: |
| A1 S2b64, three intervals | 42 / 78 / 3 | 32 | 18,431 |
| A1 S4, three intervals | 35 / 84 / 4 | 29 | 20,068 |
| A1 S5, three intervals | 36 / 84 / 3 | 29 | 20,035 |
| A2 S4 | 33 / 86 / 4 | 26 | 7,059 |
| A2 S5 | 36 / 84 / 3 | 29 | 6,959 |

Thirty indices allow 1,501.5 ms in strict A1. Only A2 tests the 500.5 ms game window, with the same 26 and 29 deliveries by elapsed time. Across all episode lengths, nominal S4 delivered 74, lost 140 and left 12 open. S5 delivered 85, lost 135 and left 6 open.

For the strict A1 window starting at 1128, 3 / 2 / 3 persistent overlaps were already served in S2b64 / S4 / S5. Of the 25 / 26 / 25 pending or new, 4 / 0 / 0 first received service. S2b64's first publication at 1142 gained visible target detail immediately. S4's at 1195 and S5's at 1209 supplied no immediate gain before the end. In A2, 2 / 3 were already served, followed by 0 / 0 first deliveries, despite publications at 1196 / 1209. Donor credit stays separate. For example, strict S5 merged 191 at 738 and gained detail with linked split 146 at 796. `progress.json` lists all qualifying links and actual gains against the prior cut. `continued` counts ongoing transactions. Deferred assessments carry no completed denial credit.

## Renderer attribution

The probe starts with `quiet/libtyra.a` (`174ad1161ec8916a67acb0c53cf701702682f55198fb6e84f1268cc6fc7a78d3`). It verifies all six replacement objects byte for byte before inserting probes, including the suppressed periodic arena report. Only these members change in the separate library `c60f677db6a06b90747f96bf112695bd2ebd30e9aceb26d773c0c82206aa9e50`. The probe ELF is `17d483bfbe4f20b8f16386ced087a97b914a9169129062ff3387135e7f5a8b4c`. The ordinary and probe build receipts include linker arguments. No extra flush, wait or capture runs in B.

The approach uses three intervals per index, including on the original restart curve through index 1080. Its nominal 40 m/s index curve therefore advances at about 13.32 m/s where velocity is constant. The same index still selects the original reversal. B1 runs normally through seven more iterations. B2 freezes the pose and suppresses terrain preparation only after the reversal. Renderer ownership, retirement and presentation continue normally.

| B1 counter or measured scope | Legacy 1188 | Restart 1080 |
| --- | ---: | ---: |
| Recording / StaPip list / bank | 1309 / 1190 / 1 | 1201 / 1082 / 1 |
| New sequence / completed previous | 9676 / 9660 | 8796 / 8784 |
| List entries, draws, markers | 43, 39, 4 | 29, 25, 4 |
| Terrain records / packages | 26,202 / 366 | 17,337 / 241 |
| BBox lookups, hits, fresh, recalculations | 35, 2, 33, 0 | 24, 5, 19, 0 |
| Packages covered by BBox lookups | 332 | 233 |
| Baked new keys / emitted block builds / hit paths | 33 / 319 / 5 | 20 / 193 / 6 |
| Retained new keys / ordinary block writes / hit copies | 33 / 320 / 0 | 18 / 178 / 0 |
| Packet sends / input qwords / native chain qwords | 11 / 2,482 / 1,508 | 7 / 1,462 / 882 |
| VU start or continue commands / VIF1 DMA starts | 354 / 1 | 229 / 1 |
| Replay inclusive, ms | 17.156 | 10.375 |
| Construct boxes / allocate Baked entries, ms | 3.874 / 0.422 | 2.255 / 0.257 |
| Bake blocks / close Baked bags, ms | 5.029 / 3.115 | 3.063 / 1.907 |
| Packet assembly self / queue submit self, ms | 1.023 / 1.812 | 0.563 / 1.022 |
| Cache cleanup / unbracketed residual, ms | 0.008 / 0.00174 | 0.005 / 0.00174 |

The packet path includes native chain construction and existing writeback. Command counts follow emitted live paths including cached REF runs. Scratch builds are counted separately. Submitted terrain packages precede renderer culling, and the renderer can also draw other objects. Retained block writes include ordinary formatting on the fallback path. They do not all allocate a retained cache entry. The Baked hit counter counts successful fast paths, which can reuse several packages. The raw cache ledger distinguishes exact lookup hits, new entries, refresh, re-key, eviction and expiry. A call returning without a recorded entry action remains unattributed.

The hierarchical timer subtracts child spans from each parent. `spans.csv.gz` retains inclusive and self ticks. The [summary table](report.md#where-did-endframe-go) uses self time only. Allocation and copying internal to a measured bracket remain in it, including immutable-span registration inside Baked close. About 0.970 / 0.730 ms remains in replay and draw work outside the more specific brackets. Unbracketed time alone understates that uncertainty. The existing VIF sequence loop, DMA and GIF waits and shared FINISH check measure EE blocking. FINISH can cover multiple units. The flip time overlaps the engine's own stall counter and is counted once, with throttling disabled.

B2 verifies the camera, published IDs and revision, ordered node IDs and masks, slot generations, content and box versions, stream addresses, records, package sizes and material pointers on every repeat. It compares an ordered hash of all recorded commands and checks for zero new publications. Immutable input slots retain their geometry. The two B2 windows both passed. On each first repeat Baked block builds fell to zero. A stable command count alone would miss this change.

Of 33 fresh legacy Baked entries, 11 returned after exact-key TTL expiry, 11 used a new key at a known address, and 11 used a first-observed address. Restart gave 4 / 5 / 11 of 20. No eviction or payload refresh explained these turn misses. All three TTLs remain 250 renderer frames. For an observed expiry at frame E the last touch is inferred at E−249 because the first decrement occurs in the touch frame. `cache.csv.gz` gives both the last-use frame's pose time and the exact expiry event time. One legacy Baked key was last used in 645, expired at 894, and returned at 1188. The observed interval from that pose start to expiry was 12,465.3 ms. No forced invalidation was used.

## Observer cost

One matching B1 legacy comparison removes the mask sweep, transaction log and renderer probes in the light control. All three builds retain the pose clock, planner counters, flip stamp and narrow draw keys.

| Instrumentation | Turn endFrame, ms | Turn loop work, ms | Post-start loop work sum, ms |
| --- | ---: | ---: | ---: |
| Light | 16.971 | 18.226 | 1,652.380 |
| Terrain history, quiet library | 16.974 | 18.381 | 1,805.560 |
| Terrain history and renderer probes | 17.182 | 18.580 | 1,809.367 |

The full observer adds 0.212 ms to turn `endFrame` and 0.354 ms to loop work against light. All three have the same 32 operations in order and the same turn draw hash, 19,136 triangles and 366 packages. Light and probe differ on 7 draw hashes and 16 publication-frame markers starting at 242. All 38 turn nodes, masks, slots, generations and box versions match. The builds use different memory addresses and 10 content stamps differ, so this is an observed overhead estimate. The restart quiet/probe pair also has different histories, with 31 / 32 publications by 1087 but the same turn draw hash. Individual events from those boots cannot explain a different boot's image.

The fresh B1 rerun reproduced the library, ELF, ISO, turn draw and 319 builds. Two content stamps differed by one (nodes 140 and 191), changing the ordered command hash. The exact-key comparison is confined to repeats **within** each B2 boot. No cross-boot identity of cache contents is assumed.

Each S5 guest reserves 483,400 bytes for the timeline and keys and 802,816 for the aligned image. The output allocation reserves another copy of both plus a 16-byte footer, even when B omits image transfer. QDR1 additionally uses 64 + 236×N bytes, plus 32 + 860×N + 24×24,576 bytes in rich mode or 16 + 76×N in light S5. The detailed renderer ledger adds 530,224 static bytes and the same amount in the output allocation. These are observer buffers, separate from terrain memory. Other code, stack and allocator overhead are outside this byte count. S2b64 uses a 464,040-byte timeline. The largest A event count was 1,997 of 24,576. The largest B ledger held 792 of 8,192. No startup, key, trace or span overflow was observed.

Loop work uses `clock_loop − paceWait`, retaining the nonblocking flip and every hardware wait. `endPeriodLessPacing` also includes inter-loop bookkeeping and, after an A shot, diagnostic capture. The light maximum on that broader boundary was 18.249 ms. Planner work is `(q_select + q_prepare − pl_service) / 294912`. Pose intervals, original deadlines, shifted lateness, raw waits, work-end ticks and readback are separate columns. No double subtraction is applied.
