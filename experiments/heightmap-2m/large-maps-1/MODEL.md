# From request to visible surface

[Protocol](METHOD.md) · [Code](simulation.py) · [Ledger formula](layout.py) · [All reservations](results/budgets.json.gz)

## Frame and data flow

All dimensions are metres unless noted. Add 16,384 to world X and Z for non-negative internal coordinates. Offline [cameras](results/cameras) store X, Z, eye Y, commanded height above ground, yaw and downward pitch in degrees, XZ velocity in m/s and an event label. Bookkeeping uses an integer clock in thirds of a microsecond. One update is 50,050 ticks. The score uses horizontal distance and the reported ray error uses 3D distance. The oracle clips the physical world and radial limit.

1. Bake poses from a source first, including the prescribed AGL and canonical eye height. Replay at fixed times. Selection sees XZ, integer AGL and an eight-way heading. It never uses the sampled ground or the reference hits. A game needs a safe AGL estimate when data are pending. [Media](drive.py) opens only the coarse base, seven fixed-stride descriptors and a file of pages. Only a completed, requested, current operation can read its payload. The master, observer tables, full history of page IDs for reload statistics and camera recording are host instrumentation.
2. Start with one 4 × 4 cell grid per 1,024 m root covering the enclosing square. No rejection by an unknown height range. A radial AABB test limits refinement. This conservatively submits some invisible geometry. Each split creates four children. Its 9 × 9 height grid supplies all four. Level 6 splits give 128 m data, level 0 splits give genuine 2 m data. The unsplit base has 256 m spacing. A local priority heap sorts normalised squared distance with a height term and deterministic ties. Square uses Chebyshev distance. View multiplies squared distance by 1, 3 or 6 in the forward 90° sector, other forward half or rear. Axis uses 1 in either axial sector and 4 elsewhere. Ahead requests an additional cut projected one second along the current velocity only after current demand. Reuse an identical quantised plan. The optional guard keeps the previous integer for up to 0.125 m when crossing it downward. This stabilises small reversals at an integer. It never moves the observer, collision sample or root cover.
3. Insert the containing parent and touching coarser neighbours first, recursively. Within the domain all three must be complete before a child can begin. This prevents a second level gap. Cap all active splits including old ones. The prepared surface is always backed by actual ready data and its parents. Start up to four new grids per update. Advance one eighth per step, retiring a parent only after its dependents disappear. A request can reverse an unfinished fade. Old pinned pages cannot be victims. Last-use pins extend through the following two updates.
4. The parent at odd coordinates is the linear prolongation of the even samples, using the 10–01 diagonal at double-odd positions. Adjacent equal-level grids take the smaller phase for their common odd edge samples. At an unmatched side use the coarse line. Even points, including corners, are unchanged. At the physical boundary allow the current phase. A fully supplied point takes the original FP32 value directly. A changed five-phase signature triggers a new surface version. The immutable dataset has revision 1. Dynamic terrain edits and arbitrary mixed asset revisions remain outside this test.
5. The first demand is the collision page for the actual position. A missing page returns an explicit wait, even if a coarser visual fallback exists. On a hit evaluate the canonical triangle in the native page. The camera script proceeds independently and records every wait. This is a fault-injection benchmark. A real character would have to wait or use a previously verified position. [Admission](admission.py) tests a separate stationary hold without erasing any cold failures.
6. Morphing alters heights only. All patches and all submitted triangles are counted even when outside the circular projection. Neighbouring coarse cells meeting finer cells gain a midpoint on that same coarse edge, so splitting the coarse triangle along the edge preserves its plane. Each changed boundary adds four triangles. Unstitched tiles use four strip rows with 46 records and 12 degenerates, stitched tiles use independent triangles with three records each. Count one estimated packet per 96 records or fraction, per tile. The prototype emits a tile list, height grids and a stitching rule. Expanded streams and transfers are charged analytically. It does not submit VIF or GS commands.

## Storage and service

