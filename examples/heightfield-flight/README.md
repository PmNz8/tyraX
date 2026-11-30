# Runtime mesh generation from a heightfield

This example turns a 4096 × 4096 Hesiod height raster into visible mesh patches on the PS2. The playable footprint is 2048 × 2048 m. The 3D camera distance selects seven cell sizes from 0.5 m through 32 m. Approaching a mountainside adds detail even when the valley floor is far below.

![The same location from 7 m and 140 m above the ground in PCSX2](../../docs/img/heightfield-flight.png)

## Create and play

Run the following with Python 3 and a built or installed TyraX editor. Provide a new project directory. On Windows, pass the path to `tyrax-editor.exe`.

```sh
python examples/heightfield-flight/create_project.py /path/to/height-flight --editor /path/to/tyrax-editor
```

Open the resulting project in TyraX and press **F5**, or run `tyrax-editor --build /path/to/height-flight --run`. Free flight uses the project's normal noclip controls. The generated project owns its terrain game hook, so subsequent F5 builds preserve it. The editor viewport shows the player. The procedural landscape is built in the running game. Exposure of this renderer in the editor's terrain tools and heightfield collision are outside this sample.

## How the renderer works

The baked assets ship with the sample. The EE loads the compressed 2 m reference lattice, independently packed residual blocks and conservative height bounds. It selects and culls tiles, expands their strips and reuses up to 384 resident slots. The complete finest mesh would contain over 33 million triangles. During the measured low flight the renderer submitted approximately 18,034 triangles per frame.

The split distances are 16, 32, 64, 128, 256 and 512 m. Over the outer 35% of each radius, fine vertices approach the surface of the current coarse triangle. Adjacent patches share their edge weights. VU0 interpolates heights and RGB together. Static-pipeline VU1 programs draw the resulting strips with Gouraud shading. The finest level is red and the coarsest magenta. A camera moving more than the width of a band in one rendered frame can skip intermediate shapes. [Transition recording](results/transition.webp)

## Rebuild the height data

`authoring/teren.hsd` is the Hesiod graph. Export a 4096 × 4096 unsigned 16-bit grayscale PNG with the elevation scale in `authoring/teren-skala.json`. To reproduce the recorded bake, place the original `teren.png` alongside that metadata. For another heightfield at this scale, update the filename and SHA-256 first. The baker uses Python 3.11+, NumPy and Pillow. It checks every decoded sample and writes both assets and a verification report.

```sh
python examples/heightfield-flight/authoring/height-bake.py --source /path/to/png-and-metadata
```

The original bake used 11.55 MiB for the raster and bounds and had at most 8.98 cm error. Two PCSX2 timing runs per flight compared the same route through the discrete and smooth seven-level versions. The low flight changed from 10.85 to 13.03 ms per frame and peaked at 28.33 MiB of guest EE RAM. The high flight changed from 3.53 to 6.23 ms and peaked at 24.22 MiB. These are measurements of the original instrumented prototype in PCSX2 2.8.2. [Per-flight results](results/timings.csv) · [Fixed-view image differences](results/sweeps.csv) · [Bake details](authoring/height-bake-report.json)
