# Stage 5 measurements and decision traces

## Experiment boundary

The clean working branch started at the PR #6 publication `161efdc45e34ca39b1637fd2746aa00615eeba08`. Its parent `775d87c9ff4035815e4fcbcd79c0be9b144552c6` supplies the portable experiment. The candidate and replay code is commit `4193b1cb5667c16c3be14383fb7dc5c02d0b1c1d`. All 137 fixture files passed their original size and SHA-256 checks. The measured S2b64 and S4 timing controls rebuilt to `5eb8fb2be8ab291a12320fc76a0e80ee233f00bcb756b9ef1ef4af949247a6cb` and `12baa0dbd7bb2e44ef801b8ed65f0f70861c4cfd962129d7d391b681b557af57`. The 480-frame extension has a separate ELF ID in each pilot receipt. [Input manifest](../terrain-dvd/stage4/fixtures/inputs.json) · [Stage 4 reference](../terrain-dvd/stage4/reference/)

EE GCC 15.2.0 built the guests. PCSX2 2.8.2 booted ISO9660 with HostFS disabled. The runner verified the disc, embedded ELF, entry bytes, both R16 files and payload for every recorded pilot. The 1,024 m square map, 2 m samples, original packs, collision, player, routes, frame-indexed camera, 60° FOV, 448 × 448 GS and strip renderer use the frozen fixture. Admission still tests 15,000 visible triangles with 64 slots, 3 MiB arena and the 126,812-tick preparation slice. Actual submissions can exceed that limit after a turn.

Each route and measurement mode has its own boot. Restart runs f0–2399 with movement resuming in f1920. Legacy runs f0–1209. History, journal, light timing and software GS observations have separate optical histories. Boot 2 repeats the selected pair for history, timing and GS. It uses a fresh process for every capture. The archived paths below start in [measurements.zip](results/measurements.zip).

## Restart and delivery

This compares whole policies. At f1919 all four histories had 64 ready slots, zero retiring bytes and an empty queue. S4 and S5 shared the published node IDs and masks. Equality of every lease, age and page-cache entry was never assumed. The final stationary interval f1800–1919 lasted 2,002 ms in each history with zero publications, reads, geometry completions or queued variants. All had 21 persistent episodes overlapping the hold.

| History, boot 1 | Published / drawn at f1919 | Revision | Live bytes | Served in hold by its end | Guest ms f1920–2039 / f1920–2399 |
|---|---:|---:|---:|---:|---:|
| S2b64 | 58 / 18 | 58 | 1,433,600 | 11 | 2,052 / 8,225 |
| S4 | 55 / 19 | 35 | 1,455,104 | 10 | 2,002 / 8,008 |
| S4-sync-assessment | 58 / 16 | 60 | 1,434,624 | 13 | 2,002 / 8,008 |
| S5 | 55 / 19 | 35 | 1,455,104 | 10 | 2,002 / 8,008 |

The independent target sequence reuses the 1,500 frozen paced-40 frames, repeats the held pose through f1919 and extends the original return leg. Seven sampled poses reproduce their frozen targets. Each continuous visible (node, mask) episode retains its birth across refusals, changes of rank, retries and admission. A matching or less restrictive drawn mask or a visible finer cut suffices. All episodes lasting at least 30 frames count, including losses of visibility and unfinished episodes. The window denominator counts every such episode overlapping that window. Already served and first delivered are disjoint. A first delivery can follow a view change over existing geometry.

| History | Already + new by f2039 | Within 30 by f2039 | Already + new by f2399 | Within 30 by f2399 | First 120 reads / geometry / split / merge | Queue peak |
|---|---:|---:|---:|---:|---:|---:|
| S2b64 | 11 + 7 | 11/55 | 11 + 15 | 14/121 | 4 / 20 / 1 / 2 | 8 |
| S4 | 10 + 10 | 20/55 | 10 + 31 | 39/121 | 0 / 0 / 0 / 0 | 0 |
| S4-sync-assessment | 13 + 7 | 13/55 | 13 + 14 | 16/121 | 5 / 22 / 2 / 2 | 8 |
| S5 | 10 + 16 | 26/55 | 10 + 30 | 37/121 | 0 / 0 / 1 / 0 | 0 |

