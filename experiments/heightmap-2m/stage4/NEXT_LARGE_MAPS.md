# H2 handoff for larger maps

## Starting point

Use the [qualified Stage 4 source](https://github.com/PmNz8/tyraX/commit/6c11fc80c3f810b11190abe79b0cf65a47b095ca) with the [delivered project](results/game.zip), [playable disc](results/H2-stage4.iso.gz) and [verification instructions](README.md#verify-and-play). The freeze identifies the code before qualification. The delivery on codex/h2-stage4 adds the measurements. The [manifest](results/manifest.json) pins the link and [Stage 3 parent](../stage3/results/manifest.json). Recover scene, player, generator and pinned engine from [Stage 2 recovery](../stage2/RESUME.md).

On this 1,024 m square only, PCSX2 mean / P99 / peak work is 2.468 / 4.767 / 7.537 ms. Mean select, native, blend, pack and endFrame are 0.390 / 0.020 / 0.134 / 0.184 / 1.002 ms. These scopes overlap. Peak charged terrain RAM is 4,285,074 B. Peak observed slots and expanded banks are both 170 against limits of 384 and 320. Keep full morph, 16 quarter steps, 177,000 native ticks, 448 square and the current flight camera as the small-map control.

## Height and geometry contract

- [HEIGHT.BIN](../inputs/HEIGHT.BIN) is 1,052,676 bytes of little-endian FP32 metres. Index 513 z + x starts at (−512, −512) m. Columns advance +X and rows +Z every 2 m. The inclusive last sample is at +512 on each axis. [Map metadata](../inputs/map.json) records the checksum and orientation anchors. Use the binary as the precision reference.
- Seven **mesh** levels change the sampling stride of 8 × 8 cells per patch. Level 0 has 2 m cells, also in flight. All levels currently read one full-resolution source. A **height-data** level would describe which samples are actually available, their precision, filtering and revision. A fine mesh over coarse samples does not recover missing detail.
- Collision in game/inc/terrain_heights.gen.hpp reads the same array directly, clamps at the world edge and interpolates two triangles split from corner 10 to 01. The canonical reference contains all 524,288 triangles. Keep shared edge and corner samples, triangle direction and authoritative collision semantics explicit across resolutions. Interior tile boundaries cannot use world-edge clamping.

## Where residency matters

Paths below refer to stage4/links_bounds/runtime inside the project.

- resident.hpp reads and CRC-checks one exact file before play. Its callbacks always return data and report the requested level. A 16 × 16 table of 32-cell blocks includes parent support. Another 85 bounds cover levels 3–6. The read, scan, dense height storage and bounds grow with area at fixed spacing.
- height_selection.hpp fixes the origin, depth, contact lattice and world cell count. Dense mask storage uses a geometric node count even when the occupied list is short. Revisit index widths, shifts, coordinate precision and root coverage before expanding the world. Traversal depends on candidate nodes and visibility. Do not extrapolate its cost just from area.
- height_flight.hpp and height_flight.cpp expose state, request, sample, range, revision, tileRevision and beginPatch. The resident fast path assumes stable samples. A failed sample can fall back to 120 m and an unknown range to ±10,000 m. Neither constitutes a validated policy for missing pages. Native patches, blended child surfaces and their parent dependencies must be current together. The blended result depends on the displayed parent surface version as well as weights.
- Logical slots, draw banks, temporal transitions, contact work, retained commands and baked bodies depend on active or recently used geometry and update pressure. Keep their real caps, temporary allocations and fence lifetimes in the budget. The Stage 4 shortcut shares pointer commands only. Invalidate bounds, stamps, copied data and dependent patches on changes. Never repurpose referenced storage before consumers finish.

## Questions for a new experiment

Define page identity, origin, sample phase, available resolution, error, conservative height range, validity and revision. Specify which owner supplies each common border and corner, how parent support remains available and how compatible generations publish together. Decide what collision returns while waiting. Track requested versus supplied levels, cancellation, stale completions, eviction, retained parents, memory in flight and time to recover visible detail. Measure loading separately from surface preparation and endFrame.

Reuse [extraction](../extract.py), [collision checks](../grid.cpp), [reference rasterization](../stage3/visibility.py), [matched timing and RAM](main_series.py), [pressure and motion](diagnose.py) and [image comparisons](views4.py). A changed source needs fresh reference depths and controlled missing-page cases. Early fallback coverage, occlusion depth and skyline errors remain in [the tables](TABLES.md#coverage-and-skyline). Define visible demand before scoring the open 95% / 500.5 ms goal. No larger world, streaming bandwidth, 4 km visibility, 8 or 32 km map, or physical console result has been measured here.
