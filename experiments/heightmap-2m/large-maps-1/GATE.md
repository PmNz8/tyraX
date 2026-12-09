# Promotion decision before ridge

The [initial screen](results/screen.json) was followed by the [axis and scaling probe](results/probe.json) specified in 93f13cb6. All use the [same contract](METHOD.md). The following percentages pool visible reference pixels at recorded observations, including cold start. They do not measure uniformly time-weighted scene quality.

|Route, radius and triangle cap, disc64|Square|View|Axis|
|---|---:|---:|---:|
|Turn 4096, 7168|25.12%|34.00%|23.57%|
|Turn 4096, 12288|37.29%|64.70%|65.05%|
|Turn 4096, 20480|75.72%|73.31%|79.97%|
|Exposure 4096, 7168|12.32%|26.48%|17.10%|
|Exposure 4096, 20480|61.94%|62.44%|70.58%|
|Scale 512, 7168, 32768 m world|39.73%|61.31%|77.63%|

Promote **view** and **axis** to the longer scenarios and the common portable cut and morph core. View makes the most of a tight cut in both 4096 m locations and finishes the high-budget turn at 98.6%. Axis protects reversal quality under the higher limit, with 3,288 surface writes against 8,212 for view and 3,484 for square. The same advantage in rewrites occurs on exposure, with 1,575 against 3,828 and 1,619. Square is useful for abrupt reversals and can beat view in aggregate. It loses settled forward accuracy. Ahead added 3 sector reads on the high-budget 64-cell turn without improving any final event ratio. Keep it as a screen only. Keep both page sizes for sensitivity and prefer 64 cells when command latency dominates.

The first independent areas confirm a cost and quality trade. Visible accuracy is still below the intended deadline in several cases. The separate [checks](results/checks.json) cover stale requests, edge samples, an exact H2 cut, continuous contacts and a stable return. The emitter has no hardware packaging, shaders or occlusion culling. Carry both policies forward to quantify failure modes. A successful host port does not authorize engine integration or a memory increase.

The [evaluation matrix](campaign.py) keeps ridge separate until this decision. It includes a real pressure case using only 6 or 13 available 32-cell slots at 4096 m, and a temporary six-slot restriction followed by release. It also checks the higher RAM ceiling at fixed geometry. Larger budgets are sensitivity settings. The authoritative card for each run is its config and the results remain scoped to this terrain and chosen poses.

## Follow-up after the matrix

Ordinary short loops did not evict pages in the 64-cell configurations. The supplemental distance test flies 1,921.92 m out at 40 m/s, reverses and returns without any teleport. Compare both finalists at the primary and high geometry settings. This tests reuse beyond a brief circuit. Also examine a stationary admission delay at the low start of the high route because the initial coarse field there rises above the camera. Keep the original cold observations and limits.

The original jitter trial produced 157 admissions and retirements over updates 90–179 for axis under the preferred budget. Test the same two policies with a 0.125 m hysteresis interval on downward integer transitions of selection X and Z only, one sixteenth of a native cell. Keep true camera, collision, visible bounds, event schedule and scoring intact. Repeat jitter, turn, ridge and laps at both endpoints as a separate matched sensitivity trial. No original row is replaced.
