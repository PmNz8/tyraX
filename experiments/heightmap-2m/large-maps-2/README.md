# Large maps 2 · geometry and publication on PC

[Polish decision](RAPORT_PL.md) · [Method](MODEL.md) · [Cost model](COST.md) · [Results](results/TABLES.md) · [Events](results/EVENTS.md) · [Diagnostics](results/DIAGNOSTICS.md) · [Replay](RESUME.md) · [Manifest](MANIFEST.json)

**Keep the full dyadic belt cut as a PC research baseline. Hold integration.** It passed 17 of 32 historical deadlines in the preferred envelope. The ordinary subset passed 14 of 28 and held 13 of 28 from the deadline. The 4× arm saved reads but missed more deadlines. Pitch-aware selection, reliable collision admission and a guaranteed stream cap remain open. No engine build changed.

The [frozen protocol](study.json) and [Stage 1 contract](../large-maps-1/METHOD.md) precede ranking. Later groups and trial identifiers are explicit in [schedule.py](schedule.py) and the JSON inventories in results. The 298 distinct cases cover 222,953 service updates and 21,721 historical observations. Separate per-update logs contain 46,484 observations. A 12 m/s descent with stationary nadir and 65° views supplements the aggressive historical ascent. The two collision follow-ups are kept separate from qualification.

|Reproduction task|Entry points|
|---|---|
|Selection, publication, output|[Python model](surface.py), [C++ picker](picker.hpp), [C++ surface](surface.hpp), [native smoke](smoke.cpp)|
|I/O and scoring|[Channel](channel.py), [observer](common.py), [runner](run.py), [per-update sampling](dense.py)|
|Validation|[Geometry and cache](proof.py), [decision and vertex parity](parity.py), [ray test](verify.cpp), [grazing case](grazing.py), [six replays](replay.py)|
|Analysis|[Metrics](results/metrics.json.gz), [historical samples](results/raw), [dense samples](results/dense), [cameras](results/cameras), [high resolution](results/detail.json.gz)|

[Latency](results/figures/reaction.png) · [Work peaks](results/figures/peaks.png) · [Recovery](results/figures/recovery.png)

|View|Relief, step and error|Sequence|
|---|---|---|
|Spawn|[+30](results/figures/start.png)|[0–150](results/figures/start-strip.png)|
|Turn|[120](results/figures/turn.png)|[119–239](results/figures/turn-strip.png)|
|Ridge|[248](results/figures/ridge.png)|[239–330](results/figures/ridge-strip.png)|

The images use the actual first intersections, identical illumination and haze. The detailed spawn observation at +30 gives 93.8% on belt compared with 94.91% at the official density. Motion at startup includes a camera below the fallback. During the first 100 updates the top line moved up to 40 rows per update at 144² on belt. After safe admission the largest consecutive shift was one row. On the fixed ridge reversal the top line stayed still for belt although individual ray depths changed by as much as 21.27 m. A stable skyline alone would miss this change.

## Before candidate rankings

Use the original 48 × 48 horizontal-distance contract and recorded poses, clocks, profiles and anchor observations. Score the same first-hit denominator, resolution bands and vertical tolerances. An independent completion check requires a sufficiently fine submitted triangle, an actual source for its three heights, exact agreement with their declared native target to 0.0001 m, and no pending blend or imposed coarse edge on those vertices. Confirm presence of data for the hit area separately. The visual credit also requires a drawn hit and the original height envelope. A page at a finer step contains the aligned coarse samples. Flat accidental equality cannot promote an unfinished vertex. Record the historical full-weight ratio as well. A valid collision and displayed surface within 0.25 m at the eye position, with at least 0.1 m of clearance, are required for admission. Cold views remain scored.

Keep 1 mm contact and 0.0001 m reference tolerances. Test 1:2 and 1:4 interfaces through eighth-interval edge samples, corners and emitted triangles. Reject nonpositive areas and more than 0.000001 m² discrepancy in exact XZ tiling. Use 144² supplemental observations for both policies on selected stationary transitions. Flag retained height motion above 2 m/update and top silhouette motion above one row per observation for inspection. These are diagnostic flags, not game acceptance thresholds. Track failures, reversals, direction and time under the same camera. A no-morph control can only diagnose waiting.

### Hypotheses

1. A direct 4× jump reduces the number of dependencies but multiplies the footprint of a refinement by five in added cells, with 289 native samples instead of 81. Use only declared data levels and geometric steps for the same hierarchy. Match work by input sample budget and storage by added-cell units. Compare the full, user and mixed ladders. The mixed arm retains the near bands and removes 128 m only. Fewer reads may cost near coverage, boundary traffic and residual amplitude.
2. Begin a finer grid as soon as its supporting grids exist, then publish compatible residuals on the moving parent. Compare with serial parent completion under both ladders. This can remove artificial waits but can increase simultaneous changes and motion. Check the same 8-step transition and a slower alternative. The input caps in study.json supplement bounded per-active-grid refresh and explicit output caps.
3. Keep the local square for continuity. Cull submitted cells against a conservative horizontal cone and radius independent of missing heights, pack explicit stitched triangles and reinvest saved triangles in a larger local cut. Keep hidden states and two expanded output lifetimes charged. A view or sudden rotation exceeding the hard triangle budget is a failed configuration. No clipping away the excess or crediting the dropped image. Screen different cut sizes before qualification.
4. Compare priority and locality on the same recorded inputs. Test bounded prediction and physically consecutive reads when the page mix warrants it. Keep 64-cell view and axis with guard as controls. Separate memory and geometry on fixed-work cases. Reserve the valley route for qualification. Keep any run beyond the preferred limits separate.

Log first observed data coverage, prepared geometry and actual visual credit and sustained credit per event. Do not equate unrelated global queue completion with visible readiness. Retain cancelled and censored waits, including cases with data yet insufficient geometry. Compare latency, working set, actual packing, temporal response and fidelity before recommending a direction. No ELF, ISO, emulator or integration work.

## Early screen and follow-up

[Guarded controls](results/diagnosis.json) reproduce 34.00% for view on the primary turn and 34.81% with ideal reads. The high guarded view had the required data on both reversals at +0 but only crossed 95% of passing hits at +45. The [screen](results/screen.json) measures direct expansion of seam triangles and the three ladders. Keeping 40 dyadic splits, serial waits and the original angular priority reproduced the same 34.00% for the whole square and the horizontal cone. Peak submitted triangles fell from 6,712 to 2,406. Reinvesting the headroom at 144 units, full / sparse / mixed gave 73.63 / 69.27 / 68.59% with 21 / 16 / 21 reads.

A separate steady-demand diagnostic raised a problem for the horizontal cone. At 144 units, a world corner could expose 13,094 triangles, and a 48° pitch 8,889. These estimates reject using that unbounded policy as the finalist. Test a reduced resident cut near physical edges and conservative vertical clipping with bounds enclosing every morph. Also test a slower coarse ramp, an isotropic or directionally balanced cut to protect returns, and adjacent-page pairing. Keep every failure visible and hold the original score and limits.

The 192-unit guarded cuts use 16 steps for the two far residuals and increments of two for the rest. The 32-step diagnostic halved peak motion on turn but dropped a deadline on belt. A 2° sector guard cut paired belt reads on orient from 54 to 17. Freeze both 192-unit policies for qualification. Keep 32 steps as a sensitivity. The initial float-only blend exceeded 0.0001 m against independent barycentrics on the belt turn by about 0.000007 m. Preserve the diagnosis and repeat the candidate runs with double intermediates and one FP32 rounding per displayed grid. The portable picker and smoke test are independent of Python.
