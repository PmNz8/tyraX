# H2 Stage 2

The frozen parent experiment at 5a818eec56af67e65af649f9c22726ef43a2eb1c is the control. Its source hashes, standalone FP32 map, 51 receipts and ISO were checked before the first change. The named transport ZIP (expected SHA-256 5eadd817365706fefc378620978f3438ab0a79e62970693ecb0ff9053d6f4651) was unavailable. Container identity remains unverified. The archived and current flight and turn images are byte-identical by ISO hash, with identical cameras and triangle counts. The current turn peak was 11.334 ms against 11.364 ms. The current flight matched the archived work distribution. Keep the 12 archived boots as control.

## Criteria fixed before screening

Use the parent projection, rasterizer, sky rule and two-pixel erosion on both sides of a silhouette. Report raw disagreement, interior disagreement, P95/P99/max depth error and worst pixel coordinates. Compare near [0,32), middle [32,96), far [96,infinity) in horizontal metres. Report the full map and seven historical references separately. Use 0.0001 m as the numerical depth tolerance on shared pixels for direct regression checks and 0.001 m at shared mesh edges. Count larger changes and investigate any differences in plan, motion, GS output or time to detail. A coarse fallback must never earn an optimization credit. Select once on the flight and turn prefixes with unchanged 16 quarter steps, 384 slots, 320 banks, 177000 native ticks, full morphing and no distance cut. Use full primary routes only for the chosen build.

- Grid replaces ordered edges and corner searches with local queries in an exact 64 by 64 leaf map. Risk comes from partial quadrants and diagonal contacts. Check equality against the original selector and account for working storage.
- Resident admission can avoid the second tree traversal, readiness hashes and priority queue when all groups fit. Fall back to the original priority policy if the complete cut might exceed budget. Test equality near thresholds, under pressure and outside the measured trajectories.
- Further specialization is worthwhile only if it improves the whole moving frame. No scheduling work may enter the pacing wait.

## Checkpoint

Baseline controls completed. Run from this directory in the parent README environment. The external work directory is shared with the verified Stage 1 fixture. Existing baseline code and results are immutable. Generated overlays and new receipts use separate names.

## Qualification lock

The compact overlay at the frozen 16-step settings won both screens with matching camera, per-LOD geometry, preparation, blend and pack counts. Its short flight and turn maxima were 7.881 and 7.217 ms. Rebuild P99 was 0.766 and 0.910 ms. The EE executable selected before full testing has SHA-256 ebf8ba8e6577d47dc5ad376765b98fc795e14e38cac49895a3963ba0f90fd45d. check.cpp compared 6000 deterministic selections and 1479 further trims against the frozen selector, plus 5461 aggregate bounds.

Use py -3.14 -B lab.py $work compact build screen for the short test and py -3.14 -B lab.py $work compact all for qualification or resume. The pressure control uses 64 banks with 384 logical slots. The held-out 31 m/s trajectory is reserved for validation.
