# H2 large maps | PC research

[Decision](REPORT.md) · [Tables](results/TABLES.md) · [Model](MODEL.md) · [Research](RESEARCH.md) · [Stage 4 backup](RESUME.md) · [Master manifest](data/master.json) · [Hesiod project](data/world.hsd) · [Relief](data/master.png)

This host experiment keeps the shipped engine and the existing benchmarks unchanged. The entire input is a single 32,768 m square at 2 m spacing. Use the archived **H2-32768.f32** as the immutable reference. Generate intermediates in an external directory.

## Reproduce the study

Run in this directory with assertions enabled. Use a short path on Windows and allow at least 5 GB of free disk space for the raw and both page files, more for optional regeneration. The reference environment is Windows 10 build 19045, Intel Core i5-11400T, 32 GiB installed RAM, CPython 3.14.4 x64 and MinGW-Builds GCC 16.2.0 x86_64-posix-seh-rev1. The C++17 core has no TyraX or Python dependency. The observer and bridge use DLLs. No platform setup or engine build files were changed.

The ZIP root is the work directory when extracted. In a checkout, initialise a separate directory and download the master once. Set the work path accordingly. The environment and temporary outputs can live under that directory. With a checkout or extracted archive you can reduce existing logs without a raster, compiler or media simulator using the Python packages below and `py -3.14 -B reduce.py results`. This replaces the derived tables only.

