# Runtime mesh generation from a heightfield

This example turns a 4096 × 4096 Hesiod height raster into visible mesh patches on the PS2. The playable footprint is 2048 × 2048 m. The 3D camera distance selects seven cell sizes from 0.5 m through 32 m. Approaching a mountainside adds detail even when the valley floor is far below.

![The same location from 7 m and 140 m above the ground in PCSX2](../../docs/img/heightfield-flight.png)

## Create and play

Run the following with Python 3 and a built or installed TyraX editor. Provide a new project directory. On Windows, pass the path to `tyrax-editor.exe`.

```sh
python examples/heightfield-flight/create_project.py /path/to/height-flight --editor /path/to/tyrax-editor
```

Open the resulting project in TyraX and press **F5**, or run `tyrax-editor --build /path/to/height-flight --run`. Free flight uses the project's normal noclip controls. The generated project owns its terrain game hook, so subsequent F5 builds preserve it. The editor viewport shows the player. The procedural landscape is built in the running game. Exposure of this renderer in the editor's terrain tools and heightfield collision are outside this sample.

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

The baked assets ship with the sample. The EE loads the compressed 2 m reference lattice, independently packed residual blocks and conservative height bounds. It selects and culls tiles, expands their strips and reuses up to 384 resident slots. The complete finest mesh would contain over 33 million triangles. During the measured low flight the renderer submitted approximately 18,034 triangles per frame.

The split distances are 16, 32, 64, 128, 256 and 512 m. Over the outer 35% of each radius, fine vertices approach the surface of the current coarse triangle. Adjacent patches share their edge weights. VU0 interpolates heights and RGB together. Static-pipeline VU1 programs draw the resulting strips with Gouraud shading. The finest level is red and the coarsest magenta. A camera moving more than the width of a band in one rendered frame can skip intermediate shapes. [Transition recording](results/transition.webp)

## Rebuild the height data

`authoring/teren.hsd` is the Hesiod graph. Export a 4096 × 4096 unsigned 16-bit grayscale PNG with the elevation scale in `authoring/teren-skala.json`. To reproduce the recorded bake, place the original `teren.png` alongside that metadata. For another heightfield at this scale, update the filename and SHA-256 first. The baker uses Python 3.11+, NumPy and Pillow. It checks every decoded sample and writes both assets and a verification report.

```sh
python examples/heightfield-flight/authoring/height-bake.py --source /path/to/png-and-metadata
```

The original bake used 11.55 MiB for the raster and bounds and had at most 8.98 cm error. Two PCSX2 timing runs per flight compared the same route through the discrete and smooth seven-level versions. The low flight changed from 10.85 to 13.03 ms per frame and peaked at 28.33 MiB of guest EE RAM. The high flight changed from 3.53 to 6.23 ms and peaked at 24.22 MiB. These are measurements of the original instrumented prototype in PCSX2 2.8.2. [Per-flight results](results/timings.csv) · [Fixed-view image differences](results/sweeps.csv) · [Bake details](authoring/height-bake-report.json)
