# Geomorphing imported terrain tiles on PS2

This standalone PS2 sample uses all 64 tiles of a 4096 × 4096 m Hesiod landscape. Each tile has three baked mesh levels. During the 64 m preceding the 512 m and 1024 m switches, the vertices move towards their collapse targets. Neighboring tiles retain their shared perimeter. The default free-flight mode interpolates positions and directional shading on VU1.

![PS2 emulator capture of two terrain views](../../docs/img/terrain-mesh-geomorph.png)

## Run

Build a native TyraX game once to prepare the PS2DEV toolchain and the Tyra library. From this folder, run `bash build.sh <prepared-tyra-root> <ps2dev-root>`. The first directory contains `Makefile.base` and `engine/bin/libtyra.a`. The PowerShell entry point takes `-EngineRoot`, `-Ps2dev` and `-MsysRoot`. It calls the same build. Both assets ship with the sample.

Open `bin/geomorph-full.elf` in PCSX2 with Host Filesystem enabled. Keep `terrain.bin`, `morph.bin` and the `hud/` directory beside the ELF. The left stick moves, the right stick looks, R1/L1 climb and descend, R2 boosts and Start resets the view. With a USB keyboard and mouse, use WASD and mouse look, Space to climb, E to descend, left Shift to boost and R to reset.

## Live comparison

| Action | USB keyboard | PS2 controller |
|---|---|---|
| Switch between smooth and hard LOD transitions | M | Select |
| Show or hide triangle edges on the filled mesh | V | Square |
| Show or hide the terrain counters | N | Triangle |

The default flight starts with morphing on, edges off and the counters visible at the bottom left. The two view switches work independently and keep the camera in place. Fly through the 448–512 m or 960–1024 m transition band to compare the shapes from one viewpoint.

`TRIS` is the sum of `LOD0`, `LOD1` and `LOD2` for the terrain tiles submitted in the current frame. The counts come from the selected meshes before per-package rejection and VU clipping. Enabling edges draws the same triangles with an edge texture. In the illustrated frame, 2,048 + 1,120 + 1,404 gives 4,572.

![Filled terrain with triangle edges and the per-level triangle counts at bottom left](../../docs/img/terrain-mesh-geomorph-debug.png)

## Compare the three render paths

The default is VU1 with the offline V4-32 attribute command pairs. Put `play hard`, `play ee`, or `play vu` in `bin/run.cfg` before booting. `play hard` starts with discrete LOD and enables VU1 morphing on the first toggle. `play ee` keeps interpolation on the EE. Offline mode copies a prepared pair of `REF/UNPACK` headers and patches only the two live attribute addresses; the textured debug-edge programs continue to use the SDK writer. For repeatable timings, `perf hard 3`, `perf ee 3` and `perf vu 3` run the ridge flight, diagonal crossing and high overview with their original render paths. The game writes its measurements beside the ELF. The original measurements used PCSX2 2.8.2. [Frame times](results/times.csv) · [EE memory](results/memory.csv) · [VU1 stream layout](VU1.md)

## Post-benchmark PR3 acceptance

The default VU1 fill path now uses the compile-time offline V4-32 command
table. It contains entries for package sizes 0..256, patches only the two
live source addresses, and is guarded by the current `VU1_STAPIP_VERT_DATA_ADDR`
ABI. The textured debug-edge programs intentionally keep the SDK command
writer. The A/B evidence and reproduction runner are in
[`examples/terrain-benchmark/post-integration/mesh`](../terrain-benchmark/post-integration/mesh/README.md).

On the frozen five-segment route, three PCSX2 Software GS boots measured a
repeat guest-period mean of 2.10031 ms for the SDK path and 2.10552 ms for the
offline path. Repeat P95 was 2.72823 ms and 2.72801 ms respectively. Selection
matched on all 1,974 compared rows, and all 32 paired 448x448 captures were
pixel-identical. DMA footprint was identical (VIF1 chain-RAM P95 472,320 B;
FIFO P95 465,952 B; zero invalid chains). These are emulator results and are
reported as correctness/parity evidence, not a hardware performance claim.

## Asset contract

The three levels contain 32,768, 14,336 and 4,992 triangles across the map. The two optional transition maps take 262,920 additional bytes on disk. The baker checked 192 baked tile levels and all 112 shared borders. It also found 50 and 234 intermediate triangles respectively that invert in the XZ projection. Test other landscapes before reusing this collapse mapping. [Bake report](authoring/bake-report.json)

The original OBJ tiles are included. From this folder, run `python authoring/create_tiles.py /path/to/terrain-tiles --editor /path/to/tyrax-editor` to recreate an editable TyraX project with model LOD enabled at 512 m. Opening this project shows all 64 source meshes. Run `node authoring/bake.cjs /path/to/terrain-tiles /path/to/output` to rebuild the two morph assets. The standalone sample reads those assets and reuses Tyra's opaque color slots for packed position and luminance. `node authoring/prepare-vu.cjs <tyrax-editor>` regenerates the VU sources when changing the pipeline ABI. TyraX's built-in heightmap geomipmapping is described in the [terrain LOD guide](../../docs/terrain-lod.md).
