# H2 stage 17 · Lighting and materials for the 32 km world

This experiment starts from the optical C16b release on [PR 24](https://github.com/PmNz8/tyraX/pull/24). It leaves the editor, engine, user models and original terrain inputs intact. The small public records in this directory identify private local inputs. No BIOS, art, captured game frames or disc images are distributed here.

## Starting point and budgets

[Baseline evidence](results/gate17.json) and the [clean recovery recipe](RESUME.md) cover the Git tree, measured revision, generated source, 75 meshes, scene, placement, toolchain, map, DVD, controller and two flights. At 20 and 40 m/s the independent C16b flights averaged 7.073 and 7.757 ms. Both reached 790.8 m, with 35 building LOD switches on each flight. The standalone DVD completed 29,300 steps, including walking, flight and the turn near the map boundary. It observed 127 distinct in-flight page identifiers. These are nominal-clock PCSX2 results.

The primary target is a legible ground surface at walking height and mountain-scale relief at altitude. Keep 32,768 m square, 2 m finest sampling, a 4,096 m horizon, 7,168 triangles, 192 nodes, 51 slots, per-frame M1 and the existing motion, camera, contact and building LOD policy. Keep all synchronization and include rare waits. A late update means service exceeds 1001/60 ms. Missed presentation periods are counted separately from update time. The 10 ms terrain target already has violations in the northwest.

The following incremental design limits were set **before building or ranking variants**.

| Resource | Incremental design goal | Basis |
| --- | ---: | --- |
| Visible service | At most +0.70 ms mean and +1.10 ms P99 on paired representative routes, report stress tails separately | About one tenth of the control mean. C16b short terrain P99 reaches 8.95 ms. Check the absolute terrain target independently. |
| EE, minimal full build | 1,048,576 bytes | Covers a 344,064-byte worst-case colour stream, about 216 kB of paged indices, active grid data and authoring lookup tables. Leaves more than 12 MiB before 20 MiB net, separate from the 8 MiB project reserve. |
| GS | 131,072 bytes | Allows a 256-square indexed detail texture, CLUT and alignment. Retain at least 1 MiB free. |
| DVD | 134,217,728 bytes | One aligned nine-sector record per height page adds 128,617,472 bytes to the old packed stream. No extra material seek per page. |

Charge new allocations to this feature once, including code, data and transient buffers. Keep the existing shared terrain ceiling of 4,499,327 bytes. Report absolute high-water marks and separate startup, relocation, ordinary travel and geometry pressure.

## Survey

TyraX's [terrain painting](../../../docs/terrain-painting.md) uses layered splats and stochastic supertiles. Painted layers require additional passes. Its [AO tool](../../../docs/ambient-occlusion.md) uses a directional horizon scan and a scene-scale map. A single 256-square map would space texels 128 m apart here. The H2 renderer already supplies texture coordinates, a clipping path, a colour stream and shared page residency. A baked composite can preserve filtering across tile borders without multiplying full-scene draws.

[Twenty-four sun probes](results/sunSurvey.json) used a 16 m reconnaissance grid. The +Z direction gives a useful spread of lit and shaded ridges around the starting settlements. The alternative diagonals frequently leave the opening plane almost entirely lit or the surrounding slopes too dark. The final shadow calculation must use the master grid.

[Page statistics](results/entropy.json) check all 87,376 pages against the master. Each row of the quantile matrix corresponds to P50, P90, P99 or maximum. Columns give the number of different upper bytes, transitions in the row-major upper-byte stream, and exceptions outside the four or two most common bytes. The worst page has 637 transitions. This leaves enough room to preserve every FP32 height bit while adding a material/light index for every sample. Reproduce both surveys with `survey17.py` in the documented environment.

## Full-world pilot

[Settings](bake.json) fix the seed, sun, sky and worker count. See [bake17.py](bake17.py) for the deterministic offline driver. The first run uses `sun author pack-full`. The three independent controls use `albedo pack-albedo local pack-local sunlit pack-sun`. Keep the working volumes separate from the C16b source. The direct component uses a line-of-sight maximum out to the map edge at every 2 m sample. The diffuse sky loses energy to a sampled upper hemisphere. Only the sky term receives AO. Grass, scree, loam, granite, snow and the wear around the anchored sites come from the original synthesis in [land17.cpp](land17.cpp). No purchased textures or borrowed landscape images are needed.

[Page records](index17.cpp) preserve all height bits. A nine-sector record carries the bottom 24 bits of each height, a palette index, an upper-byte run stream and a per-patch material class. A read validates the record before installing both streams in the same slot. The 129-square permanent root travels in the ELF. The surface interpolates the 256-colour lookup across the existing anti-diagonals and transition edges. An indexed detail sheet uses the standard Tyra static pipeline and the terrain's own Gouraud colour bags. Dragon and village bags keep separate colours.

The first nominal 40 m/s screen averaged 8.944 ms with global detail against 7.789 ms for the paired control. Fine projected noise was visible from the air. This exceeds the incremental target. The pilot is a reference for further screening only. [build17.py](build17.py) accepts `name:parent:mode:sheet:haze:near`, where -1 uses global UVs and 0 isolates the coloured mesh. [run17.py](run17.py) accepts `disc:arm:route[:route...]` with the original stage 16 route labels. Framebuffer transfers run separately from timed comparisons.

## Projected detail and filtering trials

Use the stage 16 source overlay builder with the additional trailing fields `near:vector:mip:tours`. A positive near value is the last terrain cell exponent carrying sub-cell texture. Vector mode uses [VU0 arithmetic](morph17.inc) for colours while the height path remains the original residual morph. Independent quadrant flags propagate colour changes even on the large flat parts of H2. The mip parameter is the magnitude of the negative GS K bias in sixteenths. Zero selects ordinary bilinear sampling. The [link hook](mip17.hpp) sets terrain TEX1 only for the existing indexed texture. Reduced images occupy three bands of one additional GS allocation. The stage 16 library and its VU1 programs are unchanged. The tours option only adds [repeatable regional cameras](routes17.json) to CX. `control` as the bake mode of a tour build retains the old renderer and original media.

The first mixed draw used a new vertex address at every transition between textured and plain triangles. PCSX2 reported a guest bad allocation on both the street and the 40 m/s brief run. The bounds cache keys include the vertex pointer. Fixing submission addresses to the C16b bank offsets and filling only unused texture coordinates in mixed batches removed the failure. No synchronization was removed. The fully untextured control reached 8.033 ms at 40 m/s but lost the soil detail. The fixed-address two-level version reached 8.625 ms with the scalar blend, 8.354 ms with VU0. Retain the 35.30 ms tail of the latter run. Mips removed a visible noise boundary at altitude. The independent-tile pilot still changes UV scale with terrain LOD, most apparent on steep rock. These figures describe the initial screen.

[Light checks](lightproof17.py) use direct master rays, an independent maximum scan for the whole grid and a denser sky integral. Optical GS captures of the actual game are checked separately.

## Selection after short screens

[Service and memory](results/pilots.csv) cover the timed screens, including the long tails. [Independent pixel comparisons](results/reuse.json) cover the changes to buffer reuse. These trials predate the final run directory. The old paging and UV pilots can be inspected at 2d1af3e4 and 89129024. The early unbounded-pointer trials terminated with a guest allocation failure and have no usable timing sample.

The selected version uses a single 16 m material grid under all three detail levels (2, 4 and 8 m steps). For each 16 m cell the stored class chooses one of four 128-square patterns. A world-space hash chooses its rotation. The four classes use a common reflected border profile and neutral corners. At 2 m and 4 m steps the lattice samples the same projection as at 8 m. A neutral last mip suppresses high-frequency energy in the distance. The coarser terrain carries only the coloured mesh. The fern sheet at K = -4.625 retains visible grit in a street and softens distant detail earlier than -4.9375. The foil with no fine texture remains available for measurement. The authored colour uses world-space height in the rock veins. Projected grain still has horizontal UVs.

[Page version 0x1702](page17.inc) carries 16, 64 or 256 bytes of two-bit classes on the three finest levels. It checks both the authored and recovered words. [Full audit](audit17.py) independently decodes every page, checks both payloads and compares all heights to the master. The offline output contains no platform-specific RGB conversions. The same quantized palette and half-phase interpolation are used across page boundaries. [Colour witnesses](shadeproof17.py) compare the actual surviving vertices, UVs and edge colours with a separate host evaluator. The diagnostic version also checks immutability through the frame fence.

Moving a surviving old span to a lower offset before rebuilding its neighbours preserved 75 of 75 outputs byte for byte. [Per-bag bounds](bounds17.hpp) avoid retaining several obsolete counts and both VU layouts for these mutable pointers. The harness links this one extra function via the same pinned-library mechanism as filtering. It delegates the bounds calculation itself to the original library. All other pointers use the original cache. Under pressure with the whole scene this reduced peak heap from 964,020 to 762,548 bytes. Pinning only package width gave 857,780 bytes and more send time. Of 68 GS comparisons for the bounds change, two loading images differed at steps 24 and 36 during DVD preparation. All subsequent frames matched. Initial neutral texture draws during the loading panel also removed a repeatable first-program stall at step 235 on the dense route. All existing fences remain active.

A [33,025-byte field](flight17.py) adds approximate exposure for the rider. It uses 128 m probes of the height above terrain needed to reach direct light, plus a few partial exposure codes. [Bilinear lookup](flight17.inc) uses the rider's XZ and height above the ground. It is an approximation independent of terrain shading. Buildings retain their own materials, geometry and anchors. There is no geometric self-shadow, time of day or building shadow pass.

[Release jobs](release17.py) lock the choice before extended tests. In the clean bake directory run the full bake steps above, then `flight17.py`, `audit17.py full albedo local sun` and `lightproof17.py`. Use `release17.py` in a fresh work directory. Its first two products are the ordinary DVD program and the instrumented build. Its separate controls remove local illumination, mountain shadow, sky loss or fine detail with the same camera. [Disc replay](disc17.py) boots the minimal release and exercises normal PAD input. The pressure and colour probes and the extra optical checksum pass never contribute to service distributions.

## Refinements before completing qualification

The first choice, [C17a](results/release-a.json), reproduced in a fresh portable directory, including 17 programs, 706 generated units, 25 files of authored data, three host tools and four optical images. Its first 292 jobs exposed a high-contrast problem. Stop that run before the proof, memory, ablation and movie groups. Retain the measurements and restart the qualification with one revised candidate. The [screening record](results/selection17.json) contains the trade-offs below.

* A refinement omitted by the 7,168-triangle limit could return at full geometric phase. The old colour went from a parent interpolation to native detail immediately. First try an independent 4-step delay and a 16-step colour recovery. It removes the repeated pop near X 413.53, Z 536.77, but misses the first loss at X 665.97, Z 1082.90.
* The [selected curve](frontier17.inc) also limits the initial colour phase of new grids for five steps after a frame within 256 triangles of capacity. While clipping the cover, reduce the weight of the last few requests by two units per update. It leaves the priority, cap, contact and height phases intact. The four exterior edges use the lesser colour phase. An unconstrained stationary cut converges to the same native samples. This is a temporary reduction of colour contrast under load. It cannot smooth a sudden removal of many levels.
* The host sweep at 40 and 20 m/s measured 123 and 227 differences exceeding eight luma codes in the NW pressure windows. The selected curve reduced them to four and six. Both pairs of numbers use identical observation windows. Holding longer gave two and six but altered more of the view. Across 498 aligned PCSX2 captures using the original detail, peak variation at the nine nearby LOD switches dropped from 18.82 to 1.91 codes. The five further switches reached 0.67 after a peak of 16.06. A 20.117 ms terrain update with 12.493 ms in FINISH remains in the selected-curve screen.
* A first overflow packed the terrain twice. [Reuse completed spans](retry17.py) in its second attempt only if the key, mask, seam, fan and buffer conditions agree. These bytes were generated for the current update and have not yet been submitted. At 16 onsets the mean full service fell from 13.455 to 12.087 ms. The two versions produced identical RGBA in 500 matched exposures including six onsets. The 10 ms terrain target remains a separate requirement.
* Close to the ground an attenuated strip could identify a cell boundary. The original, moss and heath sheets gave 0.409, 0.762 and 0.879 for the ratio of GS detail RMS at a border to the interior in the walking test. [Heath](grain17.py) uses a common symmetric border and even CLUT codes at each mip. Each class keeps its own tints in the odd slots. Every corresponding edge texel at each mip has identical RGB, including rotations. This statement concerns the texture data. Projection, filtering and the underlying mesh still affect the final pixels. The architecture, sizes and one-pass submission remain unchanged.

C17b combines heath, the brief curve and overflow reuse. Separate proof captures and [pixel IDs](visibility17.py) have no bearing on the timing distributions. The ID control disables the atmospheric mix to preserve its code words. Independent production frames retain normal atmospheric colour.

## Check the regression at capacity

We stopped the C17b qualification after 422 of the 568 jobs. Two NW terrain routes repeatedly went over 10 ms in additional positions. The costs were concentrated in the construction of the capped surface. At many of these positions even unchanged triangles moved to **higher** offsets in the output stream. C17b could reuse triangles at the old or lower offsets. Counting only the unchanged positions is an upper bound because incident colour, topology or the underlying bank may change.

[Four optical trials](results/transfers17.json) use a recompiled C17b control with verified program and DVD digests. The two terrain routes have 10,476 matching steps in total. The first attempt deferred changed spans, copying survivors toward the end in reverse order after completing the moves toward the start. The next limited the extra path to growing prefixes. In the third we restored inlining of the small EE helpers that had become out-of-line calls. The last retained the visibility, neighbourhood and interval inputs from the prefix pass to avoid a second recursion.

| NW terrain trial | Over 10 ms | P99, ms | PLAY loaded bytes |
|---|---:|---:|---:|
| C17b | 300 | 10.592 | 6,620,172 |
| Two directions | 326 | 10.701 | 6,642,124 |
| Growing cuts | 307 | 10.653 | 6,645,964 |
| Inlined | 238 | 10.435 | 6,653,388 |
| Retained inputs | 168 | 10.322 | 6,661,132 |

Every alternative reproduced all pixels in 498 matched GS frames including 329 under sustained pressure. Independent rebuilds of the 922 emitted grids per variant checked 6,320,961 triangles, with a peak height discrepancy of 0.0000611 m or less. These are small targeted screens. The memory column excludes the heap and reserved stack, which need a separate measurement in the chosen release. Keep all FINISH waits, including the NW40 terrain sample over 49 ms. The repeated terrain limit is still an open constraint.

The next measured candidate, C17c, uses the retained prefix inputs. The change is confined to the indexed emission path for the existing terrain cap. Both normal and validation executables, including the colour controls, use this path. The earlier [C17b receipt](results/release-b.json) remains available for the independent [transfer probes](RESUME.md). Build the complete set with `release17.py` and use the subsequent manifest commit for clean verification.