For each publication, `restart.py` compares the current target with the entire pre-change cut and the new submitted surface. It also credits an earlier donor when the same funding episode subsequently delivers a gain through its beneficiary. The S2b64 merge of 194 at f1947 freed space for 70. Its funding ended at f1968 with reason 1. Split 6 at f2003 yielded no immediate target gain. Merge 51 at f2019 funded split 36 at f2050 and gained 147, 148 and 191. The two S2b64 landmarks are +27 and +99 frames, or 450 and 1,685 guest ms from f1920. The corresponding linked gains or donors occurred at +137 for S4 (2,286 ms), +28 for sync (467 ms) and +66 for S5 (1,101 ms). S5 beats the linked measure and trails the first capacity release. Both S2b64 and S5 confirmations reproduced the publication frames and window totals.

| Full extended history | Within 30 | Ever delivered | Missed | P95 guest ms of successful persistent deliveries |
|---|---:|---:|---:|---:|
| S2b64, both boots | 33/392 | 55/392 | 337 | 3,120 |
| S4 | 60/392 | 65/392 | 327 | 934 |
| S4-sync-assessment | 36/392 | 57/392 | 335 | 3,213 |
| S5, boots 1 / 2 | 58/392 | 64/392 | 328 | 1,688 / 1,675 |

These are the 2,400-frame pilot episodes. The standard Stage 4 paced series has a different duration and denominator. See `pilot/<arm>/history/boot-<n>/restart/spatial/` for the node-by-frame table, episode list, deadlines and publication witnesses. The original Stage 3 `successfulMsP95` covers successes of every duration. The table above filters the episode list to persistent successes.

## Why S4 waited

The light guest reproduced 132 atoms, 120 deferrals, 10 abandonments and 11 invalidations over f1920–2039. The diagnostic guest records f1908–2099 and f1128–1207 in a separate bounded buffer of 12,288 events (294,912 bytes). All six journal captures reported zero base and diagnostic drops. The following evaluation IDs are local to their own diagnostic boot. [Instrumentation](journal.py) · [Decoder](read_journal.py)

* The oldest unserved S4 spatial targets at restart included level-4 nodes 181 mask 5 and 187 mask 0, both born at f1241 and aged 679 frames. They left the target at f1942 and f1932 without delivery. Node 183 mask 1, born f1268, also expired at f1962. These remain in the denominator. Planner split ranks refer to current ancestors or candidate leaves and have their own age stamps.
* At f1920 S4 ranked visible nodes 193, 46 and 45 first, with scores 27.733, 26.130 and 20.693. Their planner births were f1080, f457 and f1080. The existing score caps its age bonus at 200 frames. The f1920 query for 143 deferred. Evaluation 528 for 193 began at f1921. After its first prerequisite, recovery resumed at cursors 0, 18, 20, 21, 31, 40 and 43. It reached cursor 48 by f1928. One lease changed its draw fence and victim order at f1929, invalidating eight atoms and 211,465 ticks at cut revision 35. All eleven resource changes in the first 120 were of those two types.
* Attempts 529 and 530 also expired. Evaluation 531 completed at f1945 with a slot denial after ten atoms and 246,079 ticks. Evaluation 537 returned the same refusal at f1980. In total six attempts on 193 expired. Across all targets, 41 atoms and 1,341,722 ticks were discarded. Of 120 deferrals, 119 hit the whole-plan deadline and one hit a different journal owner. The 129 completed decisions, including cache hits, were 104 slot and 25 recovery-safety refusals. The deferred placeholder carries Shape internally. It is excluded from those counts.
* In the composed `qcut.hpp`, a deferred ranked split sets `waiting`. The caller returns before `fundedMerge`. S4 reached no funding query or admission in this window. A deferred computation owns no prepared geometry. The synchronous diagnostic completed all 82 new evaluations in the same interval. In its different cut, 14 was ranked first. Funding evaluation 519 at f1936 proved donor 194 in eight atoms. Its f1948 merge enabled the f1949 split assessment, with target 58 drawn at f1986 in the diagnostic boot and f1987 in the independent history. This does not establish feasibility of split 193 on the S4 cut.

### One bounded change

Node 193 touches coarser 46, which itself needs 9. Two forced splits add six leaves to the initial 55. The pinned root and four inflight children raise the minimum to 66. Nodes 45 and 46 each need one coarser split and two new stitch variants, for a minimum of 65. Old and new variants must coexist even on a cache hit. The S5 rejection test runs inside measured selection on ordinary splits. It uses at most eight coarse IDs and four edge cursors, discards excess IDs conservatively, and retains the exact recovery, funding, fence, ownership, failure and publication checks. It holds no proof across revisions.

