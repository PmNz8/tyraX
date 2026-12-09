# H2 Stage 2 | Resident 2 m terrain

**Accept the compact selector for this experiment.** Full work with geomorphing fell by 43.2% on average. All 64,488 scored updates took less than 10 ms in PCSX2. The selected surfaces, motion and images matched H2 in the comparisons below. The same local depth and silhouette errors remain visible against the complete source.

[Play, reproduce or resume](README.md) | [Tables and outliers](TABLES.md) | [Timing and memory data](results/summary.json) | [Visual data](results/visual.json) | [Raw evidence](results/measurements.zip) | [Manifest](results/manifest.json)

## Decision

|Condition|Status|Evidence and scope|
|---|---|---|
|Original H2 source, data and settings|Pass|Frozen H2 at 5a818eec, verified inputs and 51 parent receipts, two matching ISO hashes and equivalent current controls.|
|Identity of the supplied transport ZIP|Unresolved|The named archive was unavailable. The [checkpoint](README.md#frozen-inputs) gives the expected container hash and the verified source used.|
|Full work at most 10 ms with morphing|Pass|12 independent compact boots. Worst update 8.894 ms. Zero overruns on every route.|
|Rebuild P99 at most 1 ms, maximum at most 2 ms|Pass|Worst route P99 0.966 ms and maximum 1.151 ms on T320.|
|Terrain envelope at most 105% of H2|Pass|4,370,834 B against 4,414,310 B, down 43,476 B. The limit is 4,635,025.5 B.|
|No regression in detail, transitions or coverage|Pass in sampled comparisons|Identical primary cameras and counters, 163,953 matching trace records, 581 paired surface observations and 76 RGB pairs. Includes rotation, return, recovery, restart and speed changes.|
|Seven historical near-depth checks|Pass|Worst P95 still 0.022308 m, including the comparison to the full 2 m grid.|
|Exact agreement with source terrain|Fail in both builds|Local occlusion differences, distant silhouette errors and transient coarse coverage. See [shared limitations](#shared-limitations).|
|Seams, culling, ordinary object, collision and boundaries|Pass in tested cases|No sampled edge over 1 mm, no suspicious cull, identical object output and unchanged collision sampler.|
|Stress and recovery|Pass for the comparison|Bank reuse preserved samples. Artificially limiting logical slots causes severe detail loss in both versions. Both recover at the same time.|
|Common 95% within about 500.5 ms|Unresolved|No equivalent spatial demand criterion was established across Q and H2.|
|Free flight and receipt validation|Pass in emulator|Same selected ELF and no measurement route. Controller acceptance, a physical PS2 and long-term leak freedom are unverified.|

## Control and candidate choice

The parent [H2 report](../REPORT.md) and its archived raw transfers define the control. H2 already incorporates the fixes to integration, parent corners, frustum coverage and the quadrant count. The missing count still subtracts the popcount from 4u. AllQuadrants remains 0x0f. The PR5 source is pinned at 34718723955d2e0590358758b1278b694764690b and the Stage 7 fixture at 11db1fc65fd18f7ae529dd27fbc3a1230e95a95a. HEIGHT.BIN has 263,169 FP32 samples, 1,052,676 bytes and SHA-256 a9be79abf6fcb7caeb2aa654824abc349b80de1e55d2587ba7a6a6a2865a1975. The fresh flight control reproduced the archived work distribution. Turn mean / maximum changed from 3.9275 / 11.364 to 3.9272 / 11.334 ms. The tiny difference, identical ISO, normalized profile, camera and geometry counts support retaining the archived 12 starts.

All rows below use the same scene and player, resident map from -512 to +512 m on each axis, 2 m LOD0 including in flight, 16 quarter steps, 384 logical slots, 320 expanded banks, 177,000 native preparation ticks and the original eight-update transition. No change to range, fog, framing, resolution or draw policy. Each successive row adds one change. The two screens are the 420-pose flight and 1,230-pose turn. Numbers are mean full work in guest ms with morphing. [Screen results](TABLES.md#short-selection-screens) include tail values and process heap peaks.

|Candidate and hypothesis|Flight / turn|Memory and quality risk|Decision|
|---|---:|---|---|
|Current H2 control|4.998 / 3.927|Same footage and settings as the parent|Reference|
|Grid. A dense contact map can replace sorting and repeated edge searches.|4.314 / 3.026|4,356 B static scratch. Check partial quadrants, diagonal contacts and border cells.|Keep the change. Standalone turn rebuild P99 still 2.703 ms.|
|Resident. Use the ideal cut immediately when every requested child fits and the source is immutable.|4.087 / 2.873|Same added static scratch. Incorrect priority on overflow could trade near detail for speed.|Keep with original priority fallback. Turn rebuild P99 still 2.317 ms.|
|Direct. Index mask and corner bytes by node ordinal to avoid hashing and allocation.|3.593 / 2.418|Same static scratch plus heap tables and occupied keys. Missing and zero masks must stay distinct.|Keep. Turn rebuild P99 still 1.076 ms.|
|Compact. Cache upper bounds and use shifts for aligned coordinates.|3.397 / 2.241|5,036 B extra static in total. Stale or nonconservative ranges could hide terrain.|Qualify. Lowest mean and maximum work on both screens. Both rebuild P99 values below 1 ms.|
|Delay replanning or add temporal hysteresis|Unmeasured|Could keep a degraded surface after a reversal or require extra stored state.|Skipped. Exact per-request selection met both budgets.|

All measured screens preserved per-frame LOD, preparation, blend and pack counts. Whole-process peak heap on the turn fell from 6,700,692 to 6,660,372 B. This preliminary check includes the observer. Only the finalist received matched RAM and complete quality qualification. Commit 72ee6c4c records the controls and tolerances. Commit 9b96f1f0 freezes the chosen selector before full testing. Diagnostic capture code is separate. No per-route tuning entered the selected ELF.

### Why the change works

[grid.hpp](grid.hpp) writes actual leaf levels into 64 by 64 cells with a one-cell border. A dyadically aligned neighbour two or more levels coarser spans the entire shorter side even as a partial parent. One lookup per side detects it. The maximum over the four cells touching a corner includes point contacts. Sorted demotions and the existing constraints on fully replaced parents preserve stitching. [lab.py](lab.py) accepts the ideal traversal only when the resident cut fits the applicable child limit. Overflow keeps nearest-first admission. Publication, the native budget, cancellation, morph epochs and bank protection still run.

[direct.hpp](direct.hpp) assigns one byte per indexed node and tracks occupied keys, using 255 for absent. [upper.hpp](upper.hpp) combines 85 conservative ranges once at load for levels 3 through 6. The 64 m source ranges already include overlapping parent support. One EE caller owns the scratch map. The specialization assumes one resident tree, immutable heights and no concurrent calls. Dense storage grows with map area. A larger or streamed map would need bounded regional storage, invalidation and a fresh evaluation. No 8 km or 32 km result is implied.

[check.cpp](check.cpp) reproduced all 5,461 bound pairs and matched selected and desired counts, masks, corners, root order and ordered leaves for 6,000 deterministic host cases. These included 2,000 with restricted budgets, 2,550 changed by balance and 1,479 further trims. The separate 31 m/s control contained 359 camera poses outside both screens. Work mean / maximum fell from 5.704 / 10.276 to 3.605 / 7.879 ms with matching counters.

## Full performance with geomorphing

Windows PS2DEV v2, EE GCC 15.2.0 and PCSX2 2.8.2, software GS, ISO9660, HostFS off, unlimited host speed, PINE validation of the disc ELF entry point. The guest measures 294,912 Count ticks per ms with an extended clock. Twelve vblanks check calibration. The absolute deadline advances 4,920,115 ticks per update. Work is loop duration through endFrame minus deliberate pacing. The wait loop only checks the clock. Only update zero is excluded from each boot. No work was moved into the wait. Output validation checks buffer flips and addresses. Physical scanout was not timed.

|Route|Starts x poses|H2 mean / P99 / max ms|Compact mean / P99 / max ms|Over 10 H2 to compact|Envelope H2 to compact, B|
|---|---:|---:|---:|---:|---:|
|T1 reversals|3 x 9780|5.606 / 9.800 / 11.357|3.004 / 5.330 / 7.231|109 to 0|4,065,798 to 3,997,746|
|T2 stop and restart|3 x 2400|5.471 / 9.924 / 10.902|3.280 / 5.511 / 7.894|63 to 0|3,512,534 to 3,489,538|
|T320 at 19.980 m/s|2 x 1500|5.487 / 9.657 / 10.337|3.443 / 5.261 / 7.879|8 to 0|3,332,102 to 3,321,394|
|T340 at 39.960 m/s|2 x 1500|6.032 / 10.006 / 10.911|3.575 / 5.609 / 7.893|34 to 0|3,516,422 to 3,501,618|
|Circuit, three laps|2 x 10980|3.251 / 9.719 / 12.000|1.964 / 5.393 / 8.894|132 to 0|4,414,310 to 4,370,834|
|All scored updates|64,488|4.804 / 9.805 / 12.000|2.728 / 5.384 / 8.894|346 to 0|4,414,310 to 4,370,834|

P50 / P95 work went from 4.365 / 9.314 to 2.717 / 4.936 ms. The control had 242 isolated overruns, 40 runs of two and eight runs of three. No compact run exceeded 10 ms. Rebuild mean / P99 / maximum fell from 2.336 / 5.998 / 6.134 to 0.390 / 0.904 / 1.151 ms. Rebuilding accounts for 1.946 ms of the 2.076 ms mean work saved. The distribution includes zeroes on reuse. Both the turn and moving restart improved, with first-boot restart maximum dropping from 10.605 to 6.342 ms. The [appendix](TABLES.md) gives percentiles, series, nested scopes and separate rotation, inside-patch, corner, ascent, high flight, descent and return windows.

The median camera period remained 16.6833 ms. Maximum period changed from 16.7148 to 16.7069 ms. P99 / maximum lateness went from 0.0024 / 0.0316 to 0.0031 / 0.0237 ms. The slightly higher P99 lateness stays below 0.01 ms. Average intentional wait grew from 11.854 to 13.931 ms. Neither build exhausted a field. The improvement gives more time for work at the existing cadence.

### Attribution and startup

The unchanged plan timer surrounds rebuildSelection, including ideal traversal, admission, balancing, corner constraints and recount. It excludes later preparation, publication and drawing. Preparation includes native sampling and lighting. Visit includes frustum checks, weights, interpolating the surface and writing strips. Submit covers the terrain submission path. The whole-scene endFrame includes renderer synchronization. The latter is the largest remaining mean component. These nested intervals cannot be added to terrain or work.

|Guest ms, mean / P99 / maximum|H2|Compact|
|---|---:|---:|
|Native|0.0205 / 0.2743 / 0.8453|0.0204 / 0.2743 / 0.8452|
|Blend|0.2288 / 0.5424 / 0.6528|0.2290 / 0.5440 / 0.6499|
|Pack|0.2286 / 0.5390 / 1.9880|0.2285 / 0.5387 / 1.9480|
|Submit|0.0970 / 0.1656 / 0.1957|0.0971 / 0.1656 / 0.2011|
|endFrame|1.1229 / 2.4047 / 6.8545|1.1231 / 2.4057 / 6.8464|

The compact maximum occurred at circuit index 9 on both boots, with zero rebuild, 0.934 ms preparation, 0.528 ms blending, 1.948 ms packing and 4.187 ms endFrame. The control peak was at circuit index 10,260. First substantial detail is still in the scored sample. All 64,500 poses matched exactly. No frame changed the measured coverage, per-LOD geometry, preparation, blend, write, fallback or publication counters in [measure.py](measure.py). Both submitted 2,140,457 patches, 245,898,592 triangles and 3,938,919 packages with a 7,136 triangle peak. Both recorded 23,789 native preparations, 1,723,280 blend updates, 1,445,728 strip writes and 89 deferred frames after index zero.

T1 boot one from the guest origin before the H2 configuration read, in ms. Read plus CRC went from 5,291.655 to 5,288.017. Bounds including the new upper ranges took 20.169 and 20.163. Setup took 0.444 and 0.405. Root preparation took 0.055 in both. First work took 9.308 and 3.438. First end occurred at 7,866.56 and 7,860.86. First nondeferred end was update 9 at 8,013.32 and 8,013.29. The multi-second startup remains a cost. No advance path was added before starting the timer.

Separate films increased compact mean work from 3.397 to 3.785 ms on flight, 2.241 to 2.328 on turn and 1.967 to 2.027 on one lap. Trace-only means were 3.420, 2.258 and 1.982. Screenshots also synchronize after the measured work and cost about 0.353 ms per readback excluding that synchronization. [Diagnostic overhead](TABLES.md#diagnostic-overhead) includes observer bytes. Only light series qualify.

## Diagnostic M0

The existing M0 flag turns off distance morphing while retaining required boundary constraints. Camera, settings other than that flag and ordered frame / LOD / coordinates / quadrant masks matched over all 19,533 flight and 40,166 turn submissions in each version. The corner weight words changed on 18,363 and 35,724 records respectively.

|Window|H2 ON / OFF mean ms|Compact ON / OFF mean ms|Patches / triangles / packages, all four arms|Strip writes ON to OFF|
|---|---:|---:|---:|---:|
|Flight 121 through 419|6.399 / 4.994|4.221 / 2.814|15,005 / 1,690,144 / 27,317|13,941 to 280|
|Turn 1184 through 1195|9.159 / 7.975|5.025 / 3.838|587 / 68,544 / 1,101|539 to 44|

The gap includes changed surface writes, packing and renderer work. For example, compact flight native stayed around 0.0126 ms while blend fell from 0.4534 to 0.0055, pack from 0.4048 to 0.0281 and submit plus endFrame from 2.1020 to 1.5245. [Individual scopes](TABLES.md#diagnostic-motion-windows) show why the whole gap cannot isolate mesh generation or interpolation.

## Memory

Each terrain boot is paired with the no-terrain profile on its own ELF, with matching camera bytes, sample schedule and observer size. As in H2, one zero boot per route is reused across starts. The eight original H2 pairs were reproduced exactly from the archive. New zero boots on both builds extend the same method to T320 and T340. The camera, shared engine, collision and measurement storage remain in the controls. The full shared height raster is charged once to terrain.

|Largest measured bytes|H2|Compact|
|---|---:|---:|
|Static|1,057,966|1,063,002|
|Live|4,315,006|4,286,682|
|Reserved|4,372,462|4,328,346|
|Paired high-water|4,372,462|4,328,346|
|Envelope|4,414,310 (4.210 MiB)|4,370,834 (4.168 MiB)|

Live charges peak paired used heap. Reserved includes allocator free space in each paired value. Watermark uses the largest paired difference between running allocator highs. Envelope subtracts the smallest sampled zero live heap from the terrain process peak. These include the relevant static symbols and observed stack, 832 B at hooks. Sampling every 32 updates plus turn and lap boundaries cannot bound deepest stack or attribute every transient allocation. The process high includes short-lived heap peaks. Shared engine and program text follow the parent contract. The light observer ranges from 559,488 to 3,921,444 B and cancels in matched pairs. The [RAM table](TABLES.md#paired-ram-in-bytes) gives each peak index and series size.

The writable map in BSS serves collision and terrain with no second literal copy in the ELF. The 4,356 B contact array and 680 B upper bounds account for all added static bytes. Node arrays and key lists are on the heap. Both versions reached 170 logical objects (473,280 B including native and blended surfaces) and 170 expanded banks (1,048,480 B). Pending and protected entries stay in those pools. Queues, control tables, epochs, allocator slack and renderer changes enter the process deltas. Renderer sample peaks were 616,992 B baked, 117,504 protected graveyard, 286,656 boxes, 49,267 retained, 528,420 stamps, 9,216 scratch and 65,548 crossing slots. Those figures overlap the totals.

Circuit live peaked at 5,088. Reserved peaked at 10,272 in H2 and 2,976 in compact. Compact lap ends were 3,851,034 / 3,852,042 / 3,852,938 B live with 170 logical objects and 170 banks each time. That is a 1,904 B rise against 1,792 B in H2. The compact process high stayed at 10,932,500 B through all three ends. This short observation cannot establish leak freedom.

## Visibility, transitions and detail

The [motion contact sheet](results/motion.png) includes low flight, the reversal, corner and high views, descent, restart, 40 m/s and recovery alongside normal capacity. [Central 1092](results/central-1092-panel.png) and [legacy 1188](results/legacy-1188-panel.png) show the two actual GS RGB images, full-grid depth and submitted depth. The last two columns reconstruct terrain offline. Captured masks and actual post-blend heights, strip counts, packed coordinates, camera and the frozen sky test determine visibility. The reconstruction has no GS depth readback. The independent full source uses all 524,288 canonical triangles. The seven Stage 7 references retain their historical submitted coverage.

Projection remained 448 by 448, 60 degrees, near about 0.1 m and far 51,200 m. The whole 1,024 m world fits the horizon. Distances use horizontal bands below 32 m, 32 to 96 m and 96 m or more based on the reference. Depth error is absolute view depth on shared hits. Raw silhouette differences are kept. Interior counts exclude the frozen two-pixel boundary bands on both sides. The predeclared tolerances are 0.1 mm numerical depth and 1 mm at a shared mesh edge. Pixel coordinates start at the upper left.

**No new issue was observed.** All 581 paired observations, including repeated cameras, have identical post-morph and culling records. Where the records match, one reconstruction serves both versions. All 76 pairs of 448 by 448 GS RGB captures matched byte for byte. The independent strip and edge audit found single coverage including the culled regions, matching emitted records, 2,495,984 tested edge intervals with a 0.0229 mm maximum discrepancy, 14,161 culls with zero suspects, 17,688 partially blended patch observations and 1,045 full-weight LOD0 observations. All fully weighted source heights checked exactly. The motion images show the same revealed ridge at the turn and the same return from forced coarse coverage. The strong change of view at 1188 is shared by the recorded cameras. The brief empty sky at lap 1489 is consistent with the source. The parent also checked all 192 empty circuit submissions against full terrain. Primary camera and submission counts were unchanged.

The independent ON traces match in order on 19,533 flight, 40,166 turn and 104,254 first-lap records including frame, patch address, quadrant mask, preparation index, bank generation and all four weights. T1 covers the turn, T2 the stop and restart, T320 the low flight prefix, T340 the high-speed sweep. The circuit reaches +/-504 m, crosses 16 m cell boundaries 1,010 times per three laps and includes rotation, corners, high flight and returns. There was no observed new delay or oscillation in the reviewed windows. Images and trace intervals do not establish continuous visual equality outside the samples. The historical test of full weights on whole Q rectangles includes off-camera and intentionally stitched points. The common 95% timing claim remains open.

### Pressure, integration and failure checks

- At 384 logical slots and 64 banks the turn caused 360 bank reassignments and 675 fences in each build. All 36 audited surfaces and eight RGB images also matched normal capacity after ignoring allocation serial numbers.
- A separate 31 m/s diagnostic held the logical limit at 96 through update 159, then restored 384 at 160. Both had 45 cancellations and temporarily drew only the 128-triangle root. Both first showed LOD0 at 165. At 173 both matched their normal-capacity surfaces, including weights, and all 39 remaining sampled surfaces agreed. RGB matched the normal case at 182, 239 and 460. The earlier degradation is marked in the contact sheet. This setting would fail as a permanent configuration.
- The ordinary double-sided triangle changed the RGB bounding box at central 1088 from (183,165) through (272,272) inclusive. The two object variants matched each other. The host test of the generated collision sampler checked 263,169 nodes including the last row and column, plus 786,432 interior and diagonal points with a maximum error of 0.00003052 m. A flipped source bit produced error 11 before play.

### Shared limitations

The [per-camera comparisons](TABLES.md#seven-settled-views-against-two-references) separate the two references. Every reported source discrepancy below was present in both builds.

- All five settled central views have zero full-grid coverage and skyline disagreement. Near P95 / P99 at 1088 are 0.022308 / 0.052420 m. A 1.274 m outlier remains at (33,227) in frame 1092.
- Legacy 1188 and 1980 have near P95 zero and P99 0.04758 m. At (411,194) the reference sees 22.532 m while the submitted surface shows 598.267 m. This 575.736 m view-depth difference crosses an occlusion boundary. Both heights are projected along the same viewing ray. The far P95 / P99 / maximum are 31.856 / 48.938 / 273.347 m, with the maximum at (289,96). Full-grid comparison finds 2,979 missing and 134 extra pixels. Of these, 1,281 missing pixels survive both silhouette bands in the rectangle (10,49) through (372,135). Skyline P95 / P99 / maximum are 20.65 / 31 / 33 px with the largest change at x=182. The sparse historical view instead reports 26,584 extra ground pixels. The source confirms distant land there.
- The worst sampled near P95 versus the source is 0.336 m on low flight, 0.543 at the turn, 0.405 on T2, 1.072 on T340, 0.711 on the lap and 0.182 on the held-out path. At turn 1210 even P99 is 155.632 m. T340 frame 339 differs by 113.335 m at (119,309). These exceed the seven-view values. [Outliers by distance](TABLES.md#outliers-by-radial-distance) include the corresponding frame, pixel and both depths.
- Early coarse coverage still misses 183,345 interior pixels at central 8, with a 448 px maximum skyline change. Deliberate logical-slot starvation misses 128,843 interior pixels at update 155. Neither case is used to claim a performance improvement.

## Deliverables

[Reproduction](README.md) includes the receipt-based resume commands. The [manifest](results/manifest.json) links 62 new disc boots to ELF, PCSX2, ISO and transfer hashes. The parent evidence provides the archived control. An independent reduction from the packed transfers reproduced summary.json byte for byte. The [free-flight image](results/H2-compact.iso.gz) expands to SHA-256 b5929fc7c71b831658dc0ce16ac23fe53359d4f642dd0984cd35521a0d86d362. It uses the same ELF as the 12 scored boots, without a scripted route or capture allocation. The play receipt recorded 651 updates. The experiment remains isolated from the main code.
