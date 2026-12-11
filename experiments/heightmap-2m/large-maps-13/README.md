# H2 stage 13 boundary qualification

The candidate passed geometric G95 in every scored visible boundary update. Repeated northwest terrain-only overruns keep stage 12 as the recommended playable release. [Results and measurements](RESULTS.md)

The experiment compares the stage 12 optical release (A12) with a candidate (B13) on the same heightfield. The stage 12 report checkout is `98df5f06e35c9e58ebf3876200d0f8d8c644b681` and the measured stage 12 source is `b3f0181ef962ce29157ab0fb55e17ea60206bf5d`.

The qualification sites and holdouts are frozen in [routes.json](routes.json). The original east border uses route 26 and is independent of the eight new routes. Each new tour crosses the old ramp, stops near a side or corner, turns the camera, follows the boundary, lands, walks, takes off, returns to its starting area and settles. An extra west side and a second northeast approach are reserved if a final holdout is opened during development. The offline sweep samples both sides of the actual integer thresholds.

The original conservative bound preceded the projection-aware submission cap. Stage 2 [reports 13,094 triangles at a corner](../large-maps-2/README.md) with an unbounded 144-split cut. The stage 12 guard charges 32 triangles for each of 81 possible roots and 112 per split, giving 40 conservative splits. The separate emitted-geometry budget, finite-domain dependencies, heap and publication bounds remain necessary when evaluating alternatives.

The uncapped planner passed every shown frame of the original east tour. Fully supplied high-angle views at 82 m exposed a separate allocation problem. A centred portion of the projected ground footprint improved those views. On the west tour an overflowing full cut caused repeated counting and packing. The next comparison uses the existing exact cost index after a saturated cut, then measures three low-altitude split allocations against the fraction of a 512 m neighbourhood inside the world. The same geometry cap applies on every update.

The measured configuration uses `H10_FLAGS=799`. The stage 12 neighbour links are active in every build. The separate optional retained triangle stream is disabled in this configuration.

The eight-route EE timing screen selects the hardest side and corner by the visible-frame P95 service time with mean service time as the tie-break. The follow-up repeats use the original speed at each site. The north side (20 m/s) and northwest corner (40 m/s) ranked highest in their groups. The northwest terrain-only run also crosses the same waypoints at 20 m/s.

The outward high-altitude `screen13.py empty 11` fixture exercises the no-reference-hit case. A zero denominator receives an N/A count and contributes zero passes and failures.
