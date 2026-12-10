# H2 large maps 5 · native terrain costs

**Decision** — Keep the corrected D2 replay as the integration candidate. The original 33 updates cost 9.874 ms on average through GS completion in PCSX2. The 10 ms budget was exceeded 36 times in 99 samples. Stage 4 quality outcomes match individually. The 51-slot projection falls to 3,580,030 B with the engine reservation. This experiment does not qualify a complete console game.

[Final report](FINDINGS.md) · [Method](METHOD.md) · [RAM](MEMORY.md) · [Reproduce](RESUME.md) · [Build provenance](results/SOURCES.json)

| Question | Results |
|---|---|
| Which workloads improved? | [Phase means](results/EE.md), [tails](results/TAIL.md), [matched deltas](results/DELTAS.md), [work](results/WORK.md) |
| Did decisions survive? | [All host trials](results/CASES.md), [32 deadlines](results/EVENTS.md), [205 windows](results/WINDOWS.md), [movement](results/GROUND.md) |
| Is geometry conservative? | [Independent clipping](results/VISIBILITY.md), [native errors](results/ACCURACY.md), [observer films](results/CLIPS.md) |
| Which builds ran? | [Main runs](results/native), [independent valley](results/reserve), [allocations](results/ALLOCATIONS.md), [helper sites](results/SITES.md) |

## Experiment log