|Layout|Records|Inclusive edge bytes¹|Headers|64 B padding|File B|Encode s|
|---|---:|---:|---:|---:|---:|---:|
|32 cells, 4,416 B|349,504|90,871,040|5,592,064|15,378,176|1,543,409,664|14.32|
|64 cells, 16,960 B|87,376|45,086,016|1,398,016|3,844,544|1,481,896,960|13.41|

¹ Extra row and column over P² per record, including the external boundary. The last 66,564 B field is separate in both cases. Encode time includes pyramid extraction, bounds and edge checks through writing, excludes the subsequent SHA pass. The [measured ledger](data/pages.json) records per-level offsets, hashes and process peaks. No compression, texture payload, external global extrema or uncharged table. Direct decimation is phase zero from (−16384, −16384) m. Read the coarser vertices from the same record's even coordinates and keep the live parent pinned. No additional filter neighbourhood. Bounds enclose the entire fine source footprint and are verified during encoding. They travel with the page. Only the horizontal bound is used at runtime. The header address uses level, Z, X. The runtime key uses level plus one, X, Z and is converted explicitly.

|Level|Spacing m|Mean absolute m|P95 upper m|P99 upper m|Max m|
|---|---:|---:|---:|---:|---:|
|0|2|0|0|0|0|
|1|4|0.0084|0.04|0.08|1.179|
|2|8|0.0300|0.11|0.23|2.464|
|3|16|0.0929|0.32|0.67|6.708|
|4|32|0.2816|0.96|1.92|14.232|
|5|64|0.8494|2.86|5.46|30.782|
|6|128|2.5471|8.41|15.18|63.621|
|7|256|7.5039|24.05|41.82|138.392|

[Full node errors and locations](data/lod_error.json) took 18.90 s after loading the master, for 268,468,225 nodes per level. This measures offline surface error, independent of visibility. The coarse maximum indicates why spawn safety needs its own check.

The base is read first as 67,584 sector bytes. The simulated disc profile takes 27.528 ms for that operation. Each later operation spans all 2,048 B sectors containing the record. Charge start, distance-sensitive seek, a serial transfer and completion. The next operation can start after transfer. Profile parameters are assumptions in [contract.json](contract.json). Completion becomes visible at the next update. Sequential layout permits repeated sectors and seeks on level changes. Requests are deduplicated and reprioritised. Cancel pending jobs on demand loss, use an epoch plus per-request token for late arrivals including an old request for the same key. Prefer an unpinned unrequested victim, otherwise replace lower priority data. Apply back pressure if nothing is replaceable. The physical clock is entirely independent of host file speed.

## RAM ledger

All values below are **modelled bytes**. The target uses 32-bit references, explicit integer fields, FP32 data, 64-byte pool alignment and bounded storage. [Stage 4 primary](../stage4/results/primary.json) circuit-1 records a 473,280 B logical pool and 1,048,480 B bank pool at 170 entries, including the latter's pointer table. Subtract these and 1,052,676 B of original heights from 4,285,074 B. Carry 1,710,638 B as the estimated shared engine and renderer residual. Its components can overlap or grow differently with this scene. The initial rounded estimate for the two pools was 80 B high. Recomputing the derived ledger from these exact recorded values changed no page count, geometry limit or observation. The residual and minimum replacement geometry now sum to exactly the same base as before.

|Component at 4096 m, disc, 64 cells|7,168|12,288|20,480|
|---|---:|---:|---:|
|Shared residual|1,710,638|1,710,638|1,710,638|
|Geometry and active versions|1,521,760|2,499,840|4,181,760|
|Resident 129² including alignment|66,624|66,624|66,624|
|Extra code and stack estimate|65,536|65,536|65,536|
|Constants, level offsets and bounds|4,096|4,096|4,096|
|Cut workspace|12,352|21,184|35,200|
|Request and preparation queues|5,632|11,520|20,864|
|Three aligned I/O buffers|63,168|63,168|63,168|
|Retiring surfaces|30,720|66,048|122,112|
|Fixed subtotal|3,480,526|4,508,654|6,269,998|
|Page capacity at the three comparison points|59|104|124|
|Full reservation|4,484,942|6,279,150|8,380,974|

