# Regular DVD terrain runtime

This overlay extends the frozen Q4 camera, scene and PINE benchmark harness. The regular generator supplies QDV2, a 1,365-node BFS catalog and one row-major 17 × 17 FP32 height grid per node. The same bytes back the list and strip renderer paths. The executable checks lengths, identity, extent bounds, duplicate physical extents, draw/traversal bounds, CRC and FP32 range before publication. Each physical payload starts on a 16-byte boundary. Catalog order and optical layout are independent.

Generate the overlay with Python and the retained stage one build kit. The quiet library has the same rendering behavior as A with its periodic VIF arena report disabled. Use the stage two quiet build wrapper, specifying the configured A checkout as the repository for the native DLL and SDK paths.

~~~text
python -B stage2runtime/materialize.py OVERLAY --strip 0 --frontier 1 --stabilize 0
python -B quiet/build_fixture.py --kit STAGE1 --project s2 --src OVERLAY --repo TYRAX_A --library QUIET/libtyra.a --out BUILD
python -B stage2runtime/run_cases.py --kit STAGE1 --repo TYRAX_A --elf BUILD/bin/t2m.elf --pack R16 --plan MATRIX.json --out RUNS --cache EMULATOR_CACHE
~~~

Both renderer paths use the same height samples, tint, normals, point lighting and one bag per visible leaf. List parcels use 111 records, strips use 75 independent records per full parcel. Preparation applies the frozen lighting function per output record. The compact format makes list and strip DVD size equal. Each slot contains a 1,156-byte ingress grid retained for the lifetime of that variant. Final position and colour streams reserve their actual pattern record counts rounded up in 32-record units in a shared 3 MiB arena. Application transfer buffers occupy 2 × 64 KiB. There are 64 stream slots. The complete grid of 1,024 leaf-cell owners consumes 2,048 bytes. One byte per catalog node stores its committed edge mask. The source and rebuild receipts identify all static storage in a given executable.

A topology change probes the border of the proposed quartet. A split can require a coarser prerequisite before the original parent becomes eligible. The proposed change stages at most four incoming leaves and eight changing perimeter leaves. A merge rejects a neighbor more than one level finer than the prospective parent. Only the finer leaf changes its edge indices. Pending leases hold both old and new mask variants independently. The final change checks the latest offer epoch/revision, generation, readiness and actual visible geometry cost. It then exchanges the quartet and changed variants in one call before submission. The previous buffers remain protected for two successful end-frame epochs after their last draw. Addresses and renderer stamps only change at binding/reuse. The complete logical cut persists through admission failure, cancellation, delayed pages and retry. A camera turn may initially expose more work than a cap. The planner can coarsen it safely over subsequent frames.

The selector descends from the resident root, tracks the desired frontier and exposes actual per-variant costs. The baseline uses Q4 prediction and retargeting. The optional persistent mode continues a pending split while the parent remains desired for subdivision, in the same cut revision and within the geometry budget. This is a bounded one-transaction policy. The two optical buffers allow one physical read at a time. The frame polls for completed reads even when the current request changes. Root startup I/O can wait. Ordinary preparation only polls and yields with a 500 µs soft budget.

The 11 legacy QTEST fields retain their original meanings. Four optional integer fields follow them.

| Field | Matrix key | Values |
|---|---|---|
| 12 | strip | 0 list, 1 strip |
| 13 | stabilize | 0 Q4 retargeting, 1 preserve an admissible pending split |
| 14 | frontier | Minimum depth 0, 1 or 2. Synchronously establish that frontier at boot |
| 15 | fixedCut | 0 stream, 1 freeze the chosen frontier, 2 through 17 split the root and additionally split first-level children using the four bits of value minus 2, 18 through 37 freeze after value minus 18 breadth-first splits |

The regular host can produce R8 for quality comparison. This EE overlay has R16-specific storage and templates. Radius profiles add 3 (256 m) and 4 (384 m) to the stage one exposure modes. Profile 9 uses the same ELF, camera, fixed buffers and game logic with terrain disabled.

The 236-byte light row keeps compatibility with the archived decoders. In this experiment clock_stride1 records actual surface triangles, clock_stride2 estimates full/tail parcels using the repeatable bag boundary and q_records counts actual emitted records including strip padding. The packet estimate precedes native clipping and refinement. Each rich frame retains the five node masks at their original offsets. Published masks, variant IDs and per-allocation generations accompany the event stream. Types 1 and 4 encode parent × 16 + edgeMask in detail. Type 10 seeds the initial cut. Type 8 traces a successful optical start, type 9 traces observed completion, and type 11 binds the initiating slot to the read sequence. The event tuple for optical starts and completions is frame, type, sequence, COP0 tick, logical block address, sector count (zero on completion error). First read at boot precedes trace allocation. A residual in-flight read can remain at the end of a capture.

Compile test_topology.cpp with C++17 and the generated overlay include directory. It checks every leaf-cell owner, all side masks and level differences under deterministic random splits, merges and cancellations. audit_stream.py verifies actual guest masks, transitions and per-frame submitted triangles, records, and estimated parcels from a rich run against the shared generated template table.

The matrix builder caches the host ISO writer by compiler and source content and verifies every output extent using the original disc builder. eof_checks.py exchanges the physical extents of two complete grids so that booting the normal four-child frontier must read the last page. It also checks the guest rejection paths for bad CRC, catalog magic and a shortened final sector. summarize_runs.py decodes the captured cost and timing distributions for every completed run.

Compile test_leases.cpp with the generated overlay include path to exercise the production transaction and selector against a bounded test store. It checks delayed work, a partial slot refusal, incorrect generation and edge mask, a stale selector epoch and revision, and eventual publication of a complete group. The buffer retirement guarantee and its dependency on the renderer's single-pending-frame protocol are described in lifetime.md.

Rich audits reconstruct the group of all new leaves and all neighbors that change their mask in each atomic publication. They measure its common reservation through readiness of the last variant and explicitly account for reused ready variants. The host collector retains raw guest rows and compressed trace buffers, emulator and game settings, command logs, and per-run hashes. To regenerate the pilot report after running summarize_runs.py for each directory, run report_runs.py RUNTIME and collect_evidence.py RUNTIME DELIVERY.

