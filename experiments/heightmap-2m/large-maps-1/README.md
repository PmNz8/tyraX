# H2 large maps | PC research

[Stage 4 backup and resume](RESUME.md) · [Master manifest](data/master.json) · [Hesiod project](data/world.hsd) · [Relief](data/master.png)

This host experiment keeps the shipped engine and the existing benchmarks unchanged. The entire input is a single 32,768 m square at 2 m spacing. Use the archived **H2-32768.f32** as the immutable reference. Generate intermediates in an external directory.

## Input retrieval and first comparison

The [owner's draft archive](https://github.com/PmNz8/tyraX/releases/tag/untagged-0b3eec90c123d42a8773) holds the [1,073,872,900 byte master](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757) and [manifest](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443759). Access requires repository write permissions. The research ZIP includes this exact binary under gen. Choose an empty work directory and use either the archive or an authenticated download. Do not mix regeneration with this directory.

~~~powershell
gh release download h2-large-maps-master-1 -R PmNz8/tyraX --pattern 'H2-32768.f32' -D "$work/gen"
py -3.14 -B pages.py $work
py -3.14 -B bench.py $work verify "$work/replay"
g++ -std=c++17 -O3 -ffp-contract=off -static -shared oracle.cpp -o "$work/oracle.dll"
py -3.14 -B bench.py $work check "$work/replay"
py -3.14 -B bench.py $work screen "$work/replay"
~~~

[Research](RESEARCH.md) and [frozen protocol](METHOD.md) precede the first screen. The 30 initial cases use the turn route. At 20,480 triangles, view64 returned 87.3% at +30 on the reversal against 96.0% for square64, but ended the stop at 98.6% against 84.0%. The velocity-prefetch arm added requests with little change to credit. A follow-up axis arm keeps both forward and reverse sectors, penalizing transverse distance squared by four. Run the same turn conditions and independent scale and exposure tests before choosing a core. Keep ridge unseen for the final check. No quality, geometry, I/O or RAM limits change.

## Generating the terrain

Windows, 64-bit Python 3.14, NumPy 2.5.5, Pillow, OpenEXR 3.5.5 and psutil 7.2.2. The portable Windows [Hesiod v0.6.0 archive](https://github.com/ottolink-dev/Hesiod/releases/tag/v0.6.0) has SHA-256 a4ac17972aebef560db0c3d451baa18bdf61d874dd715e1299ef2ccdfefdb33d. Its bundled git_version.txt says v0.5.2-745-gc9877dd2 and the banner confirms v0.6.0. The Qt 6.11.1 offscreen platform comes from the same-version Windows x64 PySide6 Essentials wheel (SHA-256 63311bd48e32c584599ab04b9ef7c324082374cd2c9fa533f978fb893bb47e40). Use a separate portable copy of Hesiod with a portable.flag file in the application folder. Extract just PySide6/plugins/platforms/qoffscreen.dll from the wheel into $work/qt/platforms. Do not copy Qt libraries into system folders.

~~~powershell
$work = 'F:\CD\PS2_ALT\LargeMap-1'
$hes = "$work/hes/hesiod_v0.6.0"
$env:PYTHONPATH = "$work/py"
py -3.14 -m pip install --target "$work/py" numpy==2.5.5 Pillow OpenEXR==3.5.5 psutil==7.2.2
foreach ($kind in 'probe','preview','world') {
    py -3.14 -B terrain.py $hes "$work/gen" $kind
    if ($LASTEXITCODE) {throw $kind}
}
py -3.14 -B source.py "$work/gen" "$work/check"
~~~

The native -b switch crashed at ExportHeightmap (0xc0000005, [log](data/native-batch.log.txt)). The [filename helper](https://github.com/ottolink-dev/Hesiod/blob/c9877dd2dbeadcf8999e9a13a194ea5fb3e8e9d6/Hesiod/src/model/utils.cpp#L83-L103) accesses a project model while the [batch path](https://github.com/ottolink-dev/Hesiod/blob/c9877dd2dbeadcf8999e9a13a194ea5fb3e8e9d6/Hesiod/src/cli/batch_mode.cpp#L182-L201) creates a graph manager on its own. This is a plausible cause. The other flatten path calls a 16-bit writer. Instead the script opens a normal project with -f on a displayless Qt platform. It waits for the EXR to close, stops its own event loop process and validates the output. Exit 1 after the deliberate stop is recorded. No mouse, display, PNG conversion, forced resizing or mesh export is involved. Keep a fresh output directory to avoid overwriting the master. The shipped HSDs have portable output names. The driver supplies absolute output paths.

The [probe](data/probe.exr) is a 65 × 65 plane at 30° remapped to [−0.5,1.5]. The FLOAT channel and orientation were checked across every sample, with a maximum error below 0.000001. The [1025 preview](data/preview.png) is independent of the final computation. The full graph uses one region with no erosion or generation seams. NoiseRidged maps to CPU CoherentNoise / Ridged, followed by Clamp and native OpenEXR. OpenCL initialized on Intel UHD 730, while the selected noise and clamp kernels use the CPU. The library reported 12 OpenMP threads. The seed, frequencies, ten octaves, persistence, lacunarity, ridge smoothing and floor are in [the project](data/world.hsd). The lower threshold creates flat basins. The master converts the native Y channel to metres in two FP32 operations. Reproductions on different backends may have different bits.

The stored rows advance +Z, columns +X. Both edges are present. Values run from 0 to 841.5 m, with 20.28% at the floor. The [validation](source.py) checks every converted value, finiteness, border hashes, corner and central anchors, and neighbouring world coordinates. [World log](data/world.log.txt) and [timing](data/world.json) include the process start and offscreen completion wait. The reported process peak is sampled at 100 ms. The viewing colours are elevation and relief only.
