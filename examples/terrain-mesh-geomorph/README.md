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

The default is VU1. Put `play hard`, `play ee`, or `play vu` in `bin/run.cfg` before booting. `play hard` starts with discrete LOD and enables VU1 morphing on the first toggle. `play ee` keeps interpolation on the EE. For repeatable timings, `perf hard 3`, `perf ee 3` and `perf vu 3` run the ridge flight, diagonal crossing and high overview with their original render paths. The benchmark and reference-capture modes omit the HUD and edge material. The game writes its measurements beside the ELF. The original measurements used PCSX2 2.8.2. [Frame times](results/times.csv) · [EE memory](results/memory.csv) · [VU1 stream layout](VU1.md)

## Asset contract

The three levels contain 32,768, 14,336 and 4,992 triangles across the map. The two optional transition maps take 262,920 additional bytes on disk. The baker checked 192 baked tile levels and all 112 shared borders. It also found 50 and 234 intermediate triangles respectively that invert in the XZ projection. Test other landscapes before reusing this collapse mapping. [Bake report](authoring/bake-report.json)

The original OBJ tiles are included. From this folder, run `python authoring/create_tiles.py /path/to/terrain-tiles --editor /path/to/tyrax-editor` to recreate an editable TyraX project with model LOD enabled at 512 m. Opening this project shows all 64 source meshes. Run `node authoring/bake.cjs /path/to/terrain-tiles /path/to/output` to rebuild the two morph assets. The standalone sample reads those assets and reuses Tyra's opaque color slots for packed position and luminance. `node authoring/prepare-vu.cjs <tyrax-editor>` regenerates the VU sources when changing the pipeline ABI. TyraX's built-in heightmap geomipmapping is described in the [terrain LOD guide](../../docs/terrain-lod.md).
