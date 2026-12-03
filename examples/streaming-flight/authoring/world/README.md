# Streaming-flight world authoring

This directory is the reproducible source for the new 8192 m × 8192 m
heightfield used by the streaming-flight demo. The original benchmark graph is
copied under `source/`; it is never overwritten. The graph is evaluated once
and the final 16384 × 16384 raster is the source for every runtime LOD.

## Coordinates and vertical datum

The raster is an area-registered, 16-bit grayscale PNG. Pixel `(0, 0)` is the
north-west cell at world `(-4096, -4096)` m. Columns increase east (`+X`), rows
increase south (`+Z`), and `+Y` is up. A cell is 0.5 m × 0.5 m. Runtime vertex
coordinates include both ends (16385 × 16385); the final endpoint aliases the
last source cell so no out-of-range read is made.

The local vertical datum is `Y = 120 + count * (840 / 65535)` metres. It is a
local height reference, not a geodetic elevation. The raw conversion writes
canonical little-endian `uint16` rows and records its hash in the provenance
file. Runtime page packing is deliberately a separate step: it owns the 67 ×
67 halo representation and DVD container rather than baking a second terrain
format here.

## Exact benchmark assets

The benchmark uses eight canonical, lossless 16-bit grayscale PNG row bands at
`examples/streaming-flight/authoring/world/tiles/terrain-00.png` through
`terrain-07.png`. Each tile is 16384 × 2048 pixels; the numeric order is
north-to-south. The tile set is the exact raster used by the measured
`streaming-flight` baseline; do not replace it with newly exported Hesiod data.

From the repository root, prepare the runtime pages, resident root, route and
verification manifests with the platform-neutral Python entry point:

```text
python examples/streaming-flight/authoring/world/prepare_assets.py --output work/baseline-assets
```

Use `python3` on systems where it names the Python 3 interpreter. The entry
point decodes the eight tiles and calls the page packer, route baker and
world verifier. It checks the tile hashes, raw raster, route source and three
runtime binaries. The output directory contains these files.

```text
pages.bin
root.bin
route.bin
route.json
world-pack.json
validation.json
raw-provenance.json
```

The decoder reads one tile at a time in north-to-south order and writes the
canonical little-endian 512 MiB raw raster. That raw file is temporary and is
removed after a successful run. Use `--keep-raw` only when inspecting the
intermediate. The output directory can then be passed directly to
`create_project.py --assets`. The preparation step is the exact-build path and
does not require Hesiod to be installed.

## Reproducible bake

The commands below are optional authoring/provenance exports. They are useful
for inspecting the procedural graph, but Hesiod's GPU export is not guaranteed
to be bitwise reproducible between machines; their output must not replace the
canonical tile set for the benchmark.

Install the official Hesiod 0.6.0 Windows package in
`.tyrax-tools/streaming/hesiod_v0.6.0/hesiod_v0.6.0/`. Keep the executable,
`data`, DLLs, and Qt plugins together. The package and graph variant hashes are
recorded under `.tyrax-tools/streaming/map/`.

```powershell
Set-Location F:\CD\PS2_TEST
.\examples\streaming-flight\authoring\world\bake-world.ps1 -Profile preview-1024 -Revision v2 -Source .\examples\streaming-flight\authoring\world\source\terrain-source-v2.hsd
.\examples\streaming-flight\authoring\world\bake-world.ps1 -Profile trial-4096 -Revision v2 -Source .\examples\streaming-flight\authoring\world\source\terrain-source-v2.hsd
.\examples\streaming-flight\authoring\world\bake-world.ps1 -Profile final-16384 -Revision v2 -Source .\examples\streaming-flight\authoring\world\source\terrain-source-v2.hsd
python .\examples\streaming-flight\authoring\world\pack-heightmap.py `
  --png .\.tyrax-tools\streaming\map\bakes\v2\final-16384\terrain.png `
  --raw .\.tyrax-tools\streaming\map\bakes\v2\final-16384\terrain.u16.raw `
  --provenance .\.tyrax-tools\streaming\map\bakes\v2\final-16384\terrain.raw.provenance.json
```

`bake-world.ps1` uses the supported Hesiod 0.6.0 command
`hesiod.exe --batch=<graph.hsd>`. That Windows build does not accept the newer
`--min-memory` or `--force-sequential` options; passing either flag is a
parser error. Its graph configuration still reports `VA_DISK_LRU` storage and
the command, dimensions, format, elapsed time, and hash are recorded for each
run. The bundled package exposes only the `windows` Qt platform plugin, so
`QT_QPA_PLATFORM=offscreen` is not used.

The procedural seeds are fixed, but the two independent 1024² v2 preview
exports are not bitwise reproducible on the selected GPU. This is not a PNG
timestamp-only difference: both files contain the same `IHDR` and `IDAT`
layout with no ancillary chunks, yet decoding the 16-bit samples and converting
them to the runtime's row-major little-endian `uint16` order gives different
hashes. The repeat witness changed 1,022,880 of 1,048,576 samples, with a
maximum absolute difference of 3,401 counts and a mean absolute difference of
19.7928896 counts. The exact file and sample hashes, timestamps, and paths are
recorded in `terrain-manifest.json`.

The historical monolithic PNG used to make the tile set had SHA-256
`B00A60A9C00421B2BFBB53B06DF23FEC9C0FC54E5CC79E26D72098BB3217C43F` and is
253,026,383 bytes; it is not tracked. The preparation entry point derives the
canonical little-endian raw raster from the eight committed bands with SHA-256
`8DFB999B34E03D63289699FF7FB45C21118C845AC07B4E7680135912C721F8B0` before
packing the runtime assets. The generated `world-pack.json`, `route.json`,
`validation.json` and `raw-provenance.json` retain the page, route and source
hashes; a mismatch stops the preparation before a project can be built.

The checked-in route is `../route.json`, selected against the v2 preview and
used as the single authoritative set of named markers. It is intentionally a
continuous route rather than a teleport sequence. The baseline copy of the
old graph remains in `source/terrain-source.hsd`; the canonical map uses the
new v2 seeds/parameters in `source/terrain-source-v2.hsd`.

`compare-bakes.py` records a 4x BOX reduction check in
`.tyrax-tools/streaming/map/bakes/v2/cross-scale-report.json`. The measured
mean absolute difference between the independently generated 16384 and 4096
rasters was 0.292 m, P95 0.833 m, and maximum 24.49 m. This is evidence that
the final raster contains detail beyond the trial bake, not permission to use
the trial image as a substitute.

The optional authoring inputs are the Hesiod 0.6.0 package and the v2
graph/spec pair under `source/`. The exact runtime route generated by the
preparation entry point is 6,560.6 m long. The small relief/route witness is
generated from those final assets and is checked in as
`../../results/world-route.webp`:

![Final terrain relief and flight route](../../results/world-route.webp)
