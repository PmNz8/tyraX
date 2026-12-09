# Storage, live work and receiver contract

## Budget ledger

The comparison charges terrain and the carried renderer/engine allowance together. The 1,710,638 B residual is unchanged from the small scene and remains uncertain. There is no second tolerance. The target model in [surface.py](surface.py) rounds each new array up to 64 B. The table uses 192 units, 4 km, disc and 7,168 triangles. [Raw records](results/raw) include the complete recalculation for every radius, channel and cap. The original controls use [layout.py](../large-maps-1/layout.py).

|Allocation|B|Target storage or role|
|---|---:|---|
|Carried residual|1,710,638|Small-scene estimate|
|Resident coarse field|66,624|129 × 129 float32, padded|
|Code and stack|98,304|Allowance including traversal, arithmetic and scratch stack. No linker measurement|
|Level constants|4,096|Offsets, dimensions, section ranges, camera and lookup constants|
|Grid pool|73,728|192 × 384 B. Each unit fits 81 float32 heights and 60 B of ID, address, phase and dirty state. Five units cover a 289-sample grid|
|Active index|16,384|1,024 int32 entries plus 64 B per unit for remapping, support and temporary indices|
|Frontier|20,608|81 + 4 × 192 + 8 entries of 24 B, including int64 score and uint32 ID|
|Decision history|9,216|48 B per unit for wanted, current and next IDs, phases and flags|
|Requests|25,088|392 × 64 B including page ID, priority, token, epoch, times, transfer and state. Forecast fits the second half|
|Read staging|63,168|Three aligned blocks of 16,960 + 4,094 B before padding. Two are reserved for a pair. No compressed decoder|
|Expanded output|1,376,256|Two banks of 7,168 × 3 × 32 B|
|Commands|28,672|Two banks of 224 × 64 B, each referencing up to 32 triangles|
|Release tracking|6,272|392 × 16 B for page IDs and expiry metadata|
|Tile scratch|2,048|Current patch, parent samples and temporary face data|
|Morph bounds|124,416|Two 81 × float32 intervals per occupancy unit|
|Fixed|3,625,518|All rows above|
|51 page slots|868,224|Each holds 16,960 B and 64 B of indexing, LRU, status and pin state|
|Full|4,493,742|5,585 B below 4,499,327|

A 64-cell page stores a 16 B header (two bounds, key and revision), 65 × 65 float32 samples and 44 B padding. A single resident coarse field has no page slot. Runtime only touches local records. The collision lookahead uses at most four additional keys in the fixed request margin. Source pages stay pinned while a grid is active. A release at update f is also protected through f+2 and reusable at f+3. This covers two prior outputs. A slot without an eligible victim applies back pressure. Failed, stale or refused records retain their physical cost. Tests check address identity for all retained grids every update.

The CPU can overwrite an old displayed grid only because the receiver gets an independent, complete stream. It alternates banks. The modeled receiver must signal completion before reuse at f+2. A later completion would require a stall or another charged bank. No wait was injected for this assumed two-update lifetime. The host generates three independent records per face, each eight float32 components (XYZW and neutral RGBA). There are no degenerate triangles in this list. The code counts packets and reserves command memory. It does not construct TyraX DMA tags or simulate the consumer. A possible next path is to send these aligned records in at most 96-vertex batches, with bounded output and explicit retirement. A strip, textured vertex or different packet header requires new expansion, alignment and cost tests. No console time follows from this work.

## Occupancy and timing

Used bytes charge all fixed pools plus installed slots, including unused capacity in fixed arrays. Separately, versionsLive counts actual grid samples. Each active grid sample costs four bytes plus the two float32 bounds on finalists. reservedStreamUsed is the current plus prior output with command allowance. At 4 km on disc, both policies first reached all 51 slots at long update 1,511. Belt kept up to 21,872 triangle equivalents before clipping on ridge update 119. Its largest output was 6,233 triangles or 18,699 records on exchange update 4,200. The two live outputs and commands reached 1,218,944 B one update later. Across the six historical routes the peak was 6,145. The largest surface refresh on the separate descent was 14,985 vertices or 59,940 B at update 20. The 972 new-sample cap did not bound this work.

The portable C++ smoke program and replay deliberately use fixed maximum capacities of 480 units. The x64 planner object occupies 49,776 B and the surface object 50,616 B before dynamic payloads. The target pool sizes above instead use compact IDs, packed phases and the actual capacity. Python objects, the vectors' spare capacity, x64 pointers, the observer's 216 B tile copies, memory mapping and full histories belong to the host. The largest reported process high-water mark was 415,178,752 B across the main logs, including earlier activity in that process. This does not establish a console allocation. Both target object layout and residual still need a linker and physical-memory check.

On turn, belt made 251 new grids and 5,602 surface updates, reused 60,405 unchanged grids, and rewrote 453,762 vertices. 2,060 refreshes had a face change without an interior phase change. Parent dirtiness propagated on 1,308 retained grids. These sets can overlap. It wrote 1,815,048 B of displayed grids and 162,648 B of bounds. Its 5,030,421 records occupy 160,973,472 B across the run. Guarded view modeled 4,584,214 strip records or 146,694,848 B. The new list sends fewer triangles and more record bytes. Grid work also increased from 84,483 vertex writes. The material improvement is image quality and response at the same limits.

The selector in [picker.hpp](picker.hpp) checks the ordered plan and phases from the same **completed page set**. C++ does not implement the simulated drive. [parity.py](parity.py) replays the reference channel, checks all non-timing work counters except separately recorded wait and collision checks, and independently reconstructs selected grids. Native selection plus advancement P95 was 0.0496 ms on belt turn. C++ grid construction P95 was 0.0859 ms. Expansion and clipping P95 was 0.2520 ms, P99 0.2906 ms and maximum 0.3362 ms. Pack timing includes observer tile copies. These are separate host intervals on Windows x64, with some batches running concurrently. Percentiles cannot be added into an end-to-end deadline. The 10 ms integrated target remains untested.

## Counting rules

- newSamples charges the size of newly admitted grids. sourceReads includes the grid samples and the 25 coincident coarse loads per changed grid. samples adds fresh bound construction and three native collision loads where available. boundInputReads counts nine interpolation operands per fresh bound vertex. phaseReads counts three displayed-parent operands per applicable output. These are logical accesses, with no assumption about cache hits. The control's samples field counts the original preparation copy and collision. It omits its later cached arithmetic. Use blendVertices and surfaceBytes for that part.
- edgeOnly and inherited are diagnostic tags, not a disjoint allocation of cycles. changedY counts differing heights on retained grids. motion is the maximum retained-grid height difference per update, including off-screen and far positions. The 144 × 144 fixed views measure separate depth and silhouette motion.
- triangles counts submitted nondegenerate faces including seam subdivisions. storedTriangles is the local equivalent before clipping. joins2 and joins4 count patch interfaces, including hidden ones. packBytes is record volume in both implementations. The candidates actually fill those records. The inherited controls estimate the strip volume only.
- [Complete metrics](results/metrics.json.gz) give sample count, mean, median, P95, P99, maximum, first peak update and sum per numeric column. A sum of occupancy samples is a time integral in update units. [Diagnostics](results/DIAGNOSTICS.md) shows neighbouring updates at the turn peaks. Read and page counters exclude separate base boot except in the admission table.
