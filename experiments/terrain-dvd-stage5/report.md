# Stage 5 DVD planner pilot

**Candidate rejected.** S5 delivered a visible improvement 66 frames after movement resumed, compared with 137 in S4. The legacy reversal still missed 6,495 near pixels, compared with 1,359 in S2b64. Both independent S5 boots reproduced that failure. The seven-view campaign remains gated. [Trace and timing details](details.md) · [Reproduction commands](README.md) · [Raw measurements](results/measurements.zip)

## What held up the planner

The top split at f1920, node 193, needed two balancing splits. Its final hand-off would require at least 66 slots. The guest has 64. S4 repeatedly ran the recovery scan before discovering that denial. In the diagnostic boot, evaluation 528 lost eight atoms when a draw fence and victim order changed. Six attempts on node 193 were abandoned and two completed with a slot refusal. A deferred ranked split stopped selection before the donor search. The queue stayed empty for 120 frames.

Removing the three slicing limits let the synchronous diagnostic fund a split after 28 frames. Its starting surface differed from S4, legacy quality still failed and planner time reached 16.894 ms. S5 instead rejects provably impossible splits using the current cut and a small set of mandatory neighbours. It leaves all positive decisions to the original checker. [Candidate code](slot_bound.inc)

## Regression gate

The counts include persistent visible episodes already delivered before the window. A useful publication here either gains current spatial coverage or funds a subsequent gain for the same beneficiary. The first S2b64 merge already released capacity at +27. Its particular beneficiary was cancelled. The stricter linked-delivery measure first credits S2b64 at +99. The timing verdict depends on that distinction.

| Arm | First publication / linked gain or donor, frames after restart | Served by +119 | Served by +479 | Legacy near P95, m | Missing near / beyond both edges |
|---|---:|---:|---:|---:|---:|
| S2b64, both boots | 27 / 99 | 18/55 | 26/121 | 0.838 | 1,359 / 483 |
| S4 | 137 / 137 | 20/55 | 41/121 | 3.871 | 6,495 / 4,988 |
| S4-sync-assessment | 28 / 28 | 20/55 | 27/121 | 3.871 | 6,495 / 4,988 |
| S5, both boots | 66 / 66 | 26/55 | 40/121 | 3.871 | 6,495 / 4,988 |

S5 recovered some restart progress with resident data. The two S5 GS captures matched S4 byte for byte in RGB. The optical histories passed the coverage, 2:1, mask, generation and submitted-cost audits, with a stable final 120-frame hold. **The regression remains open.** [S2b64 GS](results/S2b64-1188.png) · [S5 GS](results/S5-1188.png)

## System targets

| Target | S5 pilot result |
|---|---|
| Planner P99 ≤1 ms, maximum ≤2 ms | Restart P99 1.274 and 1.275 ms fails. Observed maximum 1.400 ms passes. Legacy passes both. |
| Work ≤10 ms after startup | Fails at restart-route f1080 and legacy f1188 in each boot. Most excess time occurs in endFrame after subtracting the recorded wait. |
| Near P95 ≤0.10 m and coverage | Fails at f1188. |
| 95% of persistent episodes within 30 frames | 58/392 on the extended pilot. The standard 20/40 m/s qualification routes remain gated. |
| Terrain RAM ≤8 MiB | Open. S5 adds 4,224 linked text bytes over S4 and has identical data and BSS sizes. The full paired RAM measurement remains gated. |

The next investigation should follow the competing donor and beneficiary choices **before** the legacy reversal. In one S5 history, the transfer for donor 147 outlived its cancellation. The other S5 history published split 33 earlier and still had a different merge outstanding at f1188. The separate GS captures establish the quality failure. [Per-boot observations and source IDs](results/summary.json)
