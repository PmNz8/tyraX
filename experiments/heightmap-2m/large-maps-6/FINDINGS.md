# Terrain in motion, stage 6

**Decision.** Keep one geometry candidate, the native DVD prototype and the measured failures. Service during ordinary walking is usually within budget. The flight tail and the integrated RAM charge fail qualification. No production switch or merge.

| Gate | Decision | Evidence |
|---|---|---|
| Replay equivalence | Pass in the tested domain | 50 host pairs, 46,198 updates, 205 windows and 2,120 native observations. Original 20/32 due and 15/32 held at 48². All paired native stream CRCs agree. |
| Integration | Pass in PCSX2 | Direct disc boot, 51 slots, native request selection, replacement, M1 phases, movement gate, first-person camera and textured Tyra path. |
| Runtime quality | Partial | No unsafe accepted move or unresolved stream coverage discrepancy in the tests. Detail deadlines fail, especially during climb and turn. |
| Complete service | Fail | Normal walking exceeded 10 ms twice in 7,350 samples. Flight exceeded it 350 times in 2,400, including a 51-update run. |
| RAM | Fail | Expanded charge 5,172,252 B against 4,499,327 B. Full disc executable high-water plus provisioned main stack 6,266,880 B. |
| Evidence | Emulator only | Modelled EE time and real emulator DVD API/GS output. Physical drive timing and PS2 execution remain unmeasured. |

## Fixed inputs and screening

[Preflight](results/preflight.json) used PR 13 delivery 916efa70f482d380598ce5ebaf5dd5c67435b15a and the corrected D2 guest at a38189a92314cdc67d168d67e7854b90d39b0ba7. The manifest, all 329 stage files, the external media and original control dump matched. The existing backup remains in place. The code targets this 32,768 m square, 4,096 m radius, 2 through 256 m ladder and the original 16-step M1 contract. [Numeric checks](results/numbers.json) cover every master sample and the signed fixed-point evaluator. The finite non-negative range ends at 841.5 m. No subnormals occur. Reducing the residual to Q24 and rounding once remains specific to this scale.

The [screen](results/A.md) measured three changes separately and together. The retained combination uses a bounded classification with exact fallback in the uncertainty band, a known parent for prefix costs, direct two-face writes, and faster signed fixed-point construction with PLZCW on R5900. It shares parent conversions, avoids zero residuals at coincident samples and caches four per-grid min/max pairs. A fresh grid rebuilds ranges from its own conservative intervals. A moved camera, prefix, phase or changed neighbor cannot reuse a previous visibility verdict. The 0.0005 m construction pad, 0.0001 m height tolerance and 0.001 m seam threshold are unchanged.

Single-change means on 21 pressure steps were 10.625 ms for D2, 8.901 for Emit, 10.630 for Bounds and 10.289 for List. Bounds has no material late packing benefit. It instead cut near Bake from 12.975 to 8.909 ms. The combined measured service is 8.550 ms on the screen. Only this combination proceeded. No sum of isolated percentage gains is used. Warming and three repeats are identical to the control.

## A. Matched geometry

| 321-step walk | D2 service | Selected service | Selected P95 | Real reductions | Mean triangles | Seam extras | Hit credit |
|---|---:|---:|---:|---:|---:|---:|---:|
| 7168 | 8.357 | 6.691 | 8.820 | 0 | 4,927 | 129 | 89.30% |
| 4500 | 10.712 | 8.511 | 10.328 | 295 | 4,243 | 126 | 85.37% |
| 3000 | 9.756 | 7.630 | 9.880 | 302 | 2,829 | 99 | 57.80% |

Input hashes, source state, camera, logical time and phases agree across caps. The selected 4500 steady segment averages 8.542 ms including 6.106 ms of packing. During actual pressure, [inclusive probes](results/WALKS.md) show index construction falling from 5.846 to 3.975 ms. The query itself is around 0.001 ms. At 7168 no index is built and instrumented emission falls from 5.547 to 3.948 ms. Keeping a full cut when affordable protects quality and avoids the pressure work.

Near service falls from 17.507 to 12.824 ms. Measured Bake falls from 12.975 to 8.971 ms. In separate instrumented near frames the envelope interval falls from 2.678 to 1.502 ms and blending from 9.676 to 6.861 ms. The dependency interval remains about 0.26 ms. The cold burst is still expensive. The first 33 steps average 9.890 versus 7.857 ms including GS completion. The expanded 2,099-step set, excluding the overlapping screen, averages 8.599 versus 6.862 ms. Mean, tails, exceedance runs, phases, continuous valley, pressure recovery and per-step quality are available in [A](results/A.md), [A data](results/A.json) and [host decisions](results/PC.md).

## B. Complete service

A controller or a deterministic input generator supplies intent. The guest recomputes policy mode, prioritized contact and forecast, demand, cancellation, pinned ownership, generation, advancement and boost. One asynchronous PS2SDK sector read fills separate staging. A request can be cancelled logically while it finishes physically. Only a successful current completion with the right header, bounded payload and a usable victim can install. An offline audit recomputed the ordered word hash of every accepted payload from the pinned file. Release guards cover prior active use for three further updates. Mesh banks contain copied values. Two position banks and a single STQ bank survive until drain and FINISH. Contact checks both the present position and the requested next point. The pilot also checks the anchor, trend and forward samples at fast entry. Missing or unsafe support holds movement, while publication and the clock continue.

