# H2 Stage 4 | Renderer decision

**Adopt links_bounds with geomorphing enabled. Close the current optimization series.** Across 64,488 scored updates in PCSX2 the paired changes saved 0.10988 ms per update (4.26%) and 0.24710 ms at P99 (4.93%). All five routes improved. The peak changed by only 0.025 ms, inside the single-observation band. The strongest benefit is more time available for other work during motion at the same target period. This test establishes no physical console frame rate.

[Measurements](TABLES.md) · [Verification and play](README.md#verify-and-play) · [Image comparisons](results/comparisons.png) · [Large-map handoff](NEXT_LARGE_MAPS.md)

## Control and scope

The fork contained the [complete Stage 3 delivery](https://github.com/PmNz8/tyraX/commit/5607b6f5449634fc205ac3bb7bff429a6a56a2f8) before work began. Its candidate freeze was 25186bae0777dd6af4e7049fb2c7ca0814e038a6. The supplied transport, manifest, extracted project, measured game, manual ISO and archived receipts passed the Stage 3 verifier. Stage 4 branches from the delivery. [PR 7](https://github.com/PmNz8/tyraX/pull/7) stays frozen at 9589c38d45f99c633933e830b774d9a554da4180. No merge or auto-merge was requested. The pinned analysis fixture is 11db1fc65fd18f7ae529dd27fbc3a1230e95a95a. The build chain and [prior clean recovery](../stage2/RESUME.md) are unchanged.

Short controls used the delivered box_copy_blend_pack ELF. Flight, turn and pivot each had three independent current boots plus the archived sample. ISO hashes, normalized profile, camera samples and tracked work matched. Largest spans in ms were 0.000273 mean, 0.000082 median, 0.003010 P95, 0.001357 P99 and 0.007125 maximum. All four stationary reveals took 5.514547 ms. The [pre-test rules](README.md#before-candidate-tests) kept 0.001 ms for means, 0.01 for percentiles and 0.05 for single observations. These are empirical review thresholds. Only the original Stage 3 campaign supplies primary controls.

The measured scene retains the player, camera, projection, 448 × 448 output, 60° FOV, near about 0.1 m and far 51,200 m. The 1,024 m square spans −512 through +512 m on X and Z. The [same FP32 field](../inputs/map.json) is resident. The 2 m LOD0 remains available in flight. All runs use the existing split rules, 16 quarter steps, eight-update transitions, 384 slots, 320 expanded banks and 177,000 native ticks except explicit diagnostic pressure. Missing quadrant count subtracts popcount from 4. AllQuadrants stays 0x0f. No production change reads a route or an update index.

## Gate A

[All prefixes and RAM](TABLES.md#short-screens) include independent terrain and empty measurements. The table below highlights full work in two moving windows and the single reveal after a long absence. Each candidate matched all 63 central and legacy surface observations and seven actual GS images. Detailed times, events, output and internal differences are separate in [screen.json](results/screen.json).

|Variant|Flight 121–419 mean ms|Turn 1184–1195 mean ms|Reveal 600 ms|Turn charge B|Decision|
|---|---:|---:|---:|---:|---|
|Stage 3 ref1|3.9332|4.6826|5.5145|3,523,842|Recovered control|
|links|3.8433|4.5936|5.5041|3,523,842|Keep pointer command reuse|
|bounds|3.7952|4.5535|5.5133|3,523,842|Keep direct refresh|
|keep|3.9335|4.6977|1.3756|3,732,738|Reject doubled lifetime, above 3,700,034 B|
|dwell|3.9342|4.6959|1.3700|3,732,738|Reject the same excess with conditional aging|
|idle|3.9352|4.6861|1.3707|3,548,418|Retest the stationary benefit in combination|
|links_bounds|3.7051|4.4600|5.4982|3,523,842|Select for qualification|
|links_bounds_idle|3.7062|4.4653|1.3676|3,548,418|Reject extra state and later losses|

**Why the pair works.** The [renderer overlay](changes.py) ignores the changing bounds version only in a retained command key for ordinary versioned unlit, untextured, non-patch strips with matching position and many-color versions, standard scale and no immutable or refined streams. Commands refer to the current buffers. Keys still identify the arrays, program, primitive state, count and slices. The existing per-draw state flag and DMA lifetime fences remain. Actual bounds, stamps, clipping and baked content keep their real invalidation. The [VU0 refresh](bounds.inc) scans successive groups of four in the original min/max order, handles the tail and writes the eight corners into an existing part. Initial construction and box merging stay unchanged. These changes apply to the generated renderer, without modifying installed engine files.

An [independent audit](results/confirmation.json) compared 161,217 refreshed boxes against ordinary CoreBBox construction and [re-encoded 38,673 replayed command blocks](check_packet.inc) before issue. All byte checks passed, including state emission. The heavier audit has its own ELF. Repeating the light pair gave 3.70510 and 4.45888 ms in the two moving windows. The [freeze](https://github.com/PmNz8/tyraX/commit/6c11fc80c3f810b11190abe79b0cf65a47b095ca) predates the full campaign. Only this link entered qualification.

**Why retention lost.** Extending the baked lifetime from 250 to 500 updates helped the long reveal. Aging inactive complete strips half as fast when any complete strip was reused also kept unrelated data alive. Both increased peak baked bytes on turn from 471,552 to 581,280 and exceeded its charged limit. Restricting grace to periods without observed strip rewrites passed short RAM. In the [one-lap check](TABLES.md#exploratory-lap) the triple averaged 1.82391 versus 1.82414 ms for the pair, a difference below control variation. Its charge rose by 12,288 B relative to the pair. It lost 0.388 ms against Stage 3 at 841 after restarting and 0.237 ms at 1449. Keeping the original policy avoids a workload-sensitive trade for one event. None of the rejected policies is enabled.

## Gate B

Windows PS2DEV v2, EE GCC 15.2.0, PCSX2 2.8.2, software GS, unlimited host speed, ISO boot and HostFS off. Each receipt checks the embedded ELF entry through PINE. Guest work runs through endFrame and excludes clock-only pacing. Count uses 294,912 ticks/ms, a 4,920,115-tick deadline and twelve calibration intervals. Exclude only update zero from each independent boot. The [tables](TABLES.md#scored-work) give pooled distributions per route, maxima, counts, runs over threshold, startup, periods and separate timers.

|Route|Boots|Scored|Mean ms, Stage 3 → 4|P99 ms, Stage 3 → 4|Peak ms, Stage 3 → 4|Above 10 / longest|
|---|---:|---:|---:|---:|---:|---:|
|T1|3|29,337|2.8332 → 2.7081|4.9767 → 4.7286|6.3523 → 6.2847|0 / 0|
|T2|3|7,197|3.0772 → 2.9249|5.0733 → 4.8520|6.6034 → 6.6167|0 / 0|
|T320|2|2,998|3.2169 → 3.0442|4.8662 → 4.6293|6.6036 → 6.6167|0 / 0|
|T340|2|2,998|3.3438 → 3.1694|5.1963 → 4.9090|6.6036 → 6.6167|0 / 0|
|Circuit, three laps per boot|2|21,958|1.8802 → 1.8221|5.0341 → 4.8017|7.5625 → 7.5375|0 / 0|
|Overall|12|64,488|2.5775 → 2.4677|5.0137 → 4.7666|7.5625 → 7.5375|0 / 0|

Median work fell from 2.5775 to 2.4727 ms and P95 from 4.6181 to 4.3821. Of 64,488 matched updates, 55,434 became faster and 43,314 gained more than 0.05 ms. Only four lost more than 0.05 ms. Both Circuit boots reproduced losses of 0.0602 and 0.0515 ms at 4368 and 10606, with no blend or strip write there. The respective 3-update sums increased 0.0734 and 0.0096 ms. Over 31 they increased 0.0153 and 0.0088 ms in total. Individual work stayed below 1.435 ms and the period change was below 0.0001 ms. The two repeated small losses are real observations, with no accumulating delay. See [the paired events](results/primary.json).

The first T2 settled window changed by −0.0002 ms and restart improved from 3.8945 to 3.6784 ms. In-place rotation changed by +0.0005 ms. The 19.98 and 39.96 m/s sweeps, corner, small in-patch moves, ascent, high flight, descent, return and late window all improved in mean work. Selection P99 on T340 rose 0.0143 ms, with mean selection slightly lower and a 0.2873 ms improvement in full P99. The [moving windows](TABLES.md#motion-and-stops-on-first-boots) include the first boot of each type. Both Circuit runs reach ±504 m, with 1,010 crossings of 16 m cells each. On the separate 31 m/s cut, 359 distinct poses were outside the three selection prefixes. Mean / peak went from 3.370 / 6.603 to 3.192 / 6.598 ms.

**Startup and scheduling.** Height read and verification rose from 5,288.03 to 5,290.75 guest ms for the same file at sector 2080. Bounds took 20.17 ms and setup about 0.41 ms. The first detailed plan ended 0.35–0.38 ms later on T1 and Circuit and 17.06–17.08 ms later on T2 and both straight routes, roughly one extra field there. This is a one-time startup cost. The difference is already present at the end of update zero. The measurement does not establish a specific I/O cause. No precomputation moved to startup. From that first end to the first non-fallback plan the difference was −0.034 to +0.013 ms. Plan indices remained 8 or 9. Work summed from publication over 3 and 31 updates improved in every boot. No visible-detail update was deferred relative to Stage 3.

Mean actual period remained 16.68333 ms. P99 / max went from 16.68550 / 16.70780 to 16.68604 / 16.70571 ms. Corresponding camera delay went from 0.00232 / 0.02463 to 0.00306 / 0.02252 ms. Mean deliberate wait rose from 14.08076 to 14.19061 ms. There were no field overruns or late periods under the existing definition. The wait loop is unchanged and does no rendering.

**Returns.** An unchanged eye and horizontal direction dot product below −0.99999 identify reversals. In six long returns, 36 patches reappeared after gaps up to 301 updates. Work averaged 5.4940 → 5.5083 ms. The 3 / 31 sums went from 8.5028 / 40.5171 to 8.5111 / 40.5335 ms. This small loss is included in the decision. There were no new blends or packs on those updates. The other 18 reversals averaged 2.2384 → 2.2094 ms and their sums changed from 4.9463 / 37.5822 to 4.9090 / 37.4841 ms. The worst work remains the first Circuit publication. All reversal poses, gap lengths and adjacent sums are archived.

## Where the savings came from

Mean endFrame fell from 1.11151 to 1.00175 ms. Its P99 fell from 2.35031 to 2.10583 and peak rose from 4.79081 to 4.80312 ms. Mean select / native / blend / pack was 0.39030 / 0.02048 / 0.13417 / 0.18428 ms. Visit includes blend and pack. The full-work improvement closely follows the endFrame improvement. Do not add the nested scopes.

In the [exclusive probe](TABLES.md#exclusive-renderer-probe), moving flight took 4.1267 → 3.8831 ms compared to 3.9334 → 3.7051 ms in light runs. BoxScan went from 0.2897 to 0.1543 ms. RetainBuild fell from 0.1368 to 0.0052 ms and RetainReuse rose from 0.0019 to 0.0394 ms. Command builds fell from 18,334 to 862 while hits rose from 919 to 18,391. VIF volume stayed at 245,135 quadwords with 19,336 launches. The same bytes of bounding input were scanned, with no new baked builds. Hard-turn command builds fell from 821 to 120. At the long reveal the probe still saw 65 baked builds, 62 command builds and 169,248 bytes copied. Sampled waits there were only 0.0009 ms. This says little about GS or VU ceilings on other workloads.

|Light window|Stage 3 ON / M0 ms|Stage 4 ON / M0 ms|Work difference before → after|endFrame difference before → after|
|---|---:|---:|---:|---:|
|Flight 121–419|3.9334 / 2.7987|3.7051 / 2.8002|1.1347 → 0.9049|0.5788 → 0.3487|
|Turn 1184–1195|4.6826 / 3.7646|4.4600 / 3.7653|0.9180 → 0.6947|0.3896 → 0.1711|

M0 disables distance morphing while retaining required boundary constraints. Its flight mean rose 0.00146 ms. Only ON qualifies. The ON–M0 gap includes writes, packing and renderer work. Traces matched between stages in both modes. Within a stage, disabling distance morphing changed weights on 18,363 flight and 35,724 turn records, confirming a distinct control. Timing probes, traces, synchronized captures, pressure configurations and controls contribute no performance credit.

## Memory

[Matched memory, process and laps](TABLES.md#matched-memory) use five no-terrain boots. Camera, recorder size and sample indices match each corresponding terrain run. Live uses the simultaneous heap difference, reserved includes free allocator space and high-water uses matched per-update highs. All include fixed terrain symbols and observed stack. The conservative envelope uses the terrain heap high minus the minimum empty heap, plus 1,062,678 B static and 832 B observed stack. Observers are present in both arms. The process table also retains them in full.

Use the same Compact load-minus-static and empty heap floor anchors as Stage 3 for shared charges only. Add positive image growth outside terrain statics and any positive empty-floor growth. No new common heap floor was measured. The Stage 3 peak is 4,286,798 + 6,468 = 4,293,266 B. Stage 4 is 4,278,350 + 6,724 = **4,285,074 B**. The image grew 256 B. The old 6,468 B is already part of both comparisons. The peak is 8,192 B lower, an allocator-scale difference. No guaranteed capacity saving is assumed.

|Matched route|Stage 3 charged B|Stage 4 charged B|Floor of 105% B|
|---|---:|---:|---:|
|T1|3,998,002|3,998,002|4,197,902|
|T2|3,457,026|3,457,026|3,629,877|
|T320|3,276,594|3,276,594|3,440,423|
|T340|3,465,010|3,465,010|3,638,260|
|Circuit|4,293,266|4,285,074|4,507,929|

All 12 starts pass separately. Peak Circuit live was 4,229,526 B, 112 B above Stage 3. Reserved and high-water were 4,237,910 B. With the 3,921,444 B recorder present, load + process heap high + tracked stack reached 16,499,520 B. Subtracting minimum sampled free from 32 MiB shows 17,633,608 B unavailable including reservations. These are distinct observations. The stack hook does not cover every system stack.

Both arms reached 170 logical slots and 170 expanded banks. Main runs observed up to 616,992 B baked, 117,504 awaiting release, 49,267 retained, 223,808 in boxes, 528,420 stamps, 65,548 crossing slots and 7,584 scratch. The shared pools include in-flight and protected data. These overlapping measurements already contribute to the envelope. At lap ends live was 3,799,270 / 3,800,390 / 3,801,286 B with a stable 10,840,084 B process high. The same 2,016 B live drift occurs in Stage 3. Three laps cannot rule out a long-term leak. Under forced pressure, capture-build heap highs were 17,069,204 B on the 64-bank turn, 16,840,852 B on bank release and 16,053,396 B on logical recovery. Each was within 384 B of its corresponding Stage 3 capture. [Observer sizes and live/reserved peaks](TABLES.md#independent-captures) separate these diagnostics from primary accounting.

## Quality and recovery

**Compared with Stage 3.** All 64,500 primary poses and per-update output checks agreed. Separate internal counters also agreed in the light record. The exclusive probe captures the reduced command work. Both arms submitted 2,140,457 patches, 245,898,592 triangles and 3,938,919 packages with a 7,136 triangle peak. Both recorded 23,789 native preparations, 1,723,280 blends, 1,445,728 strip writes, 89 deferred scored updates and 52,122 scored updates containing LOD0. Flight, turn and lap ON traces matched on 19,533 / 40,166 / 104,254 ordered records respectively.

Across 14 cases [the comparison](views4.py) checked 760 paired post-morph surface observations, including culling, and 97 paired GS RGB frames. No changed transfer or RGB pixel. [Examples](results/comparisons.png) show actual Stage 3 and Stage 4 captures and absolute differences. Camera and record hashes agree with the archived per-frame reconstruction inputs. This allows reuse of the [independent full-grid rasterization and edge checks](../stage3/results/visuals.zip) without rerendering identical input. There were 3,037,248 shared contacts with maximum difference 0.0229 mm, none over 1 mm, single coverage, no suspicious rejection among 20,456 culls, 22,422 partially blended patch observations and 1,575 full-weight LOD0 observations with exact source heights. No new seams, overlapping surfaces, jumps, stale returns, oscillation, shading changes or flicker appeared in the sampled sequences. Uncaptured views remain outside the pixel test.

**Compared with the canonical 513 × 513 grid.** The [band tables](TABLES.md#full-source-depth-error) retain raw ray-depth P95, P99 and maximum, frame indices, pixel locations and source/drawn depths for 524,288 triangles. Bands use horizontal distance [0,32), [32,96), [96,∞) m. Shared-hit tolerance remains 0.0001 m. The [coverage table](TABLES.md#coverage-and-skyline) shows raw counts alongside interior counts after the two-pixel boundary exclusion.

- Early central frame 8 still misses 183,345 interior pixels. Legacy 1188 misses 2,979 raw and 1,281 interior pixels, with skyline error up to 33 px. At (411,194) ray depth changes from 22.532 to 598.267 m across the source and displayed surfaces. This 575.736 m occlusion difference is along the view ray. It does not measure vertical height error.
- Worst near P95 in the moving T340 sample is 1.072 m at 344. Near P99 reaches 107.933 m at 340. At 339 the maximum is 113.335 m at (119,309). These limitations already exist in Stage 3. The common 95% within about 500.5 ms goal remains unresolved until comparable visible demand is defined. The old whole-rectangle test includes off-camera and stitched points.

**Pressure and ordinary objects.** Under 64 banks both stages had 360 reassignments and 675 fences. All 36 surface samples and eight RGB images also matched normal capacity after excluding allocation serials. In the separate pivot test, capacity returned to 320 at 603. Both recorded 119 reassignments, none after release, and reached 82 banks. All 74 samples and eight images matched the normal pivot. With 96 logical slots through 159 there were 45 cancellations. Restoration to 384 at 160 returned LOD0 at 165. All 39 sampled surfaces from 173 matched normal, as did RGB at 182, 239 and 460. Earlier degraded frames were compared to the same pressure in Stage 3.

The static double-sided test triangle changed 4,605 pixels at central 1088 versus the normal scene. The [mutable test](../stage3/dynamic.inc) changes positions, colors and versions every fourth update after the queue drains. Its five captured views changed 4,486–21,240 pixels versus normal. Both tests preserved all terrain samples and matched their original object views. The [host collision test](../grid.cpp) checked 263,169 nodes and 786,432 interior or diagonal points against the actual game header. Maximum error was 0.00003052 m. Corrupt input stopped with error 11. The manual ISO reached ready state and 872 updates in the boot sample.

## Decision record

|Condition|Status|Scope|
|---|---|---|
|Reproducible main work gain and zero updates over 10 ms|Pass|Twelve ON boots, one locked build, all route means and work percentiles improved|
|No material shift into waits, startup or later work|Pass with disclosed costs|Up to 17.08 ms once at startup, four isolated losses over 0.05 ms and marginally slower long reveals. Same publication indices, no compounding delay|
|Global and local RAM limits|Pass|All charged comparisons within the original Stage 3 footprint|
|Scene, coverage, LOD0, motion, return timing, geometry, culling, colors and ordinary objects|Pass in sampled data|Identical output checks, traces, surface records and captured pixels|
|Collision, pressure and recovery|Pass|Host grid checks and separate bank and logical limits|
|No worse than Stage 3 versus full source|Pass for matched samples|Exact inputs to the existing reference checks|
|Exact full-source agreement|Unmet, inherited|Early fallback, silhouettes and occlusion discrepancies remain|
|Common 95% detail deadline|Unresolved|Needs a shared visible-demand metric|
|Long-duration memory stability, controller feel and physical console performance|Unresolved|Beyond these automated observations|

All 123 new boot receipts passed verification. A separate offline directory reproduced the five JSON reductions and the comparison panel byte for byte, and reproduced the tables. The [manifest](results/manifest.json) identifies the measured source, library, ELF and both images. Only the selected build is presented for play.

**Recommendation.** Keep the two localized renderer changes. The remaining long reveal occurs six times among 64,488 scored updates. Tested retention either exceeded a local memory limit or had a negligible net lap benefit and a later penalty. The remaining DrawNow and Submit time alone does not establish avoidable work. There is no measured reason to start another optimization campaign on this resident scene. Move next to the [large-map investigation](NEXT_LARGE_MAPS.md). No streaming, IOP, storage or large-map implementation is included.
