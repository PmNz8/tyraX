# Geomorphing imported terrain tiles on PS2

This standalone PS2 sample uses all 64 tiles of a 4096 × 4096 m Hesiod landscape. Each tile has three baked mesh levels. During the 64 m preceding the 512 m and 1024 m switches, the vertices move towards their collapse targets. Neighboring tiles retain their shared perimeter. The default free-flight mode interpolates positions and directional shading on VU1.

![PS2 emulator capture of two terrain views](../../docs/img/terrain-mesh-geomorph.png)

## Run

Build a native TyraX game once to prepare the PS2DEV toolchain and the Tyra library. From this folder, run `bash build.sh <prepared-tyra-root> <ps2dev-root>`. The first directory contains `Makefile.base` and `engine/bin/libtyra.a`. The PowerShell entry point takes `-EngineRoot`, `-Ps2dev` and `-MsysRoot`. It calls the same build. Both assets ship with the sample.

Open `bin/geomorph-full.elf` in PCSX2 with Host Filesystem enabled. Keep `terrain.bin` and `morph.bin` beside the ELF. The left stick moves, the right stick looks, R1/L1 climb and descend, R2 boosts, Select toggles smooth transitions and Start resets the view. USB keyboard and mouse controls include WASD, mouse look, Space to climb, Q to descend and M to toggle the effect.

## Compare the three render paths

The default is VU1. Put `play hard`, `play ee`, or `play vu` in `bin/run.cfg` before booting to choose discrete LOD, interpolation on EE, or interpolation on VU1. `perf vu 3` runs the deterministic ridge flight, diagonal crossing and high overview. The game writes its measurements beside the ELF. The original measurements used PCSX2 2.8.2. [Frame times](results/times.csv) · [EE memory](results/memory.csv) · [VU1 stream layout](VU1.md)

## Asset contract

The three levels contain 32,768, 14,336 and 4,992 triangles across the map. The two optional transition maps take 262,920 additional bytes on disk. The baker checked 192 baked tile levels and all 112 shared borders. It also found 50 and 234 intermediate triangles respectively that invert in the XZ projection. Test other landscapes before reusing this collapse mapping. [Bake report](authoring/bake-report.json)

The original OBJ tiles are included. From this folder, run `python authoring/create_tiles.py /path/to/terrain-tiles --editor /path/to/tyrax-editor` to recreate an editable TyraX project with model LOD enabled at 512 m. Opening this project shows all 64 source meshes. Run `node authoring/bake.cjs /path/to/terrain-tiles /path/to/output` to rebuild the two morph assets. The standalone sample reads those assets and reuses Tyra's opaque color slots for packed position and luminance. `node authoring/prepare-vu.cjs <tyrax-editor>` regenerates the VU sources when changing the pipeline ABI. TyraX's built-in heightmap geomipmapping is described in the [terrain LOD guide](../../docs/terrain-lod.md).
