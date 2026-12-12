# H2 stage 16 · Settlements in flight

This experiment builds on the verified optical baseline in [RESUME.md](RESUME.md). The input art and captured game images stay with the owner. The supplied Fantasy set has 25 metre-scale families with a common floor at local Y = 0, three separately authored meshes each and one opaque 256 × 256 atlas. Some overhangs shift the centre of the bounds. Keep the original shared pivot across levels. The 25 families sum to 3,960 / 1,935 / 478 triangles. The GLB and OBJ checks cover every ordered triangle corner including UVs, winding, node transform, embedded texture and material. There are 244 different palette indices. Reversing the GS palette permutation reproduces every colour in the stage 15 RGBA32 village atlas.

## Incremental allowance fixed before rendering trials

Reserve at most **256 KiB extra for the complete minimum EE process** over 6,340,608 bytes, giving a test ceiling of 6,602,752 bytes. Require **zero extra GS allocation** above 2,998,272 bytes. Preserve the 4,499,327-byte terrain limit and account for its shared reserve once. The starting terrain charge is 4,184,813 bytes. These limits apply to play. Diagnostic arrays for offline evidence are outside the shipping builds. The extra EE allowance consumes 1.25% of a 20 MiB net game budget and leaves the separate 8 MiB reserve untouched.

The estimate uses about 120 KiB of indexed local meshes with shared UVs, up to 32 KiB of placement and selection data, and up to 240 KiB of extra position and texture streams plus their submission records. The old model and placement data release over 18 KiB. Replacing only the village atlas with 64 KiB of indices and 1 KiB of CLUT frees 191 KiB of raw texture space. The balance covers code, alignment and allocation peaks. Check actual EE high water and the GS allocator independently. A smaller peak is preferable.

## Design starting point

The TyraX template selects a model by camera distance to its box. The standard instance path reuses immutable streams for each model and material. Retaining all three tiers as expanded position/UV streams alone would cost 611,808 bytes. The H2 scene already has a batched StaPip path using the same atlas for all families, precise VU clipping, depth and the game's deferred queue and fence. Start with that path, indexed local coordinates, offline foundations and a bounded transient stream. Compare against identical views with buildings disabled and against stage 15. The terrain, actor and optical page format are controls.

Use the Windows environment in the recovery guide. Set `H16_BASE` to the completed gate directory, `H9_MEDIA` to its `kit/media`, `H16_MODELS` to the private Fantasy directory, and choose a fresh work directory. Run `py -3.14 -B assets16.py` for the asset audit and palette test.

## Initial settlement trials

`world16.py` verifies every decoded position and material coordinate before writing the scene. The library stores shared local points, packed 10/6-bit corner indices, a two-level UV table and explicit settlement plans. It preserves the player bytes and the original actor animation loop. The permanent floor for each building is sampled from the 2 m master and its coarser grids. The scene uses hierarchical bounds for view rejection and the distance to the joint AABB for selection. A previous frame can be reused only when its site, representation and offset agree. Changed streams are written after the previous submission has retired. The validation build recomputes each hit and checks every component. The separate capture band never aliases a terrain buffer.

Run the following serially against the verified disc. The trial build accepts a diagnostic hundreds digit on policy 10. Values 1 to 3 isolate one market in LOD0 through LOD2, 4 and 5 test leaner and richer thresholds, 6 forces expansion, 7 disables hysteresis, 8 limits the range to 170 m and 9 extends it to 2,100 m. Parts 1 keeps only the dragon with terrain. Parts 3 enables the complete scene. The sidecar records the visible candidates, submissions, tiers, triangles and changes. It is flushed after the last flip.

~~~powershell
py -3.14 -B world16.py
py -3.14 -B build16.py screen:bx15:trial
py -3.14 -B lab16.py screen:market-s_10_1_1:market-s_110_1_3:market-s_210_1_3:market-s_310_1_3
~~~

The first three safe GS captures showed the indexed atlas on the hillside, at the market and from 96 m in flight. They reached 2,802,688 B of allocated GS memory. They are visual diagnostics only. Timings use separate runs without readback.
