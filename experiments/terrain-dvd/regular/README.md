# Regular patch geometry

QDV2 keeps the 32-byte little-endian catalog header and 80-byte breadth-first node entries of QDV1. The magic is QDV2, header version and node format version are 2. Child ID is 4p + 1 + xBit + 2zBit. The 513-square FP32 source grid, global origin and 10–01 cell diagonal are inherited from native A. R16 uses 16 × 16 quads and R8 uses 8 × 8. Their complete trees contain 1,365 and 5,461 nodes respectively.

One physical payload per node contains (N + 1)² FP32 heights in row-major Z then X order. World X/Z are exact integer coordinates from the dyadic box. Node starts are aligned to 16 B and the single geometry file is padded to 2,048 B sectors. CRC covers exactly the meaningful bytes. The base layout is breadth-first Morton within depth. The alternate layout emits the root followed by a depth-first traversal of parents which emits each child quartet contiguously. Node IDs and geometry remain identical. A leaf cell on this map is 2 m. The decoder uses no OBJ, QEM or per-node triangulation.

The old records and expanded fields in the entry hold the maximum unstitched **list** size. The selected mask and representation select the actual surface triangles, record count, expanded bytes and VU package count at runtime. Geometry is identical on disc for the list and strip A/B. The compiled pattern table is shared among nodes. Linker sections for the selected binary determine its EE cost.

## Boundaries and strips

Mask bits W/E/N/S have values 1/2/4/8, with N at the low-Z edge. A finer node facing a coarser one drops odd border vertices. Only an affected 2 × 2 block is retriangulated as a fan about its original centre, making every masked-side combination well defined at corners. All other triangles retain the 10–01 diagonal. Vertices are unchanged bit-for-bit. The runtime must derive masks from the actual complete balanced cut and publish replaced neighboring variants in the same transaction. The common draw AABB is the union across variants, computed from the actual unmasked stream. A masked variant can have a smaller bound when it omits an extreme edge vertex. The traversal AABB separately includes every dense source vertex under the node.

The shared header contains fixed list and strip index patterns. Strip chains use oriented-edge adjacency, two-vertex degenerate joins, parity adjustment, fixed 75-record VU boundaries and a final tail padded to a multiple of three. Each run restarts independently. The offline decoder verifies the multiset of nondegenerate **oriented** triangles and then emits the reference list in exactly decoded order, including its provoking vertex. GPU coverage/colour across clipping paths still requires independent framebuffer checks. Capacity for a mask and representation uses its actual records × 32 B before allocator rounding.

## Error and checks

All possible projected edges of these patterns lie along an axis or a diagonal of slope ±1. Their intersections with the fine source triangulation occur at source lattice vertices or opposing diagonal crossings at fine-cell centres. The vertical difference is affine on every polygon of this common refinement. Evaluating all lattice vertices and all fine-cell centres therefore gives the exact maximum vertical difference for these two piecewise-linear surfaces, up to FP arithmetic. This result pertains to the emitted grid family. The RMS/P95 populations are all dense lattice vertices under a node; the upper-decile statistic counts those at or above the local 90th height percentile. The nodal CSV records masked maxima for spatially possible parent-side interfaces. The catalog priority conservatively includes all world-interior side masks and propagates maxima upward with outward FP32 rounding.

Use Python 3.11+, NumPy and Pillow. Starting in this directory, generate the header and run the following for N=16 and 8. SOURCE is the original Stage 1 terrain-main.heights.

~~~text
python -B patterns.py regular_patterns.hpp
python -B pack_regular.py SOURCE OUTPUT/R16 --n 16
python -B validate.py OUTPUT/R16 SOURCE
python -B test_cuts.py OUTPUT/R16
python -B snap_control.py OUTPUT/R16 SOURCE
python -B relayout.py OUTPUT/R16 OUTPUT/R16-G1
~~~

The packed validator checks counts, EOF, overflow, CRC, padding, extents, bounds, all source values, corners and every same-level and adjacent-depth interface. Its directed interior-edge cancellation plus positive winding and exact rectangle area proves the projected coverage for each mask. The 16 pattern checks include every combination, even masks that cannot occur for a particular quadrant. The independent leaf-cell ownership oracle exercises all 17 two-level cuts about the steep-source region and seeded split/merge sequences. Its bounded H planner accounts for the complete cut, root, incoming masks/geometry and outgoing slots during each proposed closure. It simulates immediately available data and measures an optimistic static cut. Actual EE publication history is measured separately.