The [owner's draft archive](https://github.com/PmNz8/tyraX/releases/tag/untagged-0b3eec90c123d42a8773) holds the [1,073,872,900 byte master](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757) and [manifest](https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443759). Access requires repository write permissions. The research ZIP includes this exact binary under gen. Choose an empty work directory and use either the archive or an authenticated download. Do not mix regeneration with this directory.

~~~powershell
$work = 'F:\CD\PS2_ALT\H2-replay'
$out = "$work/replay"
$env:PYTHONPATH = "$work/py"
$env:OPENBLAS_NUM_THREADS = '1'
py -3.14 -m pip install --target "$work/py" numpy==2.5.5 Pillow==12.3.0 OpenEXR==3.5.5 psutil==7.2.2
# Skip the download when gen/H2-32768.f32 is already present.
if (!(Test-Path "$work/gen/H2-32768.f32")) {
    gh release download h2-large-maps-master-1 -R PmNz8/tyraX --pattern 'H2-32768.f32' -D "$work/gen"
}
# First run only. Resume with verify if the encoded files already exist.
py -3.14 -B pages.py $work
py -3.14 -B bench.py $work verify $out
$opts = @('-std=c++17','-O3','-ffp-contract=off','-static','-Wall','-Wextra')
g++ @opts -shared oracle.cpp -o "$work/oracle.dll"
g++ @opts -shared host.cpp -o "$work/cut.dll"
g++ @opts -DSMOKE host.cpp -o "$work/smoke.exe"
& "$work/smoke.exe"
g++ @opts lod_error.cpp -o "$work/lod_error.exe"
& "$work/lod_error.exe" "$work/gen/H2-32768.f32" | Out-File "$work/lod_error.json" -Encoding ascii
foreach ($group in 'check','screen','probe','full','distance','guard') {
    py -3.14 -B bench.py $work $group $out
    if ($LASTEXITCODE) {throw $group}
}
py -3.14 -B compare.py $work $out
py -3.14 -B admission.py $work $out
py -3.14 -B reduce.py $out
py -3.14 -B figures.py $work $out
~~~

Resume by repeating the interrupted group and subsequent commands. Records are written atomically. Bench and compare skip existing cases unless --force is given. Use a fresh output directory for changed inputs. For a short check run the screen with --match turn-view32-disc-w32768-r4096-t7168 and use the same filter with compare. Run the unfiltered groups before reduction. If page encoding was interrupted, use a fresh work directory with the same verified master. The encoder refuses to replace an existing page file.

[Frozen protocol](METHOD.md) and [promotion notes](GATE.md) give the checkpoint order, including follow-up trials. The 30 initial cases use the turn route. Only the two promoted policies use [cut.hpp](cut.hpp). [compare.py](compare.py) replays logged poses and shared host media, verifies the non-timing counters against the saved rows and checks native state and outputs each update. Standalone smoke runs a cold and a flat resident case without the bridge. [delivery.py](delivery.py) takes an archive path alone to verify all members. With a clean Git checkout, pass the work directory followed by a new ZIP path to build and verify a package.

## Generating the terrain

Windows, 64-bit Python 3.14, NumPy 2.5.5, Pillow, OpenEXR 3.5.5 and psutil 7.2.2. The portable Windows [Hesiod v0.6.0 archive](https://github.com/ottolink-dev/Hesiod/releases/tag/v0.6.0) has SHA-256 a4ac17972aebef560db0c3d451baa18bdf61d874dd715e1299ef2ccdfefdb33d. Its bundled git_version.txt says v0.5.2-745-gc9877dd2 and the banner confirms v0.6.0. The Qt 6.11.1 offscreen platform comes from the same-version Windows x64 PySide6 Essentials wheel (SHA-256 63311bd48e32c584599ab04b9ef7c324082374cd2c9fa533f978fb893bb47e40). Use a separate portable copy of Hesiod with a portable.flag file in the application folder. Extract just PySide6/plugins/platforms/qoffscreen.dll from the wheel into $work/qt/platforms. Do not copy Qt libraries into system folders.

~~~powershell
$work = 'F:\CD\PS2_ALT\H2-fresh-generation'
$hes = "$work/hes/hesiod_v0.6.0"
$env:PYTHONPATH = "$work/py"
py -3.14 -m pip install --target "$work/py" numpy==2.5.5 Pillow==12.3.0 OpenEXR==3.5.5 psutil==7.2.2
py -3.14 -m pip download --only-binary=:all: --no-deps PySide6_Essentials==6.11.1 -d $work
py -3.14 -c "from pathlib import Path; import sys, zipfile; p=Path(sys.argv[1]); f=p/'qt/platforms/qoffscreen.dll'; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(zipfile.ZipFile(next(p.glob('*ssentials*.whl'))).read('PySide6/plugins/platforms/qoffscreen.dll'))" $work
New-Item -ItemType File -Path "$hes/portable.flag" -Force | Out-Null
foreach ($kind in 'probe','preview','world') {
    py -3.14 -B terrain.py $hes "$work/gen" $kind
    if ($LASTEXITCODE) {throw $kind}
}
py -3.14 -B source.py "$work/gen" "$work/check"
~~~

The native -b switch crashed at ExportHeightmap (0xc0000005, [log](data/native-batch.log.txt)). The [filename helper](https://github.com/ottolink-dev/Hesiod/blob/c9877dd2dbeadcf8999e9a13a194ea5fb3e8e9d6/Hesiod/src/model/utils.cpp#L83-L103) accesses a project model while the [batch path](https://github.com/ottolink-dev/Hesiod/blob/c9877dd2dbeadcf8999e9a13a194ea5fb3e8e9d6/Hesiod/src/cli/batch_mode.cpp#L182-L201) creates a graph manager on its own. This is a plausible cause. The other flatten path calls a 16-bit writer. Instead the script opens a normal project with -f on a displayless Qt platform. It waits for the EXR to close, stops its own event loop process and validates the output. Exit 1 after the deliberate stop is recorded. No mouse, display, PNG conversion, forced resizing or mesh export is involved. Keep a fresh output directory to avoid overwriting the master. The shipped HSDs have portable output names. The driver supplies absolute output paths.

The [probe](data/probe.exr) is a 65 × 65 plane at 30° remapped to [−0.5,1.5]. The FLOAT channel and orientation were checked across every sample, with a maximum error below 0.000001. The [1025 preview](data/preview.png) is independent of the final computation. The full graph uses one region with no erosion or generation seams. NoiseRidged maps to CPU CoherentNoise / Ridged, followed by Clamp and native OpenEXR. OpenCL initialized on Intel UHD 730, while the selected noise and clamp kernels use the CPU. The library reported 12 OpenMP threads. The seed, frequencies, ten octaves, persistence, lacunarity, ridge smoothing and floor are in [the project](data/world.hsd). The lower threshold creates flat basins. The master converts the native Y channel to metres in two FP32 operations. Reproductions on different backends may have different bits.

The stored rows advance +Z, columns +X. Both edges are present. Values run from 0 to 841.5 m, with 20.28% at the floor. The [validation](source.py) checks every converted value, finiteness, border hashes, corner and central anchors, and neighbouring world coordinates. [World log](data/world.log.txt) and [timing](data/world.json) include the process start and offscreen completion wait. The reported process peak is sampled at 100 ms. The viewing colours are elevation and relief only.
