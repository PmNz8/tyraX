# H2 stage 22 · Merlin PLAY-Q

Merlin uses 16-bit heights and 32-bit integer geomorphing in [Cirrus](../large-maps-21/README.md) at [PR #29 head](https://github.com/PmNz8/tyraX/commit/a629c17d816d7c4562d0b3ea1b7f9dccec3f35f5). The recommended game keeps **51 streaming slots**. It saves 332,672 bytes of EE memory and 341.31 MiB of optical storage. See [measurements and remaining limits](RESULTS.md).

![EE morphing time over 480 matching steps during a camera sweep](../../../docs/img/h2-merlin-m1.png)

The 32,768 m square map, 2 m finest spacing, 4,096 m horizon, every-step M1, 448-square render target, 40 m/s horizontal limit, 256 m ceiling and [flight controls](../large-maps-20/README.md#first-flight) carry over. The game boots directly from its DVD image.

## Build the DVD

Use Python 3.14 in an x64 Visual Studio developer shell on Windows. The private releases supply the game data, previous source overlays and the cross compiler. Set the following PowerShell variables to their extracted directories.

| Variable | Required files |
| --- | --- |
| `$rush` | `surowe/programy18.zip` and `odtworzenie/zrodla17/odtworzenie.zip` |
| `$talon` | `wejscie/wild.bin` and `src/{build19.py,birds19.inc,panel19.inc,talon19.hpp,wildlife19.inc}` |
| `$kestrel` | Position-look `src/{build20.py,flight20.hpp,instrument20.inc,rider20.inc}` |
| `$cirrus` | `src/build21.py` and `TyraX_H2_21_Cirrus_PLAY-Q.iso` |

From this directory, choose a short new `$work` path. Only the standard Python library is needed for the game.

```powershell
py -3.14 -X utf8 -B build22.py $rush $talon $kestrel $cirrus $work --dvd
```

[build22.py](build22.py) applies the Cirrus changes in the staging tree, runs [pack22.cpp](pack22.cpp) on the original FP32 world, builds one game, and masters `TyraX_H2_22_Merlin_PLAY-Q.iso` beside its ELF. The staging folder also contains expanded sources and `PAGES.BIN`. The private PS2 data, models and emulator BIOS stay outside Git.

## What's on the disc

- Each page has two conservative FP32 bounds, its original disk-order key and a versioned descriptor. [layout22.hpp](layout22.hpp) gives the offsets. There are 4,225 little-endian codes, 4,225 separate colour indices, the original class bytes, the environment trailer and, where needed, the original eight-sector extension. L2 also holds 512 bytes of ground habitat decisions derived from the FP32 slope test.
- The packer checks the original stream, dyadic equality and root. It updates sector starts, both byte orders of the changed ISO directory entries and the embedded `PAGES.SHA`. [Page validation](page22.inc) covers the header, codes, colours, classes, slope flags and the existing separate environment check before any slot can be replaced.
- [morph22.hpp](morph22.hpp) keeps a signed 9 × 9 buffer per active grid. The first residual needs five fractional bits. Each of six further dyadic levels needs at most one more. Two worst-case parents sum to at most `2 × 8 × 65535 × 2048 = 2147450880`, within INT32. Coincident endpoints are copied and transition midpoints use the same sum and half operation on either side. [update22.inc](update22.inc) keeps the FP32 envelopes and the existing edge, lighting and visibility rules.

## Reproduce selected evidence

These optional probes need NumPy, the previous diagnostic sources, the stage 18 emulator archive and a working local PCSX2 profile. Set `$area` to a clean working directory, `$ini` to the profile, `$image` to the new DVD, `$old` to the stage 21 work area and `$output` to a table directory. Keep the emulator runs serial. For example, the following commands run the chosen capacity only.

```powershell
py -3.14 -B build22.py $rush $talon $kestrel $cirrus "$area\build\D51" --trace
py -3.14 -B routes22.py $area $rush $talon $kestrel $cirrus $ini $image D51 cache
py -3.14 -B routes22.py $area $rush $talon $kestrel $cirrus $ini $image D51 final
py -3.14 -B "$cirrus\src\dvd21.py" $area $rush $talon $kestrel $ini $image Merlin
```

Use `--slots 63` and arm `D63` for the cache checks. The short counter and geometry runs use `--trace --profile` with arm `M51` and `--trace --profile --reference` with `M21`. Give `M21` the Cirrus DVD. Run modes `profile` and `geometry` for each. Only diagnostic builds use HostFS. The `pictures` mode samples the displayed GS buffer separately from timing.

For the host checks, put the retail build under `$area\build\Merlin`. From `$area`, with `$stage` pointing to this directory, run the commands below. The optional fourth argument to `pack22` saves the original 2 m lattice for the ray and contact checks. It takes the unmodified root from the Cirrus diagnostic. Use a fresh output filename.

```powershell
cl /nologo /std:c++17 /EHsc /O2 /Ibuild "$stage\check22.cpp"
.\check22.exe build\Merlin\PAGES.BIN
cl /nologo /std:c++17 /EHsc /O2 /Ibuild "$stage\homes22.cpp"
.\homes22.exe "$cirrus\TyraX_H2_21_Cirrus_PLAY-Q.iso" build\Merlin\PAGES.BIN
.\build\Merlin\pack22.exe "$cirrus\TyraX_H2_21_Cirrus_PLAY-Q.iso" build\M21\input.bin check-pages.bin reference.f32
py -3.14 -B "$stage\geometry22.py" $area $kestrel "$stage\..\large-maps-1" geometry.csv
py -3.14 -B "$stage\anchors22.py" $area
py -3.14 -B "$stage\results22.py" $area $old $kestrel $output
```

The timing reader uses the archived Cirrus traces, including its corrected village run. The optional `Fix` directory contains the nine retests after preserving ground habitats. A fresh run on final sources needs no separate retest directory. The private delivery includes a Polish guide, actual gameplay frames and the source and artifact digests.
