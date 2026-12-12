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

The first mixed draw used a new vertex address at every transition between textured and plain triangles. PCSX2 reported a guest bad allocation on both the street and the 40 m/s brief run. The bounds cache keys include the vertex pointer. Fixing submission addresses to the C16b bank offsets and filling only unused texture coordinates in mixed batches removed the failure. No synchronization was removed. The fully untextured control reached 8.033 ms at 40 m/s but lost the soil detail. The fixed-address two-level version reached 8.625 ms with the scalar blend, 8.354 ms with VU0. Retain the 35.30 ms tail of the latter run. Mips removed a visible noise boundary at altitude. The independent-tile pilot still changes UV scale with terrain LOD, most apparent on steep rock. These are screening results, not release claims.

[Light checks](lightproof17.py) use direct master rays, an independent maximum scan for the whole grid and a denser sky integral. Optical GS captures of the actual game are checked separately.