The analytical tools reuse Stage 1's native reconstruction and calibrated 448² rasterizer. Set BUNDLE to the expanded Stage 1 package, HELPERS to the compiled Stage 1 raster and route-pose helpers, EMBEDDED to the FP32 table verified from native A, and PACKS to OUTPUT. The effective C0 near-plane threshold is derived from the stock signed clip margin. Uniform scaling on all three camera axes preserves the projection while adjusting the raw rasterizer's near cutoff.

~~~text
python -B compare.py BUNDLE HELPERS EMBEDDED PACKS OUTPUT/views
python -B guest_depth.py BUNDLE HELPERS EMBEDDED PACKS/R16 RUN/guest OUTPUT/actual --representation strip --route 1
~~~

The second command requires a rich EE mask trace and its matching run receipt and frames CSV. Pass --radius 512 for the radius exposure and --radius 0 for whole map. Route 0 selects the five central native captures. The audit derives the actual edge masks from the published cut and verifies its balance, every submitted node and all emitted record counts. It reports shared radial depth, missing and additional sky/terrain pixels, skyline and visible nearest-hit distances. Images from this analytical comparison are not GS readbacks.

Use the directory name geometry-views under PACKS for the static comparison, then run summary.py PACKS to create the flat CSV. snap_control.py measures half-height interpolation residuals over every dyadically eligible edge, including a steep parent and four children for all sixteen analytic mask comparisons. stage_evidence.py PACKS SMALL_OUTPUT copies receipts and representative images with a SHA-256 inventory. The source and catalog regenerate both binary payloads.

q4_match.py BUNDLE HELPERS EMBEDDED Q4_PACK OUTPUT_JSON rerenders the frozen QDV1 disk triangles against the same source, cameras and C0 projection. guest_depth.py adds per-hit distance histograms, actual areas and pre/post-culling comparisons when a radius is supplied. Include --host-plan 15000 to render the immediately available bounded static cut at the same camera and radius. Include --survey 20 or --survey 40 for the turning/altitude fixture, whose host camera reconstruction lives in stage2study/deadlines.py. guest_summary.py ACTUAL_OUTPUT collects the per-run measurements into samples.csv. The continuous central comparison uses archived moving frame 1092 in addition to frames 1088/1096/1104/1696. The mismatched historical held camera at 1690 is compared separately against dense source at the actual route pose.

guest_pop.py BUNDLE HELPERS PACK RUN/guest OUTPUT reads every split published at consecutive identical replay cameras. It records both actual draw sets and their depth/sky deltas, and saves the before/after/difference image for the pair with the most shared pixels changing by over 0.1 m.

The coarse-frontier report counts the retained fallback root in pinned descriptors, meaningful stream bytes and rounded arena allocation. It reports the displayed frontier's stream bytes separately.

Run variant_stats.py PACK SOURCE to compute RMS, P95 and upper-decile ridge maximum on the dense sample lattice for every physically legal mask of every packed node. Each result includes the exact surface maximum from the fine-triangle overlay. The script cross-checks the unmasked distributions against the packer's independent aggregated results.

horizon_report.py ACTUAL_OUTPUT summarizes four radius profiles and both altitude surveys when the final-radius-* and final-survey-* reports are present. It distinguishes distances across individual pixels from medians across the frozen camera samples.

native_images.py BUNDLE HISTORICAL_STAGE3 OUTPUT verifies the historical native A camera, pool and geometry records, compares the full central PNG pixels with the original raw guest TGA, and stages the existing static/route captures with provenance.

gs_coverage.py BUNDLE HELPERS PACK VISUAL OUTPUT independently renders the disk triangles, verified published/submitted mask receipts and the source scene's depth-writing sky dome at actual GS poses. It compares terrain-only and complete-scene silhouettes, near-plane sensitivity, 2-pixel interiors and enclosed sky in the frozen controls. scene_horizon.py BUNDLE HELPERS PACK ACTUAL VISUAL/results/flight OUTPUT applies the same sky-depth test to actual cuts and compares the ground classification of the dynamic RGB readbacks. Re-run horizon_report.py after the full scene report is written.
