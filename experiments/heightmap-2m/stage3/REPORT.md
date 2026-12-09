# H2 Stage 3 | Faster terrain updates and returns

**Accept the combined build with geomorphing enabled.** On the same 64,488 scored updates in PCSX2, mean work fell 5.50%, P99 fell 6.88% and the maximum fell 14.97%. Every route improved. The largest stationary return fell from 7.555 to 5.514 ms across six events. The highest charged terrain footprint fell from 4,370,834 to 4,293,266 B. The sampled surfaces and RGB images matched Compact exactly. Inherited source-grid errors remain.

[Detailed measurements](TABLES.md) · [Play and reproduce](README.md) · [Motion samples](results/motion.png) · [Manifest](results/manifest.json) · [Checksums](results/SHA256SUMS)

## Preservation and experimental control

[Draft PR 7](https://github.com/PmNz8/tyraX/pull/7) on PmNz8/tyraX preserves the qualified Stage 2 tree. The first push was 961d370c06e277d02e19068182028ec19f41a87b. The final backup head is **9589c38d45f99c633933e830b774d9a554da4180**. The PR remained open with auto-merge disabled. Work continued on codex/h2-stage3 from that head. All Stage 2 archives and the pinned fixture remain unchanged.

The [backup inventory](../stage2/recovery/manifest.json) and [recovery notes](../stage2/RESUME.md) cover scene, player, objects, source height field, engine, fixture, generated game, linked library, ELF, benchmark and playable discs. A clean remote checkout with a new work directory checked all 137 fixture files, built Compact and booted a 240-update disc. All 93 generated game and runtime files matched. Camera and tracked workload matched the original prefix. Absolute filenames in the fresh build changed binary hashes and the size of read-only data by eight bytes. The exact original ELF was recovered for the short controls. The [clean-build result](../stage2/recovery/restore-check.json) identifies the separate build.

- Stage 2 transport SHA-256 was 05360578982654a4420f96bb178db34e13eed2b17486747443a5b4f103bbe8cd. Its [inner measurement archive](../stage2/results/measurements.zip) has SHA-256 93ef652575fd33d9ad9b2150aff062e5cb74561e80c3e19d3db5aeef428a7bcf.
- The Stage 2 selection commit is 9b96f1f0a9093577d9f37bd68568f6e0a86cacda. The qualified Compact ELF is ebf8ba8e6577d47dc5ad376765b98fc795e14e38cac49895a3963ba0f90fd45d. The main control comes from **stage2** in that package. Its pooled times and individual RAM results were reproduced from raw transfers.
- Three fresh Compact starts per short route used that ELF. Flight and turn ISO hashes matched the archived images. The 720-update Circuit cut used the same camera prefix. The maximum spans were 0.00019 ms for means, 0.00254 for P50, 0.00141 for P95, 0.00756 for P99, 0.00074 for maximum work and 0.00872 at the reveal. The shorter recording changed the publication peak by up to 0.039 ms relative to the longer prefix.
- [Control decision](https://github.com/PmNz8/tyraX/commit/8c6068d56d35dfea33da0222bbae053a14b06c8c) fixed 0.001 ms for means, 0.01 for percentiles and 0.05 for isolated observations before screening. These are empirical guard bands on this setup. They are not confidence intervals. The [qualification lock](https://github.com/PmNz8/tyraX/commit/25186bae0777dd6af4e7049fb2c7ca0814e038a6) preceded the twelve primary starts.

## What cost time

A stationary reversal was identified from unchanged eye coordinates and normalized horizontal direction dot product below −0.99999. At the long returns the eye is (0, 62.4198, 0) m, the target moves from negative to positive Z and 36 patches reappear after up to 301 updates. There are 40 submitted patches, 4,576 triangles, 73 packages and zero selections, native patches, blends, writes or publications. The camera, submission evidence and [surface capture](results/pivot-600-panel.png) distinguish this event from an approaching patch or a new plan.

The [separate renderer probe](TABLES.md#exclusive-renderer-probe) found 65 baked builds, 62 retained builds and 169,248 bytes copied in that reversal. Exclusive box scan time was 1.239 ms, BakeBlock 0.847, scratch 0.742 and copy 0.655. The instrumented queue waits together were about 0.001 ms. Building bounds and packets explains more of this event than queue waiting. On moving flight the same probe found no baked builds in updates 121–419. Light measurements there showed 0.453 ms in blend and 0.405 in pack. This motivated two renderer changes for first use and two surface changes for motion.

## Screening and selection

All timing cells below are guest milliseconds from the light prefixes. Heap is the whole-process high on the 720-update pivot prefix including the recorder. Each isolated option retained the camera and tracked workload. Only the combined candidate underwent the complete matched RAM and image tests. [All 24 short records](TABLES.md#short-screens) include peak heap on each prefix and each control repeat.

|Option and hypothesis|Flight mean|Turn mean|Pivot mean|Reveal work|Pivot heap B|Risk and decision|
|---|---:|---:|---:|---:|---:|---|
|Compact control 1|3.3972|2.2412|1.1844|7.5653|6,189,332|Original ELF control|
|Box construction can avoid vector growth and temporary boxes|3.3895|2.2349|1.1794|6.6379|6,150,420|Keep. Check ordinary objects and changing bounds for culling errors.|
|Packet construction can reserve runs and copy aligned blocks directly|3.3924|2.2374|1.1786|6.3708|6,193,044|Keep. Risk of wrong tail bytes or lifetime errors. Pivot high rose 3,712 B in isolation.|
|Blend can reuse parent row loads while keeping the arithmetic order|3.2589|2.1682|1.1807|7.5647|6,189,076|Keep for motion. Check odd diagonals, weights, shared edges and code size.|
|Full strips can use fixed gather offsets|3.3313|2.2074|1.1823|7.5790|6,190,228|Keep for motion. Check degenerates, padding and partial masks. Reveal change is within noise.|
|Combined, morph ON|3.1816|2.1247|1.1688|5.5145|6,150,420|Qualify. All seven initial views and 63 corresponding observations matched.|

The renderer reuses only the construction changes in the [pinned R1 source](https://github.com/PmNz8/tyraX/blob/11db1fc65fd18f7ae529dd27fbc3a1230e95a95a/experiments/terrain-dvd-stage7/render_options.py). The [variant builder](variants.py) enables each translation unit independently. It reserves the bounding-box vector, constructs sequential boxes in place, preallocates run metadata and transfers four aligned quadwords per loop with a tail and an unaligned fallback. Lifetimes, version keys, ownership, synchronization and packet ordering are unchanged. The final reveal probe measured 0.207 ms in BoxScan, 0.294 in BakeBlock, 0.604 in scratch and 0.196 in copy for the same bake count and byte volume.

The [VU0 generator](kernels.py) loads five or ten parent samples per row, selects the existing diagonal and preserves the original average, difference, multiply and add order. It updates all 81 vertices on a blend. A separate gather specializes the zero-mask 159-record strip with the original 99-record package split. Partial masks keep the indexed path. The four-quadrant coverage count still subtracts the popcount from 4. AllQuadrants stays 0x0f. No production path consults route or frame IDs. Only diagnostic observers and pressure injection select sample windows.

Longer retention was left unimplemented here because it would increase the live set and could trade misses for eviction elsewhere. Reusing an old morph result or delaying updates risks stale detail. Neither idea receives an estimated speedup. The measured construction and arithmetic changes already met the gates.

## Primary performance

Windows PS2DEV v2, EE GCC 15.2.0, PCSX2 2.8.2, software GS, unlimited host speed, ISO9660, HostFS off. Each receipt validates the embedded ELF entry through PINE. Projection stays 448 × 448, 60° FOV, near about 0.1 m and far 51,200 m. The 1,024 m square covers −512 through +512 m on each horizontal axis. The resident source is 513 × 513 FP32 samples. LOD0 remains available in flight at 2 m. The scene, player, orientation, split and transition rules, 16 quarter steps, 384 slots, 320 expanded banks, 177,000 native ticks and eight-update transitions remain as in Compact.

Work measures the guest loop through endFrame minus deliberate clock-only pacing. The extended Count clock uses 294,912 ticks/ms and 4,920,115 ticks per deadline, with twelve calibration intervals. Only update zero is excluded per boot. All 64,500 poses match. Outputs include flip and address checks. [Per-route and per-boot tables](TABLES.md#scored-work) include stage percentiles, maximum, delays, counts and startup.

|Route|Boots|Scored|Mean Compact → Stage 3|P99 Compact → Stage 3|Peak Compact → Stage 3|Over 10 / longest, both|
|---|---:|---:|---:|---:|---:|---:|
|T1|3|29,337|3.004 → 2.833|5.330 → 4.977|7.231 → 6.352|0 / 0|
|T2|3|7,197|3.279 → 3.077|5.511 → 5.073|7.894 → 6.603|0 / 0|
|T320|2|2,998|3.443 → 3.217|5.261 → 4.866|7.879 → 6.604|0 / 0|
|T340|2|2,998|3.576 → 3.344|5.609 → 5.196|7.893 → 6.604|0 / 0|
|Circuit, three laps each|2|21,958|1.964 → 1.880|5.393 → 5.034|8.894 → 7.563|0 / 0|
|Overall|12|64,488|2.728 → 2.578|5.384 → 5.014|8.894 → 7.563|0 / 0|

Pooled P50 went from 2.7172 to 2.5775 ms and P95 from 4.9357 to 4.6181. Selection mean / P99 / max changed from 0.3903 / 0.9037 / 1.1514 to 0.3903 / 0.9045 / 1.1455. Native stayed at 0.0204 ms. Blend fell from 0.2290 to 0.1342 and pack from 0.2285 to 0.1843. Submit stayed at 0.0971. EndFrame fell from 1.1231 / 2.4057 / 6.8464 to 1.1115 / 2.3503 / 4.7908. Visit includes blend and pack. The full loop supplies the measured gain.

Both arms submitted 2,140,457 patches, 245,898,592 triangles and 3,938,919 packages with a 7,136 triangle peak. Both had 23,789 native preparations, 1,723,280 blends, 1,445,728 strip writes and 89 deferred scored updates. LOD0 appeared in 52,122 scored updates. All tracked per-update counters in [the comparison](../stage2/measure.py) matched. The largest isolated work increase was 0.04917 ms at Circuit 7884. The settled T2 window changed by +0.0001 ms mean. Both are within the predeclared bands. [Moving windows](TABLES.md#motion-and-stops-on-first-boots) include the 19.98 and 39.96 m/s sweeps, stops, restart, corners, ascent, high flight, descent and returns.

Period mean stayed at 16.6833 ms. Period P99 / max went from 16.6863 / 16.7069 to 16.6855 / 16.7078. Camera delay P99 / max went from 0.0031 / 0.0237 to 0.0023 / 0.0246. Mean wait rose from 13.9306 to 14.0808 ms. No field overruns occurred. The recovered time became idle headroom at the same target rate. Physical scanout was not timed.

### First use and reappearance

Reading the source took about 5,288.02 ms, bounds 20.163 → 20.175 ms and setup 0.405 → 0.406 ms. Update zero work ranged from 3.324–3.485 to 3.250–3.396 ms. The first plan still arrived at 9 on T1 and Circuit and 8 elsewhere. Circuit first-plan completion was 8,016.444 → 8,015.044 ms from the guest origin. There is no added prewarming phase.

|Circuit event, first boot|Work Compact → Stage 3|EndFrame Compact → Stage 3|Work sum over 31 updates|
|---|---:|---:|---:|
|First detailed plan, 9|8.894 → 7.563|4.187 → 3.151|72.325 → 67.512|
|Return 600|7.538 → 5.498|6.843 → 4.785|42.194 → 40.201|
|Return 4260|7.555 → 5.470|6.846 → 4.762|42.795 → 40.672|
|Return 7920|7.544 → 5.514|6.821 → 4.791|42.704 → 40.678|

The peak at 9 still has zero selection, with nine native patches, 60 blends and 40 strip writes. The first reversal at 120 cost 7.307 → 5.630 ms. The short 91-update returns were already cheap. The 301-update returns showed the larger repeatable gain on both starts. [Three- and 31-update sums](TABLES.md#first-publication-and-long-returns) remained lower, including work immediately after each event. [Primary data](results/primary.json) includes all detected turns, positions and directions.

### Observer cost

Light qualification excludes detailed probes, trace and film. On Stage 3, flight / turn / pivot light means were 3.182 / 2.125 / 1.169 ms. The exclusive probe took 3.333 / 2.208 / 1.204 ms with 3,564,332 / 10,159,812 / 6,007,064 B series. On flight / turn / lap the film means were 3.570 / 2.212 / 1.943 versus 3.182 / 2.125 / 1.883 light. Trace means were 3.204 / 2.141 / 1.897. Each RGB read cost about 0.353 ms after work, excluding the preceding synchronization. [Diagnostic details](results/diagnostics.json) retain the separate timers and ledger counts.

## Morph ON and M0

The diagnostic M0 switch disables distance morphing while retaining the edge constraints. Both builds used identical cameras, capacities, submitted patch addresses and extents within each cut. The ON traces agree between builds. The corresponding M0 traces also agree between builds. Switching from ON to M0 changed weight words on 18,363 of 19,533 flight records and 35,724 of 40,166 turn records across the complete prefixes. The two surfaces intentionally differ.

|Window|Compact ON / M0 ms|Stage 3 ON / M0 ms|Patches / triangles / packages per arm|Strip writes ON / M0|
|---|---:|---:|---:|---:|
|Flight 121–419|4.221 / 2.814|3.933 / 2.799|15,005 / 1,690,144 / 27,317|13,941 / 280|
|Turn 1184–1195|5.025 / 3.838|4.683 / 3.765|587 / 68,544 / 1,101|539 / 44|

The flight difference narrowed from 1.407 to 1.135 ms. Stage 3 native was 0.0126 / 0.0125 ms, blend 0.2657 / 0.0032, pack 0.3143 / 0.0262, submit 0.1470 / 0.1477 and endFrame 1.9443 / 1.3655. On the turn the gap fell from 1.187 to 0.918 ms. [All four arms](TABLES.md#morph-comparison) show changes in surface work, writes and downstream rendering. This comparison cannot isolate interpolation. Only ON qualifies.

## Memory

The [paired measurements](TABLES.md#matched-memory) use one no-terrain start per route and the same camera, sample indices and observer size in each pair. The light series occupies 559,488–3,921,444 B depending on route. Live uses the peak paired used heap. Reserved includes free allocator space. High-water takes the greatest difference between running allocator highs. Envelope takes the whole terrain process heap high minus the smallest sampled empty live heap. Each includes the tracked static symbols and stack depth at the hooks.

|Route|Compact envelope B|Stage 3 envelope B|Charged Stage 3 B|Change|Matched limit B|
|---|---:|---:|---:|---:|---:|
|T1|3,997,746|3,991,534|3,998,002|+0.0064%|4,197,633|
|T2|3,489,538|3,450,558|3,457,026|−0.932%|3,664,014|
|T320|3,321,394|3,270,126|3,276,594|−1.349%|3,487,463|
|T340|3,501,618|3,458,542|3,465,010|−1.045%|3,676,698|
|Circuit|4,370,834|4,286,798|4,293,266|−1.775%|4,589,375|

The loadable ELF segment including BSS grew from 5,652,204 to 5,658,348 B. Terrain statics already charged in the envelope fell from 1,063,002 to 1,062,678 B after removing the 324 B pair table. Charge the remaining 6,468 B of image growth once, plus any positive increase in the empty heap floor. None of those floors rose. This gives **4.094 MiB** at the worst route and a small 256 B increase on T1. The raw envelope alone gives 4.088 MiB.

[Whole-process observations](TABLES.md#whole-process-observations) report both arms with and without terrain. On Circuit, load + peak allocator footprint + observed stack fell from 16,585,536 to 16,507,712 B. The empty process rose from 13,320,192 to 13,324,288 B. The independent peak of 32 MiB minus sampled available RAM went from 17,684,296 to 17,633,240 B with terrain and 14,461,448 to 14,467,336 B without. This includes system reservations and treats allocator free space as reusable. The two estimates have different boundaries. Neither is added to the terrain charge. Stack hooks saw 832 B of tracked depth. Sampling every 32 updates and at selected boundaries cannot bound the deepest stack or attribute every transient heap block.

The 1,052,676 B resident map serves both rendering and collision. Both arms reached 170 logical objects (473,280 B with surfaces) and 170 expanded banks (1,048,480 B). Pending and protected entries share the pools. The observer saw 616,992 B baked, 117,504 awaiting release, 49,267 retained, 528,420 stamps and 65,548 crossing slots. Peak box storage fell from 286,656 to 223,808 B and scratch from 9,216 to 7,584 B. These overlapping observations, control structures, queues, stamps and allocator overhead are inside process accounting.

At the three lap ends live usage rose 3,799,158 → 3,800,278 → 3,801,174 B versus 3,851,034 → 3,852,042 → 3,852,938 B. The small drift was 2,016 B versus 1,904 B. Both held 170 slots and 170 banks. Stage 3 heap high stayed at 10,848,532 B at each lap end, Compact at 10,932,500 B. Three laps cannot prove leak freedom.

## Image, motion and integration

**Against Compact** the 760 paired surface observations across 14 cases had identical records, including culling and post-morph heights. They include repeated cameras and pressure variants. Identical records use a common offline reconstruction. All 97 pairs of actual GS RGB captures matched byte for byte. The independent strip and edge audit found single coverage including culled regions, matching record counts and a maximum shared-edge difference of 0.0229 mm over 3,037,248 contacts. None exceeded 1 mm. Of 20,456 culls, none passed the conservative suspect test. There were 22,422 partially blended patch observations and 1,575 full-weight LOD0 observations. All fully weighted LOD0 heights checked exactly.

The ordered traces matched on 19,533 flight, 40,166 turn and 104,254 first-lap records, including address, quadrant mask, preparation, bank generation and weights. The [motion sheet](results/motion.png) covers first detail, reversals, restart, low and high flight, descent, bank and slot tests and updated objects. The Circuit reaches ±504 m, crosses 16 m cell boundaries 1,010 times per three laps and includes small in-cell moves and corner crossings. The sky at lap 1489 agrees with the full source. No new seam, overlap, flicker, delayed detail, height jump or oscillation appeared in the observed windows. Unrecorded images remain outside this check.

- **Held-out route.** The 31 m/s cut included 359 distinct poses absent from the three selection prefixes. Work mean / peak was 3.605 / 7.879 → 3.370 / 6.603 ms with matching counters, 57 paired surface observations and eight matching RGB views.
- **Bank pressure.** The 64-bank turn caused 360 reassignments and 675 fences per build. All 36 sampled surfaces and eight RGB images also matched normal capacity after excluding allocation serials. The separate return test restored the 320-bank limit at update 603. Both arms recycled 119 banks, including 37 at 600. Usage reached 82 banks after release with no more recycling. All 74 sampled surfaces and eight views matched the unrestricted return. Only the diagnostic builds contain the release hook.
- **Logical pressure.** Limiting logical slots to 96 through 159 forced coarse root coverage and 45 cancellations. Restoration to 384 at 160 brought LOD0 back at 165. All 39 remaining sampled surfaces from 173 matched normal capacity. RGB matched normal at 182, 239 and 460. The degraded interval earns no performance credit.
- **Ordinary object.** The static double-sided triangle changed 4,605 pixels at central 1088 versus the normal scene. A separate [mutable object](dynamic.inc) updated vertex positions, colors and content and bounding-box versions every fourth update after draining the queue. It reused the same data between changes. All five views agreed between renderers. The object changed 4,486–21,240 pixels versus the normal scene without changing terrain transfers. See the [updated object at 1096](results/live-1096-panel.png).
- **Collision and error handling.** The [host sampler test](../grid.cpp) used the final generated header. It checked 263,169 nodes including the outer rows and columns plus 786,432 interior and diagonal points. Maximum error was 0.00003052 m. A flipped source bit returned error 11 before play. The separate playable boot reached 825 updates with the ready flag.

### Inherited differences from the canonical source

The offline reference uses all 524,288 triangles of the 2 m grid. Terrain depth is reconstructed from submitted post-morph data and the frozen visibility test. Only RGB is read from the GS. The [seven continuity views](TABLES.md#seven-continuity-views) retain the older partial references separately. The [depth tables](TABLES.md#full-source-depth-error) use horizontal bands [0,32), [32,96), [96,∞) m, the existing 0.0001 m numerical threshold on joint hits and raw depth differences. [Coverage](TABLES.md#coverage-and-skyline) shows both raw counts and interiors after the two-pixel boundary exclusion. [All frames and images](results/visuals.zip) include bounds, worst pixel coordinates, depths, skyline columns and individual RGB comparisons.

- The five settled central views have zero full-source coverage or skyline disagreement. Near P95 / P99 at 1088 are 0.02231 / 0.05242 m. A [central outlier](results/central-1092-panel.png) remains at (33,227) in frame 1092 with 1.274 m error.
- [Legacy 1188](results/legacy-1188-panel.png) and 1980 show the same occlusion at (411,194). The source is at 22.532 m along the view and the drawn surface at 598.267 m. This 575.736 m ray-depth gap crosses an occlusion boundary. It cannot be interpreted as a vertical height difference. Far P95 / P99 / max are 31.856 / 48.938 / 273.347 m. The full grid finds 2,979 missing and 134 extra pixels. Of these, 1,281 missing pixels survive both silhouette bands in (10,49)–(372,135). Skyline P95 / P99 / max are 20.65 / 31 / 33 px with maximum at x=182. The sparse historical view instead reports 26,584 extra ground pixels.
- Worst sampled near P95 in motion was 0.336 m on low flight, 0.543 at the turn, 0.405 on T2, 1.072 on T340, 0.711 on the lap and 0.182 on the held-out path. Near P99 reached 155.632 m at turn 1210. T340 frame 339 differs by 113.335 m at (119,309). Early central 8 still misses 183,345 interior pixels and forced starvation at 155 misses 128,843. Compact has the same discrepancies.

## Scope and disposition

|Condition|Status|Evidence or limit|
|---|---|---|
|Frozen backup and clean recovery|Pass|Draft PR 7, recovery archive, clean 240-update comparison|
|Full work with morph ON|Pass|Every route improved, zero scored updates over 10 ms|
|Selection P99 ≤1 and max ≤2 ms|Pass|0.9045 and 1.1455 ms pooled, all routes within limits|
|RAM within 105% globally and locally|Pass|All twelve matched starts pass with shared costs charged|
|Motion, culling, lighting, geometry and timeliness against Compact|Pass in sampled data|Identical transfers, traces, output counts and RGB pairs|
|Exact agreement with full source|Unmet, inherited|Occlusions, silhouette, early coverage and motion errors persist|
|95% detail within approximately 500.5 ms across systems|Unresolved|Whole Q rectangles include off-camera and stitched points. A common visible-demand definition is still missing.|
|Physical PS2, manual controller acceptance and long-duration stability|Unresolved|PCSX2 boots, host collision check and limited lap count only|

The kernels add fixed code for a 9 × 9 patch and scale with the number of updated rows and emitted records. Renderer cost scales with submitted box parts, packet bytes and active runs. No new world-sized cache was introduced. The existing immutable single-region assumptions and dense selector still scale with map area. A square of side L metres at this resolution needs 4 × (L/2 + 1)² bytes for heights alone, about 64 MiB at 8,192 m and 1,024 MiB at 32,768 m. A larger world needs bounded regional data and invalidation plus new visibility and memory measurements. The far plane establishes neither a measured 4,000 m draw range nor performance on an 8 or 32 km world.

## Delivery

The [selected game](results/game.zip) contains the generated game, runtime, applied renderer sources, linked library, ELF and T1-1 ISO. [Free flight](results/H2-stage3.iso.gz) uses the same ELF **f9ccd8150aac3deb42be894e9b94a969644aac19f4100e9af33bdd097e4db906** and H2.CFG without STAGE2.CFG. No series, trace or film is allocated during manual flight. The expanded ISO SHA-256 is 2e97e0403f6335c593ba22ece41be354d5a229dd2e0550f79b6f5bd324400710.

All 75 new boot receipts were checked. A separate directory using the archived transfers, selected build, restored control and pinned analysis sources reproduced primary.json and diagnostics.json byte for byte. Rebuilding the visual summary and motion sheet from the archived per-frame comparisons, RGB files and raw pairs also matched byte for byte. The [resume instructions](README.md) distinguish this offline replay from full rasterization or a fresh emulator campaign.