S5 rejected these three candidates in all 120 frames without granting them a journal. The diagnostic recorded 1,267 such rejections across all candidates in that interval. An independent square-adjacency pass over the captured pre-change cuts verified 2,364 denials in the restart window and 502 in legacy. The minima ranged from 65 to 72. See `journal/bound-witnesses.json` in the two S5 journal cases. This prefilter also costs time. S5 still discarded 29 atoms in ten abandonments, and its 340 query deferrals include 189 combined owner/deadline cases. A frame can issue multiple queries.

### Two complete delivery paths

1. **Resident S5 delivery.** The spatial need for level-3 node 56, mask 8, began at f1968 and lasted until f1998. Split 13 evaluation 158 began at f1978 (+10 frames, 167 ms). It resumed on f1979–1986 at recovery cursors 0, 18, 20, 21, 40, 43, 48 and 58. Decision, reservation, publication and first draw occurred at f1986 (+18, 300 ms), after nine atoms and 168,865 ticks. All eight reserved variants were ready. Node 56 generation 68 had loaded its grid at f275 and finished geometry at f279. Its 1,156 resident source bytes explain the zero new reads. The split also gained 54, 57 and 59. In the S4 diagnostic, split 13 completed as evaluation 555 at f2084. Its independent history published at f2057.
2. **Funded optical delivery in sync.** Node 147 mask 9 was needed from f1968 to f2137. At f2032 (+64, 1,068 ms), visible parent 36 ranked first with score 16.574. Split 545 failed for slots and donor 193 failed the recovery check in 562. Evaluation 563 proved donor 70. Reads 42 and 43 started at f2032 and f2038, then the donor published at f2050. Split 564 passed at f2051 (+83, 1,385 ms). Read 44 for the group was linked to 145 generation 342 and finished at f2056. Node 147 generation 344 loaded at f2065, became ready at f2070 (+102, 1,702 ms), and waited for the other variants until publication and first draw at f2081 (+113, 1,885 ms). All times are elapsed from birth. The stages overlap.

Use the compressed `journal/events.jsonl.gz` for named evaluations and `derived/events.csv.gz` for transactions. Event 1 reserves, 2 finishes loading a grid, 3 finishes geometry, 4 publishes, 5 records first draw and 6 cancels. Events 8/9 measure a physical request, 11 links a request to a node and generation, and 52/53 open and close funding. `continued` counts transaction continuation. Only event 71 records journal resumption.

## Legacy f1188

All six GS samples have the same camera pose and 128,321 native near pixels. Each result uses the draw list and cut saved with that exact framebuffer. The error measures camera-space depth. Missing reference pixels alone cannot establish a seam. The two-pixel exclusion uses both silhouettes.

| GS | Published / drawn | Submitted triangles | Near P95, m | Near missing | Outside both edge bands |
|---|---:|---:|---:|---:|---:|
| S2b64, both | 58 / 38 | 19,072 | 0.838 | 1,359 | 483 |
| S4 | 52 / 38 | 19,080 | 3.871 | 6,495 | 4,988 |
| S4-sync-assessment | 49 / 35 | 17,576 | 3.871 | 6,495 | 4,988 |
| S5, both | 52 / 38 | 19,080 | 3.871 | 6,495 | 4,988 |

S4 and S5 submitted the same list. Both drew coarse 33, 34 and 142 where the S2b64 GS had descendants, including 135–137, 139–140 and 569–572. Sync had a different draw list but the same RGB hash as S4. Its diagnostic f1188 had completed slot refusals for split 33, the fence-free check on 33 and merges 234 and 148. Merge 147 passed with three variants queued.

In the first independent S5 **history**, request 15 for donor 147 generation 112 began at f1140. The transaction cancelled at f1188 before the read completed at f1190. S4 started that request at f1152, cancelled at f1188 and completed the read at f1198. In the second S5 history, split 33 had already published at f1122. Variants 148, 937 and 938 were pending at f1188. These histories demonstrate different points of delay. Assigning the separate GS image to one particular cancelled transfer would require a shared capture. The next comparison should trace the first divergence in donor choice before f1128, preserving the original boot and draw history.

## Light clocks

Frame zero is recorded separately. Planner ms are `(q_select + q_prepare - pl_service) / 294912`. Selection includes traversal, the new bound and exact assessments. Preparation includes the live transaction, generation checks and publication. The subtraction removes timed I/O and geometry service inside preparation. Work uses `clock_loop` less `clock_stall` on paced restart and the entire loop on legacy. Guest elapsed time sums the recorded periods. P99 conditions can overlap. Hit-only means a positive hit count with zero misses. The host timer returns zero, so the slice timing evidence comes from EE.

