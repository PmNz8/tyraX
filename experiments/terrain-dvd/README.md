# Quadtree terrain flight experiment

This opt-in experiment replaces the native terrain geometry producer in the frozen Skalna Dolina flight fixture. The editor continues to generate its ordinary native terrain. The supplied source overlay targets the two archived fixture translation units for the native material, player, collision surface, camera, clipping settings and original StaPip library. An external build receipt verifies the original objects and revision before relinking the fixture. The experiment bundle contains the build kit, replay tools, disc builder, measured configuration and evidence.

## Disc and runtime

The playable disc boots `TYRAX.ELF` from `SYSTEM.CNF`. `QINDEX.BIN` holds the complete catalog. `QGEOM.BIN` contains global FP32 triangle-list positions from the validated E32 locked export. The loader checks the header, file extent, offsets, counts, bounds, payload version and CRC32. StaPip receives separate stable position and colour streams. Shading uses the frozen scene tint and the source heightfield central difference, including native light evaluation. At off-grid QEM vertices the difference samples the native triangular height function. The source geometry is in metres. The frozen ELF collision table has a small decimal-rounding difference from the original authoring heightfield.

Only the root is loaded synchronously at normal startup. The complete logical cut covers the map at every frame. Each accepted split replaces one parent with four ready children. Each merge reserves a ready parent before it retires the children. The selector checks actual visible triangles, position records, bags and a stream-capacity estimate before admitting a transition. A warm cache keeps cold candidates on a separate evictable list. A free extent list reserves final position and colour storage for all incoming nodes before work begins. A rejected request leaves the previous cut intact.

The device writes to one of two aligned 64 KiB page buffers. One `sceCdRead` can be in flight, polled with `sceCdSync(1)`. Several nodes can reuse a page and a node can span several pages. The loader checks the node ID, slot generation and payload version before it copies records into the reserved span. A CRC failure invalidates the corresponding page data and retries at most twice. Cancellation can change the recipient of a future CPU copy but never the destination of an in-flight device transfer. Optical media bypass the Live Debugger's writable command-file fallback. Normal pad input remains active.

The bounded pool contains 98,304 Vec4 and 98,304 Color records, totaling 3 MiB. Sixty-four descriptors have stable addresses. The main render path does not allocate per frame. The first benchmark frame allocates the requested diagnostic buffers. A retired slot remains protected for two successful outer end-frame epochs following its last draw. In stock A the pipelined renderer owns at most one previous presentation job. Submission of its successor completes the previous VIF sequence. The ordinary non-pipelined path drains at frame end. Baked/stamp storage remains engine-owned. The new slot receives a fresh monotonic content stamp and BBox version after CRC validation. See the format and planner documentation for bounds, budgets and recovery behaviour. [Converter](pack/README.md)

## Profiles and measurements

The default playable uses the 15,000-triangle, 2 px Q-match profile, V256 native window plus a conservative lead/retention envelope, 448 × 448 and native C0 clipping. The edge of a visible published node can extend beyond this envelope. Root fallback and published detail must be reported separately. The fixed 500 µs preparation budget includes incremental expansion and publication. After the pilot measured a worst 116 µs slice at 24 records, the final build used 12 records and a 70 µs scheduling margin. Report actual overruns for each run.

The playable ISO contains no benchmark sidecars. In a measurement disc, `STAGE2.CFG` selects the archived camera and timing protocol. A separate `QTEST.CFG` has the following whitespace-separated numeric fields. The first seven are required if the file is supplied.

| Position | Meaning |
|---|---|
| 1 | Exposure, 0 for Q-match, 1 for a 512 m horizontal radius, 2 for the whole map, 9 for the no-terrain RAM control |
| 2–3 | Visible triangle budget (10,000 or 15,000) and threshold in thousandths of a pixel |
| 4–5 | Fixed resident node count (0 for streaming), disable outer culling for a diagnostic |
| 6–7 | Synthetic minimum read age in rendered frames and fail-every-Nth-read interval |
| 8–9 | Rich diagnostic masks/events and six-cycle run with a 600-frame hold |
| 10–11 | Fixed-simulation straight flight in m/s (0 uses the archived route) and one injected CRC failure for a specified node (-1 disables) |

Diagnostic masks and events record actual node identities, geometry residency, publication, submit and retargeting. The selector has no access to the route generator. The PINE readback mailbox is outside the render path and publishes a complete result after the final drain. The bootable disc also runs in free flight without PINE. Measurements from the PCSX2 CD/DVD backend characterize that emulator profile. Physical drive seek times require a console.
## Stage 2 regular terrain

The [Stage 2 study](stage2study/README.md) contains the separate R16 prototype, flight controls and reproduction tools. The [regular exporter](regular/README.md) produces versioned height grids, shared edge masks and list/strip templates. The [DVD runtime](stage2runtime/README.md) publishes a balanced cut across a quartet and the neighbors with changed edges. The [memory observer](stage2ram/README.md) measures attributed terrain cost against a matched no-terrain control.

The G0 R16 strip experiment uses four initial 512 m patches, 64 descriptors, a 3 MiB expanded geometry arena and a nominal 15,000-triangle admission budget. Six full cycles and a hold reached 7.062 MiB of attributed terrain. Three matched legacy boots put the worst post-start loop around 15.5 ms. At both reversals the shared-near P95 depth error was 0.838 m against the native reference. The playable experiment retains the original renderer and camera input and exposes the remaining near-detail and turnaround costs.

## Stage 3 scheduler and world radius

The Stage 3 experiment uses the Stage 2 DVD as a frozen control. It reproduces a repeated split and merge, tests exact quartet and neighbor reservations, and runs an alternate 96-descriptor profile with the original 3 MiB arena. The same planner can be replayed against a bounded 8 km host catalogue. The ordinary DVD remains a 1 km experiment. [Stage 3 experiment](stage3/README.md)
