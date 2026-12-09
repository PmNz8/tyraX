# H2 large maps 3 · PC campaign

**Keep the archived belt reference. Retain the joint full-rate trial as a partial quality improvement.** It preserved all 17 previous passes and reached 20 of 32. Only one of the three additions held to the end of its event. The alternate-frame hold saved about 44% of height writes, increased near jumps and lost a deadline in the worse offset. No measured end-to-end speedup. More PC work remains on ground admission and graceful budget degradation.

[Decision in Polish](RAPORT_PL.md) · [Method and safety](MODEL.md) · [All deadlines](results/EVENTS.md) · [Risk cases](results/CASES.md) · [Windows](results/WINDOWS.md) · [Work](results/WORK.md) · [Timing](results/TIMING.md) · [Motion](results/MOTION.md) · [Reproduction](RESUME.md) · [Manifest](MANIFEST.json)

The [Stage 2 archival draft](https://github.com/PmNz8/tyraX/pull/10) was created after checking the remote branch, ZIP receipt and all 643 manifest members at e2dd961edb8332f6ad96bccfe68a52e39727b347. All original asset lengths and SHA-256 digests matched, including the unused 32-cell image. The original host smoke test and six deterministic replays, including three native comparisons, passed before changes. This study does not modify either earlier study or any runtime build.

## Protocol established before candidate results

Use the [frozen protocol](protocol.json) and the [original quality rules](../large-maps-2/MODEL.md). No endpoint or distance relaxation. Keep the 15 misses and 17 successes as individual events. The [first diagnosis](results/diagnosis.json) assigns misses in priority order to source, selection, unpublished work, motion, retirement, stable boundary, coverage and vertical error. Overlap counters are separate. A stable seam requires a completed owner, a missing equal-resolution neighbour outside demand and no moving or waiting contributor on the same triangle. At long 3030 all 119 unfinished hits are stable seams. This is the only entirely dormant miss. Several returns have both moving faces and stationary seam losses.

M2 advances the same logical phases at 60000/1001 Hz. It holds retained heights on alternate ticks. Genuine topology changes are exceptions, counted together with the edge and inherited refresh they force. Always service I/O, collision, selection, clipping and output. Compare both offsets, paired costs, endpoint lags, local motion and a fixed input replay. Hypotheses include a smaller propagated dirty set for stationary subpatches, pitch-sensitive horizontal scoring, better near-band support and collision priority without filling a throttled cache with static neighbours. Trial alternatives have to beat a complete event vector. The crossing route and seed are held out until qualification. Reference ray computation alone is permitted there before selection. No runtime can consult the atlas or future camera samples.

Validate the two-bank lifetime with delayed completion and the emergency coarse cover with a forced low stream cap. Compare double intermediates with FP32 and a dyadic alternative before deciding which may be promoted. No EE timing inference.

## Causal screen

[Screening code](screen.py) records the camera reference key and source ID with each of the [85 small runs](results/screen). Rows are frame, credit fraction, unavailable, too coarse, incomplete, credited near, all near and maximum seam error. +60 samples may already be in the next event. Qualify against the original windows. Model 1 changes pitch, 2 adds a 3/4 price on the finest split, 3 uses 1/2 there and 3/4 one level up, 4 extends the cross-axis allocation. The latter two can lose turn 270 despite improving long 3030. The guarded collision arm keeps pressure restoration intact but a slow teleport adds eight locked frames. Pure float fails the old 0.1 mm threshold. Q24 preserves it on all probes so far. The quadrant mask reduces refreshes slightly. Qualification must retest the aggregate, including the strictly held-out track.

## Refinement

[Combination pilots](refine.py) compare three marginal split priorities with more detail at steep pitch, bounded speculation, Q24 and dirty quadrants. They expose why testing a single camera angle is insufficient. At 500 m the more aggressive 162-split nadir allocation forces the emergency cover on 118 frames in the 420-frame prefix. The mechanism protects the stream cap but discards fine geometry. The next design caps steep views more tightly and holds the ordinary schedule across temporary page throttling.

## Limits of count-only control

[The check arm](choice.py) shows that merely reducing the nadir split count to 117 still produces 7,931 attempted records in triangle units at descent 150. A larger area in the frustum can outweigh a smaller split count. Subsequent trials must change the spatial distribution. The unchanged admission predicate stays visible on every frame.

## Locked qualification

Freeze [model 9](choice.py) for all main and adverse runs. Its price is half at the finest level and 7/8 at the next. At steep pitch, reduce the altitude term less than model 8 and use the original steep-angle cap from model 1. In the stationary 500 m nadir pilot this sends 5,638 triangles and preserves 73.35% credit. Never change the horizontal score contract. The collision policy uses velocity lookahead and subcell seam guards. During a page throttle keep the original demand until movement resumes. All variants retain two output banks. The larger scratch used for observation cannot participate in runtime decisions.

The [qualification runner](qualify.py) binds every trace to the implementation, dependency, contract, input, clock, camera and complete case. Each of six arms has 42 configurations. [Observation](measure.py) compares independent triangle intersections and measures height changes at the same world location between successive displayed frames. The [video runner](film.py) checks all deadlines separately at 144 squared and records every frame of the six frozen sequences at the original rate.

## Evidence and retained negatives

See the [observation and cost model](MODEL.md), [fixed-input proof](results/assurance.json.gz), [adaptive prefixes](results/adaptive), [qualified traces](results/raw) and [full-rate comparison clips](results/film). The [campaign entry point](runner3.py) gives empty border views an undefined ratio while retaining every service tick. The original grid-only oracle also disagreed with the actual stream on one silhouette sample at exchange 4406 and slow ridge 109 in some controls. The [independent intersection witness](contact.py) records both readings. No credit changed. This does not exempt missing triangles.

For video, use [stationary](results/film/start.mp4), [walk](results/film/walk.mp4), [ridge](results/film/ridge.mp4), [pitch and reversal](results/film/arc.mp4), [landing](results/film/high.mp4) and [low flight](results/film/turn.mp4). All six views in each clip share a timeline. Rows compare B and F. Columns show M1, M2 even, M2 odd. Each sidecar includes the verified frame rate and frame count. Clips were captured at d5455c69. The subsequent change in film.py keeps the publication auditor running between isolated 144 deadline probes. It does not change clip rendering.
