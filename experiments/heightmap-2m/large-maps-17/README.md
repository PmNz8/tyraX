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
