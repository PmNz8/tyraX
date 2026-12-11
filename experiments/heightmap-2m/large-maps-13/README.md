# H2 stage 13 boundary qualification

The experiment compares the stage 12 optical release (A12) with a candidate (B13) on the same heightfield. The stage 12 report checkout is `98df5f06e35c9e58ebf3876200d0f8d8c644b681` and the measured stage 12 source is `b3f0181ef962ce29157ab0fb55e17ea60206bf5d`.

The qualification sites and holdouts are frozen in [routes.json](routes.json). The original east border uses route 26 and is independent of the eight new routes. Each new tour crosses the old ramp, stops near a side or corner, turns the camera, follows the boundary, lands, walks, takes off, returns to its starting area and settles. An extra west side and a second northeast approach are reserved if a final holdout is opened during development. The offline sweep samples both sides of the actual integer thresholds.

The original conservative bound preceded the projection-aware submission cap. Stage 2 [reports 13,094 triangles at a corner](../large-maps-2/README.md) with an unbounded 144-split cut. The stage 12 guard charges 32 triangles for each of 81 possible roots and 112 per split, giving 40 conservative splits. The separate emitted-geometry budget, finite-domain dependencies, heap and publication bounds remain necessary when evaluating alternatives.