Standalone experiment on [frozen C1](https://github.com/PmNz8/tyraX/pull/12) at 1dec77473285d1d974e76f77b3c8f1c711bc20a1. The source branch, 709 manifest entries, master and page hashes, nine control slices, 100 original payloads and native guest preflight matched before starting. The fresh PCSX2 2.8.2 check recovered all 165 witnesses, with 16190047 COP0 ticks over 8094976 bus ticks and a one-tick adjacent read. No physical target was configured.

[Plan](plan.json) keeps the 33 original C1 steps and adds matched pressure, empty views, a world boundary and three continuous runs. The walk at 4500 is reserved for final qualification. No reset inside a continuous run. Readiness is still a recorded input. The benchmark keeps the previous renderer library, compiler, emulator and M1 policy. All costs refer to a native replay on the emulator. No change to a shipped editor, renderer or game.

## Matched control builds

The new runner preserves the native selection, advancement, grid, cut, contact and renderer boundary. It omits the old post-frame dry replay. C retains counters and motion. M suppresses only motion. L also removes the expensive per-element audit and work counters. The independent check build retains the counters and submission wrappers. All variants retain bank ownership, queue drain, GS completion and actual presentation. A common normalized XYZW CRC is computed after each frame.

On PCSX2 the original 33-step CPU interval averaged 404.322 ms for C versus 404.3354 ms archived. On the 21-step screen, Bake averaged 45.653 ms for C, 39.590 for M and 39.065 for L. The original C1 visibility work is still dominant. All 53 control validation steps passed the original tolerances. The extra 4500 case spends 1422.002 ms in Pack in C. The next comparison targets rejected geometry and duplicated visits.

## Visibility and ownership screen

V adds conservative horizontal subtree rejection, guarded FP32 leaf and cell classification with a double fallback, and two temporary tiles for the guest. The full host retains every tile for the independent observer. R additionally retains within-frame masks for each root or each quadrant of a live parent. Cuts always recalculate edge owners and projected heights. P writes two persistent 64-byte-aligned Vec4 banks directly. The flat color remains in the same StaPip single-color bag. Positions are immutable through the queue drain and GS FINISH. Empty frames submit no stale data.

Separate validation and runtime builds for all three passed on the 21-step PCSX2 screen. Mean Pack changed from 482.914 ms in L to 9.261 in V, 5.806 in R and 5.468 in P. Copy fell from 0.660 ms to an empty timestamp interval. The two bank addresses increased the renderer heap high-water mark by about 99 kB. This must be charged in the final ledger.

## Numerical screen

D1 replaces five signed Q24 conversions and the weighted-numerator conversion by shifts, bit extraction and explicit ties-to-even rounding. The fixed numerator and all other C1 choices are unchanged. The native screen passed with a maximum grid error of 0.000061036 m and 9.000 ms mean CPU. The host integer test covered one million signed pairs, midpoint neighbourhoods and small numerators. Plain FP32 passed the small screen but failed 4,434 grid comparisons in the extended 53-step validation, reaching 0.000244141 m. Keep the original numerical contract and reject Float. D1 still spends 10.074 and 11.952 ms packing the two forced limits. Test sharing exact prefix costs before promoting a finalist.

## Finalist selection

D1 passed 53 steps including the eight empty/near-empty views and the boundary jump. D2 adds a per-frame prefix cost index in 776 bytes. Each leaf contributes two triangles per accepted cell during its exact rank interval. A split neighbour contributes one more per accepted side cell only over the common interval. At reduced limits the same bounded support-first decisions use this table before writing any vertices. Validation recounts every queried prefix and checks the chosen emission.

D2 is the only selected finalist. Pack in the two pressure windows improved from 10.074 to 6.011 and 11.952 to 6.804 ms relative to D1. All 21 validation traces passed and three separate timing passes averaged 7.879 ms CPU on this screen. The 3000/4500 pressure results warrant the continuous test. The near window still exceeded 10 ms. No relaxed-precision candidate will proceed.

## Extended validation and correction

The first continuous guest at e22d7f27 failed during walk 4500 at tick 283. It chose the same rank 149 as C1 but sent 4475 triangles instead of 4477. [Rejected run](results/rejected-rounding) preserves its log, build, failure marker and the relevant host/EE grid. At (11892,21514) a 0.000061035 m difference in the high endpoint reversed one signed plane test even in the guarded fallback. The host and EE projected values were +0.00003751 and −0.00001803. This is a new port error. The held-out case had already exposed it, so subsequent checks of that case are regression evidence.

The corrected D2 computes separate binary32 additions in envelope construction with explicit rounding. No change to the observer, tolerance, budget or readiness. The complete validation passed 1056 comparisons, including 15,304,140 grid heights and 10,401,765 records. The timing build matched all 4224 frame signatures. The original 33 steps averaged 8.721 ms to a ready bank and 9.874 ms through GS completion. The near window, cold high view and much of walk 4500 still exceeded 10 ms. [Validation build](results/native/D2-all-check/H5.elf) and [timing build](results/native/D2-all-time/H5.elf) both embed the original-format payloads. Do not equate these emulator results with hardware performance.

The host regression uses the original C1 driver, observers and service with a stage-specific geometry DLL. An extra host-only reference projects actual cell corners, clips ambiguous faces with the seam midpoints and verifies all stream positions and masks. The 2592 test now requires one actual write pass. The original two-attempt signal distinguishes C1's overflow path from an ordinary frame for unchanged contact checks.

## Closing the validation gaps

The stricter host check covers rounded terminal points as well as midpoints on both legs. Every moving vertex must fit the interpolated vertical support. The static 256 m base has zero thickness and no morph. Its signed displacement fits the pre-existing C1 plane guard. No change to rendering or runtime margins. All rejected seams inside the radial test are clipped with their rounded endpoints. The static EE call sites and object contributions come from [the build audit](results/audit.json).

After the walk failure, the corrected source a38189a92314cdc67d168d67e7854b90d39b0ba7 passed a replacement holdout on valley, frames 0 through 400, at 7168 and M1 in a separate replay. The [driver](reserve5.py) checks every guest source hash against the selected D2 build. The first collection needed a missing copy of the plan in its isolated folder. The completed guest was decoded without another launch. All 401 witnesses and 1,604 signatures matched. Mean service was 8.136 ms, with 216 of 1,203 scored ticks above 10 ms.
