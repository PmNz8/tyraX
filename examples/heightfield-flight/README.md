# Runtime mesh generation from a heightfield

This example turns a 4096 × 4096 Hesiod height raster into visible mesh patches on the PS2. The playable footprint is 2048 × 2048 m. The 3D camera distance selects seven cell sizes from 0.5 m through 32 m. Approaching a mountainside adds detail even when the valley floor is far below.

![The terrain outline against a clear sky in the dome-free PCSX2 comparison](../../docs/img/heightfield-flight.png)

## Create and play

Run the following with Python 3 and a built or installed TyraX editor. Provide a new project directory. On Windows, pass the path to `tyrax-editor.exe`.

```sh
python examples/heightfield-flight/create_project.py /path/to/height-flight --editor /path/to/tyrax-editor
```

Open the resulting project in TyraX and press **F5**, or run `tyrax-editor --build /path/to/height-flight --run`. Free flight uses the project's normal noclip controls. The generated project owns its terrain game hook, so subsequent F5 builds preserve it. The editor viewport shows the player. The procedural landscape is built in the running game. Exposure of this renderer in the editor's terrain tools and heightfield collision are outside this sample.

The generated scene and its ambience preset both start with the sky dome off. The horizon shows the clear color. The renderer shades and morphs its grids on VU0 using FP32. The scalar validation and neutral-tint diagnostic are preserved with the original measurements at `ff7f5334`. [Session-2 source](https://github.com/PmNz8/tyraX/tree/ff7f53342a3d8de884068b500b810c305c5d6dea/examples/heightfield-flight)

## Adjust LOD during flight

The flight starts at **1.00×** with all seven levels enabled. The bottom-left readout shows the range multiplier and the number of enabled levels. Each press takes one step, including with a stationary camera. The bindings are also available in the project's Input Map.

| Action | PS2 controller | USB keyboard |
|---|---|---|
| Decrease / increase all split distances by 0.25× | L1 / R1 | 5 / 6 |
| Remove / restore one outer level | D-pad Down / Up | 7 / 8 |

The number-row shortcuts use the emulated USB HID keyboard in PCSX2. The pad bindings also work through the emulator's controller mapping.

To compare two settings, park the camera and change one control. Each change writes a `FLIGHT_LOD` line to `bin/log.txt` with the submitted triangle total and seven drawn patch counts in LOD0–LOD6 order.

The multiplier ranges from **0× to 2×** and scales the geomorph bands along with the 3D split distances. At 2× the nominal edges are 32, 64, 128, 256, 512 and 1024 m. At 0× the entire visible terrain uses magenta LOD6, including the ground beneath the camera.

Removing levels works from LOD6 inwards. At 1×, removing LOD6 leaves LOD5 with its original outer edge at 512 m. Removing LOD5 as well brings the edge to 256 m. The cutoff follows patch bounds, so its outline steps along the terrain. Outside the last enabled band the generator leaves empty space. Zero enabled levels give an empty scene. At 0× removing LOD6 also hides all terrain. Enabled levels keep their palette and morph between adjacent enabled surfaces.

![Four PCSX2 captures at one camera position. Top row shows all levels at 0× and 1×. Bottom row shows all levels at 2× and only LOD0 at 1×.](../../docs/img/heightfield-flight-lod-controls.png)

## How the renderer works

The baked assets ship with the sample. The EE loads the compressed 2 m reference lattice, independently packed residual blocks and conservative height bounds. The renderer keeps up to **384 logical tile surfaces** and expands visible strips through a separate pool of **up to 320 draw banks**, allocated on demand. Releasing a draw bank never discards the tile's native or blended surface; a bank is overwritten only after its old owner is no longer submitted and the VIF1/deferred queue has been fenced. The complete finest mesh would contain over 33 million triangles. During the measured low flight the renderer submitted approximately 18,034 triangles per frame.

The split distances are 16, 32, 64, 128, 256 and 512 m. Over the outer 35% of each radius, fine vertices approach the surface of the current coarse triangle. Adjacent patches share their edge weights. VU0 interpolates heights and RGB together. Static-pipeline VU1 programs draw the resulting strips with Gouraud shading. The finest level is red and the coarsest magenta. A camera moving more than the width of a band in one rendered frame can skip intermediate shapes. [Transition recording](results/transition.webp)

## Surface and draw-bank ownership

The default runtime profile is `heightflight::Config{384, 320}`: 384 logical
tile slots and a maximum of 320 expanded strip-buffer slots. Banks are allocated
on demand and retained at their high-water count; there is no automatic
shrinking of the pool. Once full, it reassigns banks using bounded round-robin
replacement. The existing LOD controls keep their normal 1.0× starting distance
and full map range. Smaller values such as `Config{192, 16}` are manual presets
of the same renderer, not an automatic runtime fallback.

The terrain uses the existing package/retained-command caches and allows
whole-bag VIF replay only after eight consecutive draws with unchanged eye
position and LOD settings and no pack writes in the preceding draw. Movement
of the eye, changed LOD settings or a recent stream rewrite resets eligibility.
The hint (`StaPipBag::cacheWholeBody`) does not bypass the renderer's version
checks or pending-reader fences. Other scene geometry retains its normal
cache policy. There is one FP32/VU0 terrain path, not two renderers. Rebuild
the engine and regenerate the example to pick up the current implementation.

The `Stats` result separates `cacheMisses`/`nativePrepared` from
`morphUpdates`/`packWrites`/`surfaceRepacks`, and also reports
`tileRecycles`, `bufferRecycles`, `poolFences`, `poolFenceTicks` and
`deferredSubmits`. `rebuilt` remains only as a compatibility alias for
`packWrites`; repacking an existing surface does not mean that its height data
was decompressed again. A draw bank carries a generation stamp and an owner,
so a stale tile reference cannot silently reuse another tile's stream. The pool
fence is conditional: it runs only before a bank with pending DMA/deferred
readers is reassigned or rewritten.

The generated project was rebuilt with the native PS2DEV/OpenVCL toolchain and
boot-smoked in a private PCSX2 2.8.2 Software Renderer profile (`Renderer=13`,
`vuThread=false`, `VsyncEnable=false`, `WaitLoop=false`). PCSX2 reported the ELF
executing, and the first frame logged 11,008 triangles with 121 native
preparations, 77 morph updates and 93 pack writes. In that earlier build the one-time VU0 checks reported a
maximum difference of `1.52588e-5` from the scalar reference; this is the
comparison of two implementations of the same decoded data, not a height
format quantization error.

The [historical draw-buffer comparison and right-edge regression](results/post-benchmark.md) records the earlier 384/128 profile, the verified terrain coverage for the failing pose and the follow-up cache and scheduling experiments. The 384/128 default and the unconditional terrain whole-bag-cache opt-out were superseded by the 384/320 regression fix.

The [current regression report](results/regression/README.md) records the
final 384/320 profile. At the captured 211-patch camera it restores the
guest frame period from 21.2816 ms (128 banks) to 3.6161 ms, compared with
3.5410 ms in the first revision. The measured 1× sweep reached 271 drawn
patches; 256 banks were insufficient in some views. In the separate public
game RAM census, the on-demand 320-bank profile peaked at 25.565/25.371 MiB
(30/60 Hz routes). These are PCSX2 results, not physical-console guarantees.
The 1.25× stress exceeded both caches in one sampled view; the higher
quality settings are not guaranteed to meet the default profile's frame budget.

The [camera regression](results/regression/camera/README.md) records three fresh optical boots per build and a pixel-exact reference. The [capacity sweep](results/regression/capacity/README.md) covers 13,696 default-quality views and documents what happens when the working set exceeds either cache.

The [earlier gameplay acceptance](results/finalization.md) compares complete no-dome frames, the full F5 game loop and allocation peaks against the session-2 terrain.

## Rebuild the height data

`authoring/teren.hsd` is the Hesiod graph. Export a 4096 × 4096 unsigned 16-bit grayscale PNG with the elevation scale in `authoring/teren-skala.json`. To reproduce the recorded bake, place the original `teren.png` alongside that metadata. For another heightfield at this scale, update the filename and SHA-256 first. The baker uses Python 3.11+, NumPy and Pillow. It checks every decoded sample and writes both assets and a verification report.

```sh
python examples/heightfield-flight/authoring/height-bake.py --source /path/to/png-and-metadata
```

The original bake used 11.55 MiB for the raster and bounds and had at most 8.98 cm error. Two PCSX2 timing runs per flight compared the same route through the discrete and smooth seven-level versions. The low flight changed from 10.85 to 13.03 ms per frame and peaked at 28.33 MiB of guest EE RAM. The high flight changed from 3.53 to 6.23 ms and peaked at 24.22 MiB. These are measurements of the original instrumented prototype in PCSX2 2.8.2. [Per-flight results](results/timings.csv) · [Fixed-view image differences](results/sweeps.csv) · [Bake details](authoring/height-bake-report.json)
