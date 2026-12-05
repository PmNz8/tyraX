# QDV1 terrain packages

`quadtree_pack.py` converts a full, square `terrain_lod` export with one locked, upward-facing mesh per spatial region into a little-endian catalog and one sector-aligned file. This version targets the Skalna Dolina FP32 heightfield, with 513 × 513 samples at two-metre intervals from −512 to +512 m. The exporter receipt records the exact executable invocation. The provenance sidecar hashes the source, frozen heightfield, executable, export manifest, converter and both output files.

Run with Python 3.11 or newer and NumPy. The export directory contains `manifest.json` and the referenced chunk OBJs. The export receipt is JSON containing the command argument array, working directory and exit status under `command`, `cwd` and `exit`.

```sh
python quadtree_pack.py build export_E32-hf packed --source source_2m.obj --heightfield terrain-main.heights --exporter terrain_lod --revision "$REVISION" --export-receipt export_E32-hf-export.command.json
python quadtree_pack.py verify packed --heightfield terrain-main.heights
python test_quadtree_pack.py packed --heightfield terrain-main.heights --json packed/tests.json
```

Only a zero exit from the build and `"valid": true` in `validation.json` qualifies a package. A geometric rejection leaves the candidate files and a per-node failure report for diagnosis.

## Catalog and node IDs

`QINDEX.BIN` starts with exactly 32 bytes. Integers are unsigned 32-bit little-endian, and all floats are IEEE 754 binary32 little-endian.

| Byte | Field |
|---:|---|
| 0 | Four ASCII bytes `QDV1` |
| 4 | Format version, 1 |
| 8 | Header size, 32 |
| 12 | Entry size, 80 |
| 16 | Node count |
| 20 | Leaf depth, root depth zero |
| 24 | Transfer page size, 65536 bytes |
| 28 | File length of `QGEOM.BIN`, including final sector padding |

The header is immediately followed by the entries in node ID order. The root ID is zero. Child `4*id+1+q` occupies quadrant `q=(highZ<<1)|highX`. The top-level rectangle comes from the manifest, and each binary ID is assigned by matching the four recursively halved bounds. Export-normalized file names, row numbers and LOD indices are never used as spatial IDs. A complete tree is required.

| Byte in node | Type | Field |
|---:|---|---|
| 0 | 6 × f32 | Draw AABB, min X/Y/Z then max X/Y/Z |
| 24 | 6 × f32 | Traversal AABB, same component order |
| 48 | f32 | Propagated sampled world-space error, metres |
| 52 | u32 | Node ID |
| 56 | u32 | Byte offset into `QGEOM.BIN` |
| 60 | u32 | Payload length |
| 64 | u32 | StaPip triangle-list record count |
| 68 | u32 | Expanded geometry bytes for positions and colours |
| 72 | u32 | Standard IEEE CRC-32 of exactly this payload |
| 76 | u32 | Payload format version, 1 |

## Stream layout and transfer

`QGEOM.BIN` stores already ordered triangle-list records as global float X, Y, Z and W = 1. Each face contributes three consecutive records in the exporter's upward winding. The frozen renderer receives one opaque, untextured bag per submitted node. Native shade preparation supplies a separate 16-byte `Color` per record. The positions occupy 16 bytes per record as well. This profile has zero UV, index, stitch, skirt and on-disc Baked bytes. Renderer package cuts follow consecutive groups of the runtime bag's maximum record count and the final multiple-of-three tail. Capture the effective package limit from the actual StaPip configuration when comparing profiles.

The disk payloads immediately follow one another. Each triangle occupies 48 bytes and records start on 16-byte boundaries. Siblings are adjacent in Morton quadrant order within each breadth-first level. The I/O unit is a separate 64 KiB page. Read sectors from the aligned page start and dispatch each intersection to its node. Several nodes may share a read. A node may cross pages or span more than one whole page. The final read uses its actual remaining sector count, including zero padding to a 2048-byte boundary. CRC excludes that padding. The package carries no pointers, aligned allocation addresses, DMA tags or previous-session renderer versions.

Validate catalog lengths, counts, ID, version, alignment and stream multiplication before allocation. Validate `offset <= fileSize` and `size <= fileSize-offset` before reading. Decoding can consume complete 16-byte records incrementally, carrying a CRC across page boundaries. The two 64 KiB application buffers, pending/retiring stream slots, backend reservations and renderer cache are separate from the catalog's expanded stream cost.

## Surface validation

The converter rounds all positions to global FP32. Every locked sample on a boundary must already agree with the authoritative global heightfield to OBJ decimal/FP32 rounding precision. It then uses that exact FP32 height. Validation reopens both binary files and checks every payload CRC and every homogeneous position. The draw AABB is recomputed from actual records. Traversal bounds enclose the node, all final descendants and every original surface sample under the rectangle.

For each packed mesh the verifier identifies equal XYZ vertices and cancels opposite directed interior edges. Every remaining edge must belong exactly once to a complete two-metre source boundary with canonical endpoint bits. Each triangle must lie in the region and have strictly positive upward projected area. The area sum must match the rectangle. The oriented interior-edge cancellation leaves exactly one rectangular perimeter. At every ordinary interior point, the total winding is therefore one. Because all triangle signs are positive, each such point is covered once. This tests both holes and overlapping folds, including a zero-XZ-area sheet that a total-area check alone could miss. Every overlapping opposite-side pair across all allowed spatial depths and every shared corner is also compared bitwise. No 2:1 neighbor constraint is needed for this locked contract.

The selector error takes the maximum of the exporter's monotonic vertex/surface estimate plus measured FP32 conversion displacement and the absolute vertical difference at seven sample locations per final triangle. Four samples are interior and three lie at edge midpoints. The native source uses the 10-to-01 cell diagonal. The maximum is rounded outward and propagated from child to parent. This remains a sampled estimate. `mesh-costs.json` retains the separate terms per node.

`validation.json` records sectors, catalog bytes, all boundary counts, overlapping/degenerate projection failures, root/child and largest payloads, and the maximum stream bytes for simultaneous old-parent plus four-new-child transitions. The host tests read the real package in sectors across page boundaries and inject truncated ranges, corrupt payloads, bad final padding, wrong winding, a hole, overlapping triangles and a displaced corner into a small closed fixture. The runtime tests cover backend generations and DMA ownership.
