# Stage 6 · Streaming time and renderer cost

**The near-depth gap disappeared at a common guest pace. The reversal still missed the frame budget.** Keep the timed benchmark, with the old CPU stress run as a separate test. The evidence supports a cache construction cost. It does not identify a safe redundant rebuild to remove.

[Method and evidence](details.md) · [Run the experiment](README.md) · [Per-boot results](results/summary.json) · [Raw captures](results/measurements.zip)

## What changes at equal time?

The first 33.367 ms trial failed the full-route check. S2b64 took 40.984 ms at pose 1203 and reached 1204 late by 7.641 ms. At **50.050 ms** all three arms met every original deadline within 0.022 ms, with identical camera words. All three images were read at pose 1188, 42.0001–42.0002 ms after its deadline. This is a 20 Hz diagnostic. [Predeclared rules](protocol.md)

| Pose 1188 | Near P95, m | Missing near / beyond both silhouettes | Terrain triangles / packages | Planner P99 / max, ms | Max loop work, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| A1 S2b64 | 0.838 | 1,359 / 483 | 14,568 / 277 | 28.192 / 30.577 | 32.017 |
| A1 S4 | 0.838 | 1,359 / 483 | 19,104 / 370 | 0.903 / 1.029 | 17.817 |
| A1 S5 | 0.838 | 1,359 / 483 | 19,136 / 366 | 1.031 / 1.134 | 18.359 |
| A2 S4 | 0.838 | 1,359 / 483 | 19,104 / 370 | 0.895 / 1.042 | 17.736 |
| A2 S5 | 0.838 | 1,359 / 483 | 19,136 / 366 | 1.028 / 1.099 | 18.275 |

Quality and submission counts refer to the turn. Times cover all post-start iterations with the diagnostic stream enabled. [S2b64 GS](results/S2b64-gs.png) · [S4 GS](results/S4-gs.png) · [S5 GS](results/S5-gs.png) · [S5 reference, submitted depth and coverage](results/S5-depth.png)

The historical [unpaced test](../terrain-dvd-stage5/report.md) gave each index a different amount of streaming time. The timed result shows that choice materially affected the comparison. S4 and S5 produced identical RGB at the turn despite different cuts. S5 had published split 33 at pose 1124. The pending merge of 34 never published before capture. The 15,000-triangle **admission** check cannot bound the already published surface after a sudden view change. S4 and S5 exceeded that visible count for 22 poses.

At nominal 59.94 Hz both arms first slipped at 1189. Loop work alone was over one interval, and readback added delay. S4 ended 1.796 ms late and S5 2.335 ms late. Only **26/123** persistent targets in S4 and **29/123** in S5 arrived within 30 game intervals. The common image leaves a major delivery problem open.

## Where did endFrame go?

The probe follows the existing waits and the current command list. These are disjoint times in milliseconds. “Other” includes unclassified draw and replay work, retirement, pipeline bookkeeping and the unbracketed residual.

| B1 turn | Raw | BBox | Baked construction | Baked / retained lookup | Packets and submission | Waits | Flip | Other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Legacy 1188 | 17.182 | 3.879 | 8.567 | 0.334 | 3.413 | 0.00095 | 0.008 | 0.981 |
| Restart 1080 | 10.421 | 2.258 | 5.266 | 0.195 | 1.955 | 0.00072 | 0.008 | 0.738 |

**The cold cache accounts for about 72% of each turn** in the BBox and Baked construction brackets. With the turn input held constant in B2, legacy fell from 17.182 to 1.301 ms and restart from 10.402 to 0.866 ms on the first repeat. Medians over seven repeats were 0.621 and 0.495 ms. The hardware waits in these CPU brackets were small. This does not measure asynchronous GPU execution time.

## Decision and gates

The only correction is the benchmark clock and its capture protocol. No production work moved earlier. No optimization, runtime RAM saving or architecture improvement is claimed. The light legacy S5 control took 16.971 ms in `endFrame` and 18.226 ms in the loop. The probes raised those values to 17.182 and 18.580 ms. [Overhead, memory and different histories](details.md#observer-cost)

| Original target | Current evidence |
| --- | --- |
| Planner P99 ≤1 ms, max ≤2 ms | Light S5 measured 1.032 / 1.134 ms. P99 fails. A2 diagnostics favor S4, which still fails the other gates. |
| Frame work ≤10 ms after startup | Fails at both turns. |
| Terrain ≤8 MiB | Open. The 3 MiB arena is unchanged. No paired terrain / no-terrain qualification was run. |
| Near P95 ≤0.10 m and coverage | Both fail. The depth metric measures view depth. Missing reference pixels alone cannot establish holes between chunks. |
| 95% of persistent needs in 30 target frames | Fails in both nominal runs. Slow A1 earns no credit. |

The next small test should time **one** naturally expired, exact-key terrain bag through its final Baked arena allocation, copy and immutable-span registration. Compare against its next use and count full-route work and peak live / retired bytes. Eleven legacy Baked misses were exact keys previously lost to TTL. Twenty-two were new keys or addresses. A blanket lifetime change or prewarm would mix the two and could simply move cost. No game change passed a pilot here, so the full campaign stayed gated.

PCSX2 2.8.2, software GS, ISO9660 and HostFS off. Physical PS2 and optical drive behavior remain unverified.