- The enclosing root count is bounded by (2R/1024 + 1)². With N roots and S splits, reserve N + 3S leaves and at most four stitched sides per split. Limit S to floor((triangle budget − 32N) / 112). Reserve 46 records per leaf plus 50 per possible stitched leaf and 12 per possible stitched side. Each record costs 32 B for position and colour. Two draw banks each carry the record bound and 128 B of commands and state per leaf. Two banks of 384 B per split hold the current and preparing 81-height grids, versions, weights and metadata. Take at least the previous 1,521,760 B. Two further generations of slots are reserved for retirement. Draw stream reuse assumes completion before a bank is overwritten. A longer DMA fence would require a stall or a new estimate.
- The intended layout uses 48 B per candidate for the root and child frontier plus 16 scratch entries, 64 B per request for two cuts plus eight extra entries, and at least one staging buffer or one per outstanding read. Each staging buffer allows both partial edge sectors. A resident slot is the aligned record plus 64 B for ID, revision, offsets, pins, replacement links and status. Cap the cache at 256 slots. Reject fewer than four by construction. A valid reservation can still starve the dependency chain. The pressure test temporarily admits six without releasing the fixed reserved pools.
- The C++ PC object reserves its maximum arrays for all configurations and is measured separately. In a target build specialise arrays by the chosen S and root count. A 16 B heap entry, split indices and phases, mesh IDs, grid signatures and slot handles can occupy the charged frontier, leaf, surface and page metadata. Host dictionary and NumPy caches of parent prolongations can instead be reconstructed from pinned page data, as in the portable kernel. The ledger describes one possible implementation. It is not a map file from a linked PS2 build.
- The actual code size, allocator fragmentation, texturing, renderer command reuse and scratch, VU and DMA lifetimes, simultaneous game I/O, audio and game headroom are unverified. Only the historical untextured links path has the earlier measurement. The model cannot certify the full game's budget. Occupied charge is fixed plus installed records. A fixed allocator pays the entire reservation even while free slots remain. No change to the approved game budget follows.

## Reading the evidence

Each [raw record](results/raw) has named columns and a numeric row per update. Time suffix Ns means host nanoseconds. Ticks are simulated thirds of a microsecond. Host time includes selection, Python media handling and actual file retrieval, publication, surface work and tile counting. It excludes the separate oracle interval. The C++ interval includes cut reuse or rebuilding, resident key indexing, state, grids and emission counts. It excludes the Python bridge, scheduler, disk, visualisation, reference and output comparisons. CPU timings are descriptive.

- Node tests include the radial tests. No runtime whole-world walk, full-world error lookup or height frustum culling occurs. Support, dependency, signature, victim and edge tests are separate. Lookups count specified cache queries. C++ probes count hash slots visited, including collisions. A frame's zero preparations need not mean zero work.
- Samples count new 81-point grids plus the collision triangle. Blend vertices count recomputed grid positions. Surface bytes charge native and parent copies at preparation plus writes. Pack bytes represent all drawn records at 32 B. The PC kernel reads native points directly for changed grids. Its internal copy and cache traffic can differ. Held counts retired grids. Pending surface omits already started fades, which are counted as transition. Published counts reaching full weight, including re-completion during reversals.
- Bytes are issued sector bytes. Scatter is the sum of absolute jumps from the previous end in sectors. Tail useful counts complete sector reads that supplied a grid or a collision sample at least once. This does not imply use of every byte. Waste counts late, refused and evicted-unused transfers. Unused at stop and outstanding are separate. Wait ticks sum request-to-install delays. Oldest ticks include still-pending demand. Readiness and residence do not imply a displayed surface.
- Samples store independent false-sky and false-ground counts, effective detail and incomplete weights, absolute errors and worst locations. A negative step in the observer denotes an unfinished contributing triangle. Fixed-pose changes count changed pass flags. The error tables use all sampled hits for vertical, common hits for ray depth and all columns for top silhouette. Additional ground over source sky is counted separately. Late observations do not backfill failures. Pixel indices are row-major. The longest deficit span is between the first and last observations in an unbroken run of failed observations. Empty sky does not pass.
