# Streaming-flight benchmark baseline

Fly a glider over an 8192 × 8192 m heightfield. The terrain has 0.5 m source spacing, eight LODs and a 4096 m horizon. The PS2 reads nearby terrain pages from DVD and keeps a coarse representation of the world in memory. The manual flight and the timed camera routes share the terrain renderer.

## What to compare

- **Culling.** The frustum test uses terrain height extrema from a 64 m grid. The bounds enclose the native and morphed heights, including the coarse fallback. This reduces the number of offscreen surfaces reaching the renderer.
- **Packet size.** Both the terrain strip template and its draw call use up to 99 vertices per packet. A full patch takes two runs. This size applies to the example's untextured, vertex-coloured terrain.
- **Packing.** A VU0 macro-mode loop uses precomputed strip offsets to copy three surface vertices per iteration. The game retains the ordinary FP32 geomorphing and submits the packed strips through VU1.

The original PCSX2 mixed route averaged **15.61 ms** of guest frame work with these settings. The 75-vertex scalar reference averaged **16.30 ms** on the same tight bounds and 4096 m horizon. See the [benchmark results and measurement conditions](results/baseline/README.md) for run-to-run variation, the high pass and the low approach.

## Rebuild from a clean checkout

Use the editor and PS2 engine from this branch. Follow the [repository build instructions](../../README.md) to prepare TyraX and its game toolchain. The asset scripts require Python 3.11 or later, NumPy and Pillow. The checkout includes the canonical 16-bit height samples in eight lossless PNG strips. Allow several GiB for baking, staging resources and mastering the 900 MiB DVD.

The following PowerShell commands start at the repository root. Choose a new game directory ending in `streaming-flight` to match the output names below.

```powershell
python -m pip install numpy pillow
$sample = 'examples/streaming-flight'
$assets = 'work/baseline-assets'
$game = 'work/streaming-flight'
$editor = (Resolve-Path 'build/tyrax-editor.exe').Path
python "$sample/authoring/world/prepare_assets.py" --output $assets
python "$sample/create_project.py" $game --assets $assets --editor $editor
& $editor --build $game
& $editor --export-iso $game
python "$sample/authoring/master_dvd.py" "$game/streaming-flight.iso"
python "$sample/tests/verify_disc.py" "$game/streaming-flight.iso" $assets --elf "$game/bin/streaming-flight.elf"
```

On Linux or macOS the same Python commands accept POSIX paths. Use `build/tyrax-editor` for the two editor commands. The [world authoring guide](authoring/world/README.md) describes the source hash, route and asset verification. The disc verifier compares the embedded ELF and terrain files with the build outputs.

## Fly or record

Boot the mastered ISO in PCSX2 and use an analogue controller on port 1. R2 accelerates, L2 brakes, the left stick steers and the right stick looks around. Release the right stick to return to the chase camera. Cross raises the glider and Square lowers it. Manual flight starts with VSync disabled. The HUD shows FPS, memory usage, clearance, speed, terrain triangles and DVD reads.

For repeatable timings, use PCSX2 on Windows with PINE enabled and the port number passed to the recorder. Each invocation boots the optical image and writes guest frame counters to its own output directory. Set `$pcsx2` and `$nm` to the emulator and the PS2 toolchain's `mips64r5900el-ps2-elf-nm` executable. For a comparison, run each route twice in fresh processes.

```powershell
python "$sample/tests/record.py" "$game/streaming-flight.iso" work/mixed-1 --elf "$game/bin/streaming-flight.elf.sym" --nm $nm --emulator $pcsx2 --port 28968 --mode 1 --rate 60 --seconds 96 --outer 1024 --horizon 4096 --reserve
python "$sample/tests/record.py" "$game/streaming-flight.iso" work/high-1 --elf "$game/bin/streaming-flight.elf.sym" --nm $nm --emulator $pcsx2 --port 28968 --mode 4 --rate 60 --seconds 96 --outer 1024 --horizon 4096 --reserve
```

## Coverage telemetry

The terrain coverage counter is expressed in LOD0 cell areas. For a drawn patch above LOD0, the number of quadrants still covered by the parent is `4 - popcount(effectiveMask)`: each set mask bit marks a quadrant replaced by a child. `AllQuadrants` is the bit mask `0x0f`, not the quadrant count.

The original benchmark snapshot `3471872` subtracted the popcount from 15, inflating coverage for LOD1–7. Archived results retain those historical values. The correction affects only coverage telemetry; LOD selection, culling, submitted geometry and triangle counts are unchanged. The PS2 benchmark has not been rerun for this counter-only fix.
