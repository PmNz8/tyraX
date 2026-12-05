# Stage 3 reproduction on the second Windows PC

The recovered inputs reproduce the published large-world and captured-checkpoint host results for S2b and S3b. The archived Stage 3 diagnostic and playable game both booted from the emulated optical drive on the second PC. A locally compiled DVD timing baseline requires the instrumented game project.

## Decisions

| Question | Status | Evidence |
|---|---|---|
| Has Stage 3 been reproduced? | Host controls reproduced. Path B source reconstruction in progress. | Original experiment tree, both final overlays, R16, boot sidecars, optical harness and reference cameras verified. |
| Did a new planner improve performance? | Pending | The experiments run the recovered planner. A local same-slot primary timing baseline is required before changing its decisions. |
| Does the complete system qualify? | Local result pending | The archival 96-slot arm exceeded the work and RAM limits and missed both image and detail requirements. |

## Archive comparison

Historical figures come from `recovery/stage3-report.md` and `recovery/stage3-repro.md` in the verified recovery ZIP. The primary loop includes waits other than the separately measured paced presentation stall. The rich and GS observations each use their own draw sets.

| Measurement | Historical | New baseline | Difference | Explanation |
|---|---:|---:|---:|---|
| Archived S3b cold ISO, eight frames | 1 × 65,536 B read, 0 CRC failures, 32 submits, 1 publication | Same archived executable on new PC | 0 for these counters | Rebuilt ISO matches the published image digest. Both entry bytes and optical boot verified. |
| Host replay from the Q2 witness | Six cases per slot count | All twelve summaries match | 0 | Same captured Q2 starting state and full 780-frame host paths. |
| Large-world published counters | 16 configurations, 11 fields each | 176/176 fields matched | 0 | Both radii (4000/4096 m), altitudes (30/500 m), availability delays (0/6 frames) and slot limits. |
| Large-world stationary surface / restart publications | One final signature, S2b 4–7, S3b 13–24 publications | Same | 0 | Every host case ran from the root over the complete 1280-frame route. |
| S3b worst legacy loop / selection / preparation / endFrame at f9595 | 103.837 / 103.018 / 0.155 / 0.473 ms | Pending | — | Requires cold EE/DVD replay. |
| S3b work median, legacy / central | 14.72–15.59 / 15.29–16.66 ms | Pending | — | Three fresh boots per route. |
| Separate renderer spike, legacy-1 f1188 | endFrame 25.577 ms in a 36.087 ms loop | Pending | — | Measured independently of the worst selection frame. |
| S2b/S3b EE optical stop and restart | Both stable over last 120, 3 restart publications each | Pending | — | Historical Q2 alternated between 52 and 55 leaves. |
| S3b seven camera views | 4/7 rich, 5/7 GS | Pending | — | Both historical reversals failed near coverage. |
| S3b persistent needs delivered by frame 30 | 32/209 at 20 m/s, 43/292 at 40 m/s | Pending | — | Requires independent targets and complete denominators. |
| S2b RAM including renderer cache and stack | 7.544 MiB, 7.898 with allowance | Pending | — | Paired 29,460-frame terrain and zero-terrain runs per arm. |
| S3b RAM including renderer cache and stack | 8.302 MiB, 8.656 with allowance | Pending | — | Same observer ELF for the two arms. |
| S3b visible triangle peaks | 27,752 primary, 28,200 rich | Pending | — | Admission used the nominal 15,000 cap. Turning towards the published surface could expose more geometry. |

Each slot configuration completed twelve host routes, including four 1 km controls. The 8192 m fixture's verifier checked 87,380 parent edges and the corner leaf with ID 87,380. The delayed atomic group, cancellation, stale generation and mask, two-frame renderer protection and cache reuse checks passed. The R16 decoder checked 2604 equal-neighbor pairs, 1240 fine/coarse interfaces and six malformed package controls. These measurements cover the host decision model. EE, DVD, GS and console memory have separate measurement paths. [Host receipts and counters](host-results.json)
