# H2 large maps 5 · EE terrain qualification

**Keep corrected D2 as the only candidate for integration. The 10 ms target remains open.** On the same 33 logical updates, mean selection through a ready position bank fell from 404.3354 to 8.7207 modeled ms, a factor of 46.37. Including the renderer and GS completion brings D2 to 9.8744 ms, with 36 of 99 samples above 10 ms. The high cost of cold grid updates and sustained 4500 pressure matters more than the pooled mean.

| Gate | Decision | Evidence |
|---|---|---|
| Correctness | Pass on recorded inputs | 50 matched host trials, 1,056 main and 401 independent native updates. Original tolerances. [Visibility](results/VISIBILITY.md) and [native comparison](results/ACCURACY.md) |
| Quality | C1 preserved, historical misses remain | Identical outcomes in every [deadline](results/EVENTS.md), [window](results/WINDOWS.md) and [movement check](results/GROUND.md) |
| RAM | Pass on the requested comparison | 3,580,030 B with 51 slots and the full engine reservation. [Integration sensitivity](MEMORY.md) remains open |
| Performance | Large confirmed gain, misses 10 ms | Main service P95 12.059 ms, peak 19.227 ms. [Per-tape distributions](results/TAIL.md) |
| Measurement | Reproducible emulator evidence | Calibrated EE Count, separate check and timing builds, real TyraX submission. Physical PS2 and a full DVD runtime remain untested |

## What changed

