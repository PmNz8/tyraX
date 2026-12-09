# Resident 2 m heightfield on the Stage 7 routes

**H2 improves near depth and reduces memory. R123L wins on frame cost.** No path met every goal. H2 spent 346 frames above 10 ms, including sustained movement, despite never exhausting a nominal field. The seven Q images miss the near-depth goal in six views. A faster supply of equivalent detail across the map remains unproven.

[Reproduction and resume](README.md) | [Machine-readable results](results/summary.json) | [Inputs and builds](results/manifest.json) | [Guest transfers](results/measurements.zip) | [Stage 7 report](https://github.com/PmNz8/tyraX/blob/11db1fc65fd18f7ae529dd27fbc3a1230e95a95a/experiments/terrain-dvd-stage7/report.md)

## Decision table

All times in ms of guest time. Each column covers 12 independent boots and 64,488 intervals after excluding index zero from each boot. RAM columns are maxima across eight matched boots. The reference columns use archived full campaigns. Only the two 240-pose Q checks are new.

|Measure|H2 current|Q-B archive|Q-R123L archive|
|---|---:|---:|---:|
|Work P50 / P95 / P99 / max|4.365 / 9.314 / 9.805 / 12.000|1.361 / 1.871 / 2.595 / 18.334|1.392 / 1.877 / 2.290 / 6.043|
|Above 10 ms / above one field|346 / 0|25 / 7|0 / 0|
|Camera period P50 / P95 / P99 / max|16.683 / 16.683 / 16.686 / 16.715|16.683 / 16.683 / 16.687 / 18.356|16.683 / 16.683 / 16.687 / 16.712|
|Plan P99 / max, scopes below|5.998 / 6.134|1.201 / 1.400|1.196 / 1.400|
|Max triangles / packages|7,136 / 115|19,136 / 394|19,136 / 374|
|Frames above 15,000|0|562|539|
|Live / reserved bytes|4,315,006 / 4,372,462|7,824,794 / 8,045,354|7,568,538 / 8,030,570|
|Watermark / envelope bytes|4,372,462 / 4,414,310|8,045,354 / 8,159,922|8,030,570 / 8,142,034|
|Max near P95 in seven views, m|0.022308|0.838181|0.838181|
|Worst near missing / missing beyond both 2 px bands|0 / 0|1,359 / 483|1,359 / 483|
|Terrain files on ISO, bytes|1,052,676|1,704,624|1,704,624|
|Entry component, T1 boot 1|5,291.655 read and CRC|892.222 scene startup|893.662 scene startup|
|Common 95% delivery test|Inconclusive|Inconclusive|Inconclusive|

Windows PS2DEV v2 toolchain, EE GCC 15.2.0, PCSX2 2.8.2, software GS, ISO9660, HostFS off, unlimited host speed, PINE. No physical PS2 measurements. Frozen PR5 34718723955d2e0590358758b1278b694764690b already includes PR4. The Q ELF digests matched Stage 7. The new Q-B and Q-R123L work P99 / max were 2.705 / 3.018 and 1.920 / 2.110. All current profiles matched after removing local directory entries and the PINE port. The archive verifies the core settings but retains only hashes of the original INIs. Full Q results remain historical. The modified renderer library, compiler, units, source hashes and embedded ELF per boot are in the manifest. The primary ELF starts 9040e455 and library a680d3cc.

The camera uses the same scene, player, 448 square viewport and 60 degree FOV. The truncating near readout was 999 in units of 0.0001 m (nominal 0.1 m), far 51,200 m. The entire 1,024 m world fits the horizon. Ten primary pose streams matched both archived hashes exactly. On both circuit boots all eye coordinates matched, with a look-at discrepancy below 0.000001 m. No claim about an 8 km world follows.

## Frame work, movement and cache

Guest Count runs at 294,912 ticks/ms. Twelve vertical blanks calibrate the video mode. Deadlines advance by 4,920,115 ticks using an extended clock. The wait loop only polls time. Work is loop minus deliberate pacing, through endFrame including existing stalls. Period is measured between camera updates. The transfer verifies the corresponding buffer flip, address and recording sequence. It does not timestamp physical display scanout. No camera delay exceeded 0.1 ms in H2. Screenshots, traces and detailed instrumentation are separate from qualification.

|Route|Starts x poses|First boot P50 / P95 / P99 / max|Above 10 by boot|First boot native patches after startup|
|---|---:|---|---|---:|
|T1|3 x 9780|5.312 / 9.408 / 9.799 / 11.357|37, 35, 37|3300|
|T2|3 x 2400|5.129 / 9.352 / 9.924 / 10.902|21, 21, 21|861|
|T320|2 x 1500|4.956 / 9.091 / 9.656 / 10.337|4, 4|387|
|T340|2 x 1500|7.365 / 9.428 / 10.006 / 10.911|17, 17|645|
|Circuit|2 x 10980|1.804 / 9.032 / 9.720 / 12.000|66, 66|4621|

Measured straight speeds were 19.980 and 39.960 m/s. The three laps changed 16 m cell on 1,010 updates. The circuit maximum occurred at 10,260 on boot 1. At all 192 empty submissions across two boots the independent full native mesh produced zero pixels (32 unique cameras).

|Scope|Mean|P99|Max|
|---|---:|---:|---:|
|Tree rebuild with distance and balancing|2.336|5.998|6.134|
|Preparation incl. native|0.182|0.556|4.127|
|Native sampling and lighting|0.020|0.274|0.845|
|Tree visit incl. frustum, morph and packing|0.938|1.721|3.500|
|Blend kernel|0.229|0.542|0.653|
|Strip packing|0.229|0.539|1.988|
|Recycling|0.0004|0.0056|0.032|
|Pool fences|0.066|0.116|0.156|
|Submit|0.097|0.166|0.196|
|Terrain including publication and submit|3.611|7.684|8.547|
|Shared endFrame|1.123|2.405|6.855|
|Recorded stall|0.008|0.008|0.032|

Scopes overlap. Even tree rebuild alone fails the 1 / 2 ms selection targets. Q planner uses select plus prepare minus service. H2 frustum, weights and stitching also consume visit time. Pool protection can occur inside packing. The full loop remains the comparison unit.

**Generation versus submission.** H2 submitted 245,898,592 triangles in 3,938,919 packages. LOD0 through 6 contributed 110,187,008 / 42,975,776 / 37,151,200 / 32,933,632 / 21,789,408 / 851,456 / 10,112. Of all levels 17,181,824 triangles belonged to patches with all four weights full. The 23,789 native preparations represent 1,926,909 grid vertices and 3,044,992 possible triangles before masks, at most 1,215 vertices and 1,920 possible triangles per scored frame. A generated patch can wait off camera or serve many frames. There were 23,777 misses, 52,729 frames without native generation and 15,576 without packing. Of 1,445,728 pack writes, 1,426,989 were classified as non-fresh. The 209,699,892 rewritten records have a 32-byte destination footprint each. VU0 updates Y plus RGBA (20 bytes per record, 4,193,997,840 bytes before topology setup). These are logical stores, not measured bus traffic. There were 1,723,280 blend updates, 22,145 logical reuses and 48,226 pool fences.

**Motion cost.** T2 holds 1320 through 1919. The last 120 updates averaged 1.314 ms with zero generation, blends, writes or publications. The 480 restart updates averaged 7.348 ms with 216 preparations and 20,973 writes. In the first circuit lap the 180 boundary oscillation poses from 840 required 17 preparations and 2,780 writes. The preceding 180 rotation poses needed no generation and 36 writes. In 90 through 119 the warm cache needed neither.

|Diagnostic|Work|Blend|Pack|endFrame|
|---|---:|---:|---:|---:|
|Low flight 121..419 mean|6.399|0.453|0.405|1.953|
|Same with M0|4.994|0.006|0.028|1.377|
|Same with R1|6.390|0.452|0.404|1.944|
|Turn 1188|11.364|0.475|1.078|3.766|
|Same with M0|10.897|0.220|0.877|3.750|
|Same with R1|10.791|0.475|1.056|3.183|

The moving low segment starts near 12 m AGL and climbs. H2 submitted 1,690,144 triangles there, including 742,528 at LOD0. Both H2 and M0 prepared 68 patches. Blends fell from 15,820 to 192 and packs from 13,941 to 280. M0 keeps boundary constraints. All three paired prefixes had identical cameras and per-frame LOD totals, record and package counts. Geometry heights and invalidation still differ. The turn needed zero new patches, 56 blends, 46 packs and 4.901 ms of planning. R1 helps that turnover but barely changes continuous flight. The Q turn used 19,136 triangles and took 18.068 ms in B and 6.012 in R123L on boot 1. Different publication, packaging, retained commands and prewarming preclude a storage-only conclusion.

The detailed probe raised mean work from 4.998 to 5.147 ms on the flight prefix and 3.928 to 4.011 ms on the turn prefix. Exclusive renderer totals for flight / turn in ms were BBox scan 92.49 / 139.23, replay 49.11 / 137.77, BakeBlock 0.75 / 2.24, retained build 42.09 / 36.86 and send 50.34 / 66.00. The prefixes copied 146,400 / 438,144 Baked bytes and launched 24,716 / 30,765 VU jobs with 292,821 / 383,968 VIF qwords. The JSON preserves all exclusive scopes and counts. Film readbacks alone took about 0.35 ms each plus synchronization.

## Entry, RAM and stress cases

H2 starts its clock in the game initializer before opening the configuration. T1 boot 1 spent 5,291.655 ms loading the 1,052,676-byte height file including CRC, 20.169 ms on bounds and 0.444 ms on runtime setup. The first update prepared 15 patches in 16 logical slots, including 0.055 ms to generate the root. It used one bank and submitted 128 triangles for full coarse coverage. The first frame cost 9.308 ms and ended 7,866.56 ms from that origin including game setup and calibration. The first non-deferred plan ended at 8,013.32 ms (index 9, 2,944 triangles). This is separate from the local eight-frame blend and spatial delivery. The first complete plan across routes arrived at index 8 or 9. No terrain was generated during pacing. A separate free-flight boot advanced to update 912 without the measurement series. Input handling was not manually play-tested.

The Q scene timer includes its initial DVD setup. H2 reads heights earlier than loadScene, so comparing only the two loadScene fields would omit most H2 entry cost. Q uses 109,232 bytes of index and 1,595,392 bytes of geometry plus its embedded collision source. The Q quick discs were 7,407,616 and 7,409,664 bytes. The H2 play disc is 5,629,952 bytes. Different contents and clock origins limit exact boot comparisons.

**RAM passes the measured 8 MiB target.** The largest H2 envelope is 4.210 MiB. The charged 1,057,966 static bytes include one 1,052,676-byte FP32 BSS raster shared by collision and rendering, 2,048 bytes of bounds and the symbols listed in the JSON. The ELF excludes a second literal raster. The zero controls retain collision. Each of T1, T2 and circuit uses a control with the same ELF, camera, sample schedule and observer size. Live and reserved charge the maximum paired change in used heap and used plus free allocator space, plus static and observed stack. Watermark uses the largest paired high-water difference. Envelope charges the process peak above the lowest sampled control heap plus static and stack. Shared program code and common engine baseline are excluded. Frame-paired work P99 ranged from 9.567 to 9.767 ms.

* Pools grew to 170 logical objects (473,280 bytes including native and blended grids) and 170 expanded banks (1,048,480 bytes including pointer capacity). Parent surfaces reuse logical entries. Pending and protected entries stay inside these totals. Counts are allocated pool objects, not a count of all malloc calls. Pending-only bytes were not separately marked. The complete pool is charged even during transition.
* Renderer process samples peaked at 616,992 Baked bytes, 117,504 in protected graveyards, 286,656 in boxes, 49,267 retained, 528,420 stamps, 9,216 scratch and 65,548 crossing slots. These overlap the heap accounting. Metadata, queues, morph epochs, allocator slack and renderer changes enter through the process deltas. The DVD arena fields are unused. Sampling every 32 frames plus turn and lap boundaries cannot isolate all transient owners. Observed stack depth was 832 bytes at hooks. Deep recursion and local temporaries may use more.
* The light observer ranges from 559,488 to 3,921,444 bytes. Central film uses 9,148,308 and the turn probe 10,159,812. These are separate measurement costs. Play allocates none of these histories.
* At lap ends the pools stayed at 170 / 170. Live process heap was 10,449,100 / 10,450,108 / 10,450,892 bytes and high water 10,960,532 / 10,972,820 / 10,981,012. A 1,792-byte live drift remains over two repeats. Three laps cannot establish long-term stability or a leak.

There were 89 post-start deferred preparation frames and no readiness or aged fallbacks in the primary runs. The preparation failure field includes budget deferrals. The resident source has no streaming queue after startup. Flipping the final file bit triggered error 11 before play. With 96 logical slots and 48 banks the turn test cancelled 569 changed pending plans and stayed at root detail for all 1,229 scored updates. Reject that configuration. With 384 slots and 64 banks there were 360 bank reassignments, 675 fences and 20,493 writes versus 0 / 641 / 20,460 normally. No transfer or completion failure occurred. The separate ordinary double-sided triangle changed RGB inside (183,165)..(272,272) at 1088 with unchanged terrain depth statistics.

[Terrain only](results/gs-1088.png) | [Ordinary object in the same pass](results/object-1088.png)

## Geometry and image checks

The [map manifest](inputs/map.json) records the source ELF offset, SHA-256, CRC, axes, anchors and all 263,169 comparisons. The largest difference from the text was 0.000534 m. Runtime and tests use the executable floats. The host test compiled the generated collision sampler and checked all nodes, both triangle interiors and the 10-to-01 diagonal of every cell, including the final cell at +512. Maximum error against double barycentric weights was 0.00003052 m. The 512 by 512 grid represents 262,144 quads or 524,288 potential triangles. Collision follows the native grid. A displayed coarse or blending surface may differ from that floor.

The guest compared packed X/Z, Y and bounds for every submitted strip record on the 63 audit frames. LOD0 spacing is exactly 2 m. All 15 nonempty mask patterns reconstruct the expected two consistently wound triangles per retained cell, ignoring degenerate links. Coverage equals half the submitted triangle count weighted by squared stride, checked on every primary frame. The count subtracts the popcount from 4u, with AllQuadrants retained at 15. On the audit frames submitted and culled rectangles partition the entire grid once. All 1,330 rejected boxes passed independent support-plane checks. There were 1,494 partially blended patch observations, 94 fully native LOD0 patches and 145,608 shared 2 m edge comparisons including T junctions. The maximum endpoint delta was 0.023 mm. No sampled gap exceeded 1 mm. This is sampled evidence.

The faithful pilot and steps 10, 16, 22 preceded the final culling and corner fixes. Worst near P95 in metres was 482.965, 3.680, 0.02231 and 0.00021 respectively. The pilot also exposed a redundant terrain batch. Masking unavailable and culled children identically bypassed stitching. After separating them a 0.937 m transient corner mismatch remained at legacy frame 8. Propagating the coarse corner constraint through fully replaced parents removed it in the audit. The final main profile uses 16 quarter steps. A final step-22 control at central 1088 submitted 5,408 triangles against Q's 5,544 with P95 0.000104 m. Its central film mean rose from 4.692 to 7.293 ms. These are instrumented screens only.

|View|H2 near P95 m|Q both m|H2 triangles / packets|Q triangles / packets|H2 missing / extra outside bands|
|---|---:|---:|---:|---:|---:|
|1088|0.022308|0.563436|4544 / 73|5544 / 116|0 / 0|
|1092|0.011527|0.562338|4288 / 69|5544 / 116|0 / 0|
|1096|0.009716|0.531297|4256 / 69|5544 / 116|0 / 0|
|1104|0.013780|0.447277|4000 / 64|5032 / 108|0 / 0|
|1696|0.009716|0.000129|4256 / 69|7568 / 152|0 / 0|
|1188|0|0.838181|5888 / 94|19136 / 366|0 / 23983|
|1980|0|0.838181|5888 / 94|19104 / 369|0 / 23983|

[Central 1092](results/depth-1092.png) and [legacy 1188](results/depth-1188.png) show actual GS RGB, reference depth and reconstructed submitted depth from left to right. The frozen sky test, joint pixels within 32 m and two-pixel silhouette bands are unchanged. Each pose has four full-weight LOD0 patches. In both legacy views the reference ends at 24.15 m while H2 includes distant ground to 779.65 m. Skyline P95 differs by 80 pixels. Near depth and missing coverage pass, with visible disagreement at long range. The reconstruction uses actual post-blend heights, masks and camera from the RGB run. It is not a GS depth readback. The 15,000 threshold controls Q admission and can be exceeded on a camera change. H2 has no hard triangle cutoff or special fog.

## Delivery and return behavior

The offline check keeps frozen Stage 7 node and mask births. Retries and bank changes leave the age intact. It covers each world rectangle with 8 m cells, the smallest independently masked H2 quadrant. It tests submitted coverage, then grid spacing, then all four full weights on contributing H2 patches. For Q it requires a compatible same-node mask or finer covering draws. Deadlines run from birth pose to submission frame end within 30 fields (500.5 ms), with at least 30 observed positions. The table shows counts. The first circuit prefix overlaps the lap and is not pooled.

|Prefix|Held|H2 cover / grid / full on time|H2 full late / expired / open|B on time|R123L on time|
|---|---:|---:|---:|---:|---:|
|T1 through 1229|147|139 / 20 / 1|1 / 118 / 27|50|50|
|T320 through 419|61|59 / 13 / 0|0 / 54 / 7|2|2|
|Circuit through 419|63|60 / 0 / 0|0 / 50 / 13|4|4|
|First circuit lap|398|386 / 25 / 0|1 / 393 / 4|72|86|

This strict screen includes off-camera portions of Q rectangles and rejects intentional partially stitched H2 edges even when visible depth agrees. It cannot certify equivalent surface detail or a common 95% score. The original Q-only oracle gave 19.71% and 20.57% on its full population. Do not compare those percentages with the prefix counts. Per-episode timestamps and both arms' late, expired and open counts are in each trace's episodes.json.

Native readiness is the recorded preparation index. Bank packing happens on demand at submission. On the low flight prefix the median / P95 gap to first draw was 0 / 4.75 updates among 106 subsequently drawn preparations. On the first lap it was 0 / 227.05 among 1,240. Frustum exclusion contributes to the delay. The oldest unprotected tile becomes recyclable after 12 idle updates or under pressure. Actual reuse depends on demand. The lap recorded 618 returns retaining preparation (gaps 2 to 2,065) and 460 with changed preparation (46 to 2,815). These are observed returns to a patch coordinate. They do not restart spatial demand.

## Status

Completed the 12 primary boots, seven films across two camera schedules, matched memory controls, startup fault, pressure, rotation, return, M0, R1, renderer, object, trace and current Q checks. Rejected the early profiles and undersized pool. Physical hardware, long-term leak proof, full-campaign equivalent delivery and manual controller acceptance remain unverified. No changed Q checkout or merge is required. [Commands and exact resume](README.md#results-and-replay) cover the complete run. The next performance investigation should start with the selection rebuild on moving frames, then the repeated surface writes and renderer invalidations.