The [runtime tables](results/B.md) split policy, I/O service, publication, bake, packing, contact, begin, UV, send, drain, GS and end. The integrated interval starts before input handling and ends after GS completion. It includes Begin. End contains presentation. The isolated benchmark keeps its older boundary with Begin reported separately. Both use Count / 294,912 per modelled ms, compared with bus time on every boot. No frame rate is inferred from old replay Whole.

A first live trace revealed a recorder effect. HostFS log writes immediately following a DVD request sometimes consumed over 94 ms outside the service interval. During flight the maximum presentation interval reached 116.81 ms. A second binary defers every diagnostic byte until after the last flip. It has a dedicated 10 MiB buffer that is excluded from gameplay ownership and fully charged in its own process table. Use these delayed-log runs for timing. The interactive DVD does no per-frame file writes. Live traces remain valuable for slot turnover, failures, recovery, diagnostics and memory. The two loggers produce different physical read opportunities. Their flight distances differ, so a change in timing between loggers is not a geometry gain.

| Controlled run, 7168 | Input updates × repeats | Mean | P95 | P99 | Max | Over 10 ms | Longest |
|---|---:|---:|---:|---:|---:|---:|---:|
| Walk across source boundaries | 2,450 × 3 | 7.591 | 8.534 | 8.879 | 18.982 | 2 / 7,350 | 1 |
| Low flight, climb, turn, descent, landing | 800 × 3 | 9.072 | 11.387 | 12.574 | 13.671 | 350 / 2,400 | 51 |

The short 640-step prepared walk did not require a disc read during play. The longer primary walk moves 490.56 m pooled with no lock, six successful new reads and 549 new grids. Its worst sample spent 11.8 ms waiting at GS completion, with no new grid. Flight moved 2,678.88 of 2,682.68 requested metres, with one initial refusal per run, 51 new reads and 2,763 new grids. At update 362 each flight prepared twelve grids, spent approximately 6.02 ms in Bake and reached 13.61–13.67 ms of total service. These bursts, unlike the long HostFS gaps, remain within the measured service boundary. The 180 preparation steps took about 3.003 guest seconds in the deferred trials. The initial stationary contact opened after about 350 ms and all 192 active splits were reached at about 1.585 s. Preparation covers a fixed window and is not a claim that the full window was necessary.

The pressure trial actually reduced the active cut throughout its first 215 controlled steps. Full capacity returned at step 215. At 48² the +30 observation after the release was 88.05%, followed by 100% at the sample starting at 330. The fault trial delayed acceptance, invalidated the in-flight request after relocation, rejected one completion and retried. It accumulated 87 blocked movement updates and recovered. The diagonal reserve flight was excluded from tuning. Its single live-logged pass averaged 9.920 ms, with 359 exceedances. The long live run completed 21,700 controlled steps, seven reversals, 1,302 successful installations including warm-up, 208 distinct pages, 1,251 evictions and 1,094 reloads. See [events](results/requests.json.gz) and [allocation ownership](results/MEMORY.md).

## Texture and quality

The registered pair fixes input at 1001/60000 s and holds acceptance until at least 12 updates after issuing each real read. It never advances an incomplete read. Equal plans, camera, slot changes, phases and triangle counts were checked on every pair. The validation pair also matched ordered vertex CRCs. The 64² repeating RGBA tile has no normals or lights. The color and texture runs average 6.697 and 7.833 ms. STQ preparation accounts for 0.840 ms, and mean Send rises from 1.076 to 1.372 ms. The extra stream is 344,064 B at maximum. Texture repetition and distant aliasing are visible. The silent GS captures are sampled every second logical update and encoded at 30000/1001 fps. The emulator ran unlimited. Playback follows the scripted clock, independent of host speed and readback stalls.

[Runtime quality](results/QUALITY.md) uses actual keys, phases, plans, heights, contact, camera and the master. A D2 host reconstruction tested 1,005 selected cuts, including 266 saved banks and 992,212 emitted triangles checked directly. The largest Y difference was 0.00006104 m. Independent visibility and complete-cut incidence found no uncovered internal edge or false removal. Across all audited accepted moves the largest contact gap was 0.249041 m and minimum clearance 1.75096 m. This finite sample does not establish a proof for arbitrary maps.

All five controlled walk checkpoints passed the 95% threshold at both resolutions after 500.5 ms. The extra cold stationary checkpoint at −180 failed. Flight passed two of seven at 48² and one of seven at 144². Unfinished morph accounted for 1,977 of the 2,230 uncredited 48² flight hits at those deadlines. Each missed credit is assigned once. A score describes suitable source detail, phase and height agreement with a master hit. It is not a percentage of terrain holes. The next design question is how to bound the new-grid burst and live renderer allocations while keeping these deadlines. No additional architecture was introduced in this stage.