The reference is [C1 at 1dec7747](https://github.com/PmNz8/tyraX/tree/1dec77473285d1d974e76f77b3c8f1c711bc20a1/experiments/heightmap-2m/large-maps-4). The branch, archived package, 709 manifest entries, source hashes and [control slices](results/input-controls.txt) matched. The unchanged preflight reproduced 165 witnesses. The new C control measured 406.0738 ms through GS on the original updates against 406.0752 ms archived, inside repeat variation. It omits the historical dry replay after the frame. The old independent 187.8437 ms dry run in stillness helps identify traversal cost. Subtraction would mix different passes.

The following means use the same eight windows, 21 scored steps per pass, one warm-up and three measured repetitions. The original C1 lacks the added 4500 window. The version column follows the actual build order and the [source map](results/SOURCES.json). RAM is the same 51-slot projection throughout.

| Build | Bake ms | Pack ms | CPU ms | Service ms | Projected B | Hypothesis and decision |
|---|---:|---:|---:|---:|---:|---|
| C | 45.653 | 483.902 | 530.192 | 532.058 | 4,749,438 | Keep the C1 diagnostics as a control |
| M | 39.590 | 483.529 | 523.757 | 525.602 | 4,749,438 | Suppress only the FP64 motion audit. Measurable but insufficient |
| L | 39.065 | 482.914 | 522.597 | 524.451 | 4,749,438 | Move inner-loop accounting into validation |
| V | 39.082 | 9.261 | 48.961 | 50.807 | 4,608,062 | Reject outside subtrees and classify before materializing leaves. Keep the two-tile adapter and guarded tests together |
| R | 39.090 | 5.806 | 45.514 | 47.360 | 4,611,454 | Reuse masks within a tick. Keep despite the small table |
| P | 39.089 | 5.468 | 45.176 | 46.376 | 3,579,262 | Write directly into two protected Vec4 banks. Keep, including the observed heap increase |
| Float | 1.968 | 5.490 | 8.076 | 9.267 | 3,579,262 | Reject. Extending validation to 53 steps found 4,434 grid errors over 0.1 mm |
| D1 | 2.892 | 5.490 | 9.000 | 10.173 | 3,579,262 | Keep exact Q24 conversion and rounding. Pressure still repeats the traversal |
| D2 early | 2.894 | 4.368 | 7.879 | 9.070 | 3,580,030 | Keep exact prefix costs. Reject this build after the walk miss |
| **D2 corrected** | **3.273** | **4.368** | **8.257** | **9.476** | **3,580,030** | Restore binary32 envelope rounding and retain the original numerical contract |

[Matched deltas](results/DELTAS.md) require disjoint repeat ranges and a saving larger than both observed spreads. Small changes inside the spread are unresolved. The corrected screen subset comes from the full sweep and includes a layout and preceding-work change. The final result is measured end to end. No independent savings have been added together.

C1 visits the children of a split before leaf rejection, copies the leaf before testing it and redoes visibility after a failed write. On the common 21 updates, C made 40,113 node visits, 173,792 detailed cell tests, 26 full writes and 35 count walks. D2 made 10,442 visits, 29,792 detailed tests, 21 writes, five index constructions and 35 table queries. It avoided 58,500 abandoned records while preserving 80,081 triangles, 2,143 seam triangles and 68,121 height writes. V alone reduced visits to 20,637. R cut detail tests from 69,408 to 28,496. D2 tests a few more cells than R to price every prefix in one traversal. [Work per case](results/WORK.md) separates counter units.

## Matched timings

Each cell is **CPU to ready bank / service through GS**, modeled ms. A row is weighted by scored ticks, three repetitions each. The 4500 addition uses the C reproduction because it did not exist in the archive.

| Workload | N | C1 archived | C counter-on | L lean | D2 corrected |
|---|---:|---:|---:|---:|---:|
| Original 33 | 99 | 404.335 / 406.075 | 404.322 / 406.074 | 394.861 / 396.592 | 8.721 / 9.874 |
| Original 7168 | 93 | 365.170 / 366.936 | 365.160 / 366.941 | 355.366 / 357.124 | 8.770 / 9.937 |
| 4500 turn | 9 | — | 1,430.583 / 1,432.835 | 1,425.659 / 1,427.907 | 8.568 / 9.886 |
| 3000 turn | 6 | 1,011.396 / 1,012.728 | 1,011.334 / 1,012.633 | 1,007.032 / 1,008.347 | 7.960 / 8.905 |
| Still, 7168 | 6 | 193.235 / 195.721 | 193.213 / 195.642 | 192.648 / 195.115 | 5.621 / 7.356 |
| Near, 7168 | 9 | 317.437 / 319.168 | 317.419 / 319.081 | 292.917 / 294.542 | 16.317 / 17.449 |

On the original 33, D2 spends 0.4136 choosing, 0.2397 publishing, 4.2446 updating and 3.8229 packing including contact. The remaining service comprises 0.0001 at the conversion boundary, 1.0294 in Send including deferred flush, 0.0020 in Drain and 0.1223 through FINISH. Begin adds 0.0651 and End adds 8.7662, of which 8.7573 is Present. Whole averages 18.7058. The [complete phase table](results/EE.md) includes every tape, the 53-step comparison, separate limits, starts and later intervals. [Machine-readable distributions](results/distributions.json.gz) retain all repeat means and extrema.

| Continuous sequence | Steps × 3 | Bake | Pack | Service | P95 | Worst | Above 10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Flight, 7168 | 321 × 3 | 2.183 | 3.428 | 6.844 | 11.176 | 16.913 | 77 / 963 |
| Pressure, turn, recovery | 361 × 3 | 1.498 | 4.953 | 8.183 | 10.575 | 14.752 | 112 / 1,083 |
| Walk, 4500 | 321 × 3 | 1.339 | 7.754 | 10.717 | 12.926 | 19.227 | 911 / 963 |
| Valley, separate holdout | 401 × 3 | 2.484 | 3.630 | 8.136 | 11.191 | 17.863 | 216 / 1,203 |

The main 1,056-step mix averages 7.467 ms CPU, 8.515 service and 17.062 whole. Service exceeds 10 ms in 1,139 of 3,168 samples. Its warm-up mean was 8.5323 ms. Measured sweep means were 8.5162, 8.5145 and 8.5144. Valley is separate. Its first sweep averaged 8.1708, then 8.1326, 8.1383 and 8.1384. Source-cold starts are replayed each time. The first 30 flight ticks average 8.605 service and later flight 6.662. The 3000 interval in recovery costs 9.435, dropping to 7.412 from tick 146 through the turn.

## What still limits the result

The cold near window spends 12.973 ms in Bake alone. Reaching 10 ms service at that load requires about 7.45 ms less work or overlap. Later walk 4500 spends 8.197 ms in Pack and 10.689 ms in service. The index is built even on reduced-limit ticks where a full cut fits. The next controlled comparison should separate index construction from emission and test whether the same masks and interval costs can be produced during the existing traversal. Any bypass must preserve the exact support order and recovery. Cold costs instead call for fewer repeated grid and envelope calculations with explicit proof of dependency reuse. No further optimizer or scheduler was started.

[Method and regression details](METHOD.md) · [Memory](MEMORY.md) · [Reproduction](RESUME.md) · [Silent clips](results/CLIPS.md)