| Arm and boot | Route | Planner P99 / max ms | P99 miss / invalidation / hit-only | Work P99 / max ms | >10 ms | Peak triangles | Guest s |
|---|---|---:|---:|---:|---:|---:|---:|
| S2b64 1 | Restart | 18.564 / 43.221 | 19.903 / — / — | 19.720 / 44.416 | 443 | 13,152 | 41.115 |
| S2b64 2 | Restart | 18.564 / 43.221 | 19.903 / — / — | 19.720 / 44.416 | 443 | 13,152 | 41.115 |
| S4 | Restart | 1.033 / 1.110 | 1.043 / 1.029 / 1.050 | 2.225 / 13.368 | 1 | 14,168 | 40.015 |
| Sync | Restart | 4.358 / 16.894 | 12.856 / 7.851 / 0.901 | 5.234 / 17.768 | 3 | 11,648 | 40.032 |
| S5 1 | Restart | 1.274 / 1.400 | 1.369 / 1.374 / 1.259 | 2.619 / 11.360 | 1 | 14,168 | 40.013 |
| S5 2 | Restart | 1.275 / 1.395 | 1.368 / 1.371 / 1.250 | 2.647 / 11.367 | 1 | 14,168 | 40.018 |
| S2b64 1 | Legacy | 21.603 / 28.430 | 21.603 / — / — | 22.929 / 29.453 | 290 | 19,072 | 9.083 |
| S2b64 2 | Legacy | 21.603 / 28.426 | 21.603 / — / — | 22.890 / 29.440 | 289 | 19,072 | 9.081 |
| S4 | Legacy | 0.804 / 0.924 | 0.920 / 0.906 / 0.864 | 2.380 / 18.595 | 1 | 19,080 | 1.292 |
| Sync | Legacy | 0.650 / 3.497 | 3.330 / 1.258 / — | 2.445 / 18.811 | 1 | 17,576 | 1.285 |
| S5 1 | Legacy | 0.824 / 0.932 | 0.929 / 0.914 / 0.891 | 2.403 / 18.589 | 1 | 19,080 | 1.291 |
| S5 2 | Legacy | 0.811 / 0.933 | 0.928 / 0.904 / 0.869 | 2.390 / 18.620 | 1 | 19,080 | 1.293 |

The S5 overruns were f1080 on the restart route and f1188 on legacy in each boot. At f1080 the first boot spent 0.436 ms planning, 0.440 ms servicing, 0.157 ms submitting and 15.543 ms in raw endFrame including 5.303 ms of wait. EndFrame less wait was 10.240 and 10.247 ms across boots. At f1188 the first boot spent 0.911 ms planning and 0.226 ms submitting. EndFrame less wait was 17.375 and 17.383 ms. All four frames had zero new optical reads. The underlying endFrame cause remains open. The complete overrun list, including sync planner spikes at f713 and f969, is in `overruns.csv`.

## Safety, memory and reproduction

The original stream auditor checked coverage, balance, stitch masks, reservations, generations and submitted costs on both history routes and all journal runs. The S5 host fixture matched the exact oracle on 142,420 completed queries over ten 780-frame scenarios. It excluded 489 deferred checks. The cache and stale-journal tests covered faults, fences, hysteresis and 4,064 evictions across 4,096 unrelated keys. These are decision checks. The paused-to-moving DVD trace provides the deadline evidence.

The first restart histories peaked at 1,436,672 live bytes for S2b64, 1,471,488 for S4 and S5, and 1,458,176 for sync. The whole 3 MiB arena remains reserved. The S5 stack arrays contain 48 bytes of IDs and cursors. The linked text/data/BSS comparison is in [summary.json](results/summary.json). The Stage 4 paired high-water result was 7,666,026 terrain bytes plus 371,844 unattributed bytes. Heap and renderer sampling can miss intervening peaks. A new S5 paired measurement, full clocks, other cameras, standard paced deadlines, optical fault/CRC runs and large-map scaling are gated by the failed pilot.

An independent clean clone materialized the fixture again and rebuilt the same S4 timing ELF and S5 extended ELF `b40aa056cf4431660e44db036924616ca7032709aa49fc69d3dbbf035c177a82`. The two producer fingerprints differ only because the second checkout used CRLF for `src/iso9660.cpp` and `src/iso9660.hpp`. All 74 producer files matched after LF normalization. S5 booted its own 180-frame central smoke with one 65,536-byte read. The archive has 36 pilot captures and that fresh smoke, plus the initial S4 smoke receipt. The outer [checksums](results/SHA256SUMS) cover the archive, summary and selected frames. The archive's inner SHA-256 list covers 656 evidence files.
