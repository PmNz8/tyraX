# H2 large maps · PC decision

**Keep the directional cut with 64-cell pages and the small movement guard as the first integration candidate. Keep the two-sided cut for frequent reversals. Neither meets the 95% / 500.5 ms goal consistently at 4,096 m.** Preserve the current game RAM limit. The investigation supports a bounded architecture, but the cost and latency of turning available heights into stable geometry need work before engine integration.

[Raw measurements](results/raw) · [All cases and events](results/TABLES.md) · [Cost model](MODEL.md) · [Reproduce](README.md) · [Research](RESEARCH.md) · [Backup](RESUME.md)

## Scope and evidence

The [complete Stage 4 delivery](https://github.com/PmNz8/tyraX/tree/c832580a9f3cfa66977aa6e0c0528c6d1ce505aa/experiments/heightmap-2m/stage4) is frozen in [draft PR 8](https://github.com/PmNz8/tyraX/pull/8). The earlier 6c11fc80 identifies a candidate before qualification. The new branch changes only the host experiment and its parent index. It uses no new engine build, emulator run or ISO.

The [immutable terrain](data/master.json) has 16,385² FP32 samples over 32,768 m per axis at 2 m. The [Hesiod project](data/world.hsd), [unscaled channel probe](data/probe.exr), [generation record](data/world.json), [preview](data/preview.png) and [full-resolution relief overview](data/master.png) document the input. SHA-256 is `f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30`. A single native Y FLOAT export avoided tile seams. Generation took 104.94 s with a sampled process peak of 4,369,813,504 B. The [recovery instructions](README.md) cover the native batch crash and the offscreen workaround.

The [protocol](METHOD.md) and [limits](contract.json) were frozen in 680b1d35 before ranking. [Selection history](GATE.md) distinguishes initial controls, independent exposure and scaling, the held-out ridge, and later targeted tests. [Totals](results/totals.json) cover **166 distinct configurations, 113,186 updates, 11,722 sampled views and 27,007,488 rays**. Observations include event instants, +30 updates and regular 15-update intervals. Ratios pool sampled first hits. Event sampling overweights transitions compared with a continuous recording. No single score decides the choice.

For each first source hit, require a drawn hit, the prescribed resolution at the same XZ, completed contributing vertex weights and vertical error within max(0.25 m, 0.008 times horizontal distance). A hit within 32 m needs actual 2 m heights. Slow media, missing geometry and incomplete morphs receive no special credit. A 95% event pass means that fraction of reference hits passes **at +30**, not that 95% of a tree was touched. First and sustained times are separate observations. A missing pass is censored at the end of the window.

## What changes with budget

All rows here use pages of 64 cells, the disc scenario, unguarded original trials, a 4,096 m horizontal radius and identical cameras. The first pair allows 7,168 triangles and 4,499,327 B. The second allows 12,288 and 6 MiB. The third allows 20,480 and 8 MiB. Other than turn and ridge, some intermediate cases were deliberately omitted.

|Route|View, primary|Axis, primary|View, 6 MiB|Axis, 6 MiB|View, 8 MiB|Axis, 8 MiB|
|---|---:|---:|---:|---:|---:|---:|
|Turn, stop and restart|34.0%|23.6%|64.7%|65.1%|73.3%|80.0%|
|Held-out ridge|26.3%|17.9%|64.7%|60.4%|76.0%|79.9%|
|Three laps|16.6%|13.3%|78.5%|66.9%|88.4%|92.1%|
|Climb, 500 m flight and landing|58.9%|37.1%|86.2%|76.9%|89.5%|88.4%|
|Walk|15.4%|12.9%|—|—|81.2%|81.6%|
|1,921.92 m out and back|28.7%|9.0%|—|—|94.3%|89.8%|
|Flat start|34.0%|20.7%|—|—|70.3%|76.6%|
|Opposite world corners¹|63.2%|63.2%|—|—|70.3%|70.3%|

¹ Includes an explicit jump. Ordinary flights use 20 or 40 m/s. The high route prescribes a 498 m climb or descent in 240 updates to exercise rapid changes in AGL. It is an aggressive vertical transition. A flat patch still needs the required sample spacing.

Across the **32 event deadlines** on turn, ridge, three laps, high, walk and long, view and axis both passed **0/32** at the primary point. At 8 MiB they passed **12/32** and **11/32**. View eventually held 95% through the last observation on 30 of those 32 windows, axis on 17. Repeated laps are correlated. These counts describe the scripted events only.

![Visible detail and slot occupancy](results/recovery.png)

**Direction and timing.** At the high setting on turn, axis covered 97.7% at +30 after reversing compared with 87.3% for view. After the short return these became 93.6% and 86.5%. View ended the stop at 98.6% against 96.0%. Axis wrote 3,288 surfaces against 8,212 but charged 364,856,384 expanded record bytes against 353,959,168. Square, the simpler direction-free control, pooled 75.7%, above view's 73.3% here. It ended the stop at 84.0%. Ahead consumed 26 reads against view's 23 for the same 73.3% and left 57,344 B unused. View dominates that prediction on this test. Directional bias does not win every camera sequence.

**Cold start.** Even ideal transfers have to complete the dependency chain. From a 256 m base, each of seven refinements needs eight updates and complete parents. This alone puts a fully weighted 2 m interior beyond 30 cold updates. In the high-budget turn both finalists first crossed 95% at observation 75. A 0.5 s cold guarantee needs explicit preloading, a different publication schedule or a different geometry representation. More bandwidth alone cannot fix it.

**Pressure and returns.** Six temporarily admitted slots left view at 21.8% and axis at 14.6% just before release. At +30 after restoring capacity they were at 50.1% and 49.4%. At +45 both passed and remained above threshold to the end of the observation, with 98.6% and 96.2% finally. This is the 20,480 triangle point. The separate 13-slot teleport stress for view produced 79 cancellations, four rejected late completions, 27 evictions and 14 reloads. A second same-key completion fixture verified that an obsolete token cannot replace the current page. No protected eviction succeeded.

**Long absence.** In 6,121 updates, primary view filled 59 slots, evicted 31 pages, reloaded 15 and transferred 1,740,800 B. It returned to 68.3%, the same settled percentage as at departure. The high setting used 81 of 124 slots with 86 reads, 1,634,304 B transferred, 96,256 B wasted and no eviction. Its final home view recovered to 98.6%, but at +30 it was 88.8%. Across the trip 862,563 of 914,272 source hits passed, **94.34%**, 0.66 percentage points below 95% even in aggregate. Within 32 m, 455,745 of 461,492 passed. Of all failures, 43,153 hits had incomplete weights, 15,124 were too coarse and 7,420 exceeded the height tolerance. These categories overlap. This separates publication latency from media availability.

## World size, draw radius and service

For the isolated size test, reuse the same master coordinates around (+512, +1536), camera turn and 512 m radius. The 1,024 m crop touches the physical limit. The 4,096, 8,192 and 32,768 m crops all gave **448 selection tests, 336 support tests, 1,515 surface writes, 18 reads, 339,968 transfer bytes and 3,807,182 peak occupied bytes** in 302 updates for view. The smallest crop gave 410, 334, 1,451, 16, 301,056 and 3,773,134 respectively. The full coarse base is charged even on crops. No world-size tree scan or extra RAM directory is hidden in this comparison. The offline files still grow with area.

|Turn radius|View / axis, primary|View / axis, 6 MiB|View / axis, 8 MiB|
|---|---:|---:|---:|
|512 m|59.2 / 65.8%|72.1 / 75.2%|78.3 / 81.9%|
|1,024 m|57.7 / 63.7%|71.6 / 73.6%|76.4 / 81.9%|
|2,048 m|53.8 / 55.9%|70.9 / 70.2%|74.3 / 81.5%|
|4,096 m|34.0 / 23.6%|64.7 / 65.1%|73.3 / 80.0%|

The square cover reserves 81 roots at 4,096 m, leaving 40 splits in the primary geometry budget. At 512 m it leaves 62. The larger radius changes the source-hit population as well. The full [tables](results/TABLES.md) carry error, traffic and work in addition to ratios.

|Media assumption, view64 turn|Primary|8 MiB|Longest installed request delay, 8 MiB|
|---|---:|---:|---:|
|Ideal|34.8%|74.8%|0 ms|
|Fast|34.7%|74.8%|133.47 ms|
|Disc|34.0%|73.3%|800.80 ms|
|Slow|29.0%|56.6%|2,352.35 ms|

At 20,480 triangles, view32 transferred 270,336 B in 41 reads for 68.7% on disc. View64 transferred 432,128 B in 23 for 73.3%. Larger pages spend bytes to reduce seeks. At the primary point the same change gave 31.4% to 34.0%, with 165,888 B versus 356,352 B. A 12 MiB ceiling at fixed high geometry did not improve either view page size over 8 MiB. Capping the cache at 256 slots also leaves part of the largest allowance unused. These profiles are sensitivity assumptions, never physical DVD measurements.

## Memory trade and host work

[Full cost derivation](MODEL.md) · [All candidate limits including rejected layouts](results/budgets.json.gz)

|4,096 m turn, view64|Primary|6 MiB|8 MiB|
|---|---:|---:|---:|
|Full model B|4,484,942|6,279,150|8,380,974|
|Occupied peak B and update|3,803,982 @ 43|4,849,134 @ 45|6,661,550 @ 125|
|Peak useful triangles|6,712|11,312|18,488|
|Peak patches / packet estimate|201 / 269|339 / 434|558 / 691|
|Peak records / degenerates|13,486 / 1,596|21,736 / 3,000|34,190 / 5,244|
|Surface updates|1,043|5,281|8,212|
|Selection tests|18,422|31,502|51,442|

The high reservation is **3,881,647 B above** the preferred limit, about 86.3% extra. Even the intermediate reservation exceeds it by 1,779,823 B. At 12,288 triangles, view32 squeezed into primary with six slots but achieved just 1.4% on the turn. At 20,480 with 6 MiB, 13 slots gave 1.8%. View64 could not reserve four slots at either of those tighter points. Under-reserving the page working set starves parents. At primary, the 64-cell ledger leaves just 14,385 B of headroom under the model. This cannot establish a full game fit.

On the long view trip, occupied median / P95 / P99 / max were 4,484,942 B throughout those four statistics at primary, first reaching peak at 2,309. At high they were 7,631,918 / 7,648,942 / 7,648,942 / 7,648,942 B, peak first at 4,887. The three high-budget lap ends were identical at 27 resident slots and 6,729,646 B for view, 20 and 6,610,478 B for axis, both with zero queued or retiring grids. This is a finite repetition check.

|High turn, view64, per update|Mean|P95|P99|Max @ update|Total|
|---|---:|---:|---:|---:|---:|
|Node tests|142.5|633|641|645 @ 12|51,442|
|Dependency tests|373.2|414|421.2|486 @ 194|134,742|
|Lookups|49.4|128|201|201 @ 0|17,840|
|Changed patches|90.4|330|364.2|393 @ 194|32,626|
|Height samples|89.6|327|327|327 @ 5|32,340|
|Blended vertices|1,842.6|6,966|7,776|8,343 @ 134|665,172|
|Surface bytes|8,063.2|28,512|33,566.4|35,964 @ 134|2,910,816|
|Records|30,640.5|34,116|34,140|34,190 @ 264|11,061,224|
|Estimated packets|619.6|690|690|691 @ 264|223,666|

The queue peaked at 18, three reads were in flight, up to 159 surfaces were pending and 58 retiring grids coexisted at update 187. Of 361 updates, 279 reused selection. The [reduction](results/metrics.json.gz) supplies the corresponding distributions, totals and worst-frame positions for every recorded column in every case.

## Precision, stability and defects

![Request, residency, pending work, mesh, error and passing hits](results/layers.png)

The [independent fixtures](results/checks.json) passed a sloped-cell diagonal, plane, empty sky, world edges, page boundaries, containment and exact return. Direct intersections against all 512 triangles of a separate random field agreed on 784 rays including 484 hits, with maximum depth difference below 2 × 10⁻¹⁴ m. On the original 513² H2 source the equivalent full-detail cut matched all 18,432 rays, including 17,759 hits. This tests reference continuity. The historical [Stage 4 report](../stage4/REPORT.md#quality-and-recovery) still records early missing pixels, a 33 px skyline discrepancy and a 575.736 m ray discrepancy on different captures.

- The observer found unique ground coverage in tested mesh rectangles. The maximum shared height difference was **0.03052 mm** over 136,889,610 contact probes including repeated edges and corners, below 1 mm. All 330 additional fixed-pose reversal frames were checked. The final grids returned bit for bit. A retained grid still moved by as much as 9.55 m in a single step on a coarse residual. Eight weights do not guarantee that steep terrain looks smooth.
- At the high turn setting view had 64 misses and 22 extra hits against 88,232 reference hits. Absolute vertical P95 / P99 / max were 2.577 / 6.641 / 39.161 m. Common-hit ray errors were 14.119 / 50.528 / 2,567.744 m. Top silhouette was 0 / 1 / 1 px. The large ray error at update 120, pixel (9,0), is an occlusion change. A watertight mesh does not ensure the right silhouette.
- Across cases the largest vertical error was 79.526 m at lap start, pixel (16,2), world (+5705.06, +9378.58). Largest ray error was 4,095.056 m at high start, pixel (29,8), source XZ (−1142.42, +11504.55). The largest skyline difference was 20 of 48 rows at edge start, column 0. All cases retain the exact locations. Finite screen samples cannot prove the absence of subpixel artefacts.
- **Unsafe cold view.** The 256 m fallback was 2.099 m above the camera in the first high-route observation. The [stationary diagnostic](results/admission.json.gz) found collision available from update 3 and clear sight at the eye from 11. Agreement to 0.25 m with at least 0.1 m clearance held from 32, about 534 ms after the base. Sustained visible 95% and agreement required 64 updates for high-budget view and 65 for axis. Primary never passed in 181 observations. Keep the cold failure in the benchmark. A real spawn must gate movement and presentation separately.
- **Threshold oscillation.** During updates 90–179 of ±2.5 cm jitter, primary view admitted and retired 45 splits, axis 157. At high, view rewrote 1,357 surfaces and axis 403. The separate guard runs reduced each of those counts to zero in this window. The outer cover still follows the actual camera. The turn scores were unchanged. On ridge and laps the largest loss was 0.181 percentage points. Keep the guard, test heading thresholds separately and do not infer general temporal stability from this one pattern.
- Collision waits are explicit. The largest returned height difference was below 3 × 10⁻¹³ m against independent triangular interpolation. The immutable source and old-token tests do not exercise live terrain editing.

## Portable finalist check

[Kernel](cut.hpp) · [Standalone program and adapter](host.cpp) · [Parity replay](compare.py) · [Per-update timings](results/native)

The fixed-array C++17 implementation owns priority selection, closure, incremental state, hash lookup, FP32 phase and border calculations and ordered draw tiles. It accepts completed page IDs and pointers from the shared media model. It has no master, file reads, Python or renderer dependency. The x64 maximum-sized core took 92,280 B, including its workspace and grids. That process layout is separate from target reservations. Smoke tested missing data followed by a flat resident field.

All 138 finalist configurations matched over **103,550 updates**. The checks include desired order, ready demand, split order and phases, leaf keys, triangle, degeneracy, packet and record counts, plus **799,643,178** bitwise height comparisons including retained parent grids. Equal phase signatures, height bits, base and tile order give the same input to the quality observer. The host scheduler is shared, so this does not independently validate a C++ DVD implementation.

|Disc turn, 64 cells|Host Python mean / P95 / P99 / max ms|C++ kernel mean / P95 / P99 / max µs|
|---|---:|---:|
|View primary|0.782 / 1.281 / 1.484 / 1.786|10.57 / 20.60 / 34.42 / 67.00|
|Axis primary|0.796 / 1.303 / 1.643 / 2.308|10.54 / 20.50 / 25.84 / 48.40|
|View 6 MiB|1.482 / 2.255 / 2.807 / 3.915|24.45 / 41.40 / 63.48 / 71.50|
|Axis 6 MiB|1.478 / 2.336 / 3.120 / 3.923|23.34 / 39.90 / 58.80 / 90.00|
|View 8 MiB|2.428 / 3.569 / 4.631 / 16.051|44.59 / 72.00 / 115.52 / 132.00|
|Axis 8 MiB|2.758 / 4.688 / 5.557 / 22.475|44.55 / 73.70 / 116.18 / 143.20|

One host process per group, serial cases, NumPy vector operations, OpenBLAS limited to one thread and a native single-thread ray observer. Process working-set peaks were 320,282,624 B for simulation including reference, 137,388,032 B for replay and 90,497,024 B for plots. The source is memory-mapped. These are process peaks, not the size of the full file. Host timing scopes differ and cannot be divided to estimate a console speedup. Scheduling jitter, interpreter work, caching and CPU frequency were not controlled as a hardware benchmark.

## Proposed integration contract

1. Keep the previous **links_bounds** build as the regression fixture. In a separate future prototype, implement the guarded view policy with an optional axis priority for reversal-heavy workloads. Hold 4,499,327 B as the first whole-terrain ledger limit. Keep a second high configuration solely as a quality reference. Do not silently fund it from the game.
2. Expose read-only completed records, stable revision and request tokens, bounds validity, explicit collision wait and a startup admission predicate. Gate camera release on verified ground agreement and clearance. Count all pre-roll time, bytes and surfaces. Keep the last complete parent, enforce common boundary phases and wait for actual downstream fences before reuse.
3. First test reducing coarse geometry outside the view and preparing compatible child surfaces in parallel with parent transitions. The 40-split ceiling and the seven serial fades are distinct constraints. Preserve conservative coverage and all cold and turn deadlines. Reuse the same input and held-out comparisons before accepting either change.
4. Only then measure charged allocations, real sector locality and scheduling, pack and submit work, textured paths, material and DMA lifetimes, clipping and animation on TyraX. The historical 7,136 triangle peak and 2.468 / 4.767 / 7.537 ms mean / P99 / peak concern the small resident PCSX2 fixture. The earlier links saving covered a limited untextured path. The eventual 10 ms terrain target, physical hardware and sustained frame rate remain unverified.
