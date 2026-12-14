# H2 stage 21 · Cirrus PLAY-Q

Cirrus raises the dragon's flight ceiling from 96 to **256 metres above local terrain** on the [position-look revision of Kestrel](https://github.com/PmNz8/tyraX/pull/28/commits/4c8c9e799935a8ed9367134de39fec783a864d37). See the [performance decision and limits](RESULTS.md).

![Flight meter during the climb through 96 m and 176 m, then level at 256 m](../../../docs/img/h2-cirrus-hud.png)

Hold R2, pull back and hold R1 to climb. Release the stick and R1 at the top. Use the right stick to look around or push the left stick forward to dive. The dragon levels out near 5 m. Triangle starts the landing approach. [Kestrel's controls](../large-maps-20/README.md#first-flight), the 40 m/s horizontal limit and 19 up / 34 down demands carry over.

The low gull and raven routes keep their heights. The wider circles now span 72–199 m at their centres, weighted toward lower heights. The flight path can vary relative to slopes. Descend to within 9.8 m to catch one. The first low gull remains available on the straight flight from spawn.

## Rebuild on Windows

Use Python 3.14 and the private release folders below. [build21.py](build21.py) applies three small changes after the Kestrel overlay, compiles the game once and carries forward the existing pages and their integrity data. Use a short, fresh output directory.

| Folder | Required inputs |
| --- | --- |
| Rush | `surowe/programy18.zip` and `odtworzenie/zrodla17/odtworzenie.zip` |
| Talon | `wejscie/wild.bin` and `src/{build19.py,birds19.inc,panel19.inc,talon19.hpp,wildlife19.inc}` |
| Position-look Kestrel | `TyraX_H2_20_Kestrel_PLAY-Q.iso` and `src/{build20.py,flight20.hpp,instrument20.inc,rider20.inc}` |

```powershell
py -3.14 -X utf8 -B build21.py $rush $talon $kestrel $output --dvd
```

This produces `TyraX_H2_21_Cirrus_PLAY-Q.iso`, the matching ELF and the expanded sources under `src`. Only the ISO is needed to play.

## Optional diagnostics

Use [Kestrel's diagnostic prerequisites](../large-maps-20/README.md#optional-measurements), its `src/{probe20.inc,campaign20.py,compare20.py,dvd20.py}` and the retained Kestrel position-look trace ELF (`$aim`). Use a separate private scratch directory for `$area`. The emulator helper copies the selected BIOS into scratch. Use the disc path as `$iso`.

```powershell
py -3.14 -B build21.py $rush $talon $kestrel "$area\build\Cirrus" --trace
$test = @($area, $rush, $talon, $kestrel, $ini)
$old = Join-Path $kestrel 'TyraX_H2_20_Kestrel_PLAY-Q.iso'
py -3.14 -B routes21.py @test $old --reference $aim
py -3.14 -B routes21.py @test $iso
py -3.14 -B routes21.py @test $old --reference $aim --media
py -3.14 -B routes21.py @test $iso --media
py -3.14 -B report21.py $area $kestrel "$area\measurements"
py -3.14 -B dvd21.py @test $iso pad
```

`--media` runs separately because reading GS memory changes frame timing. The DVD test sends controller inputs to its own window. Use a fresh tag and `--boot` for the short rebuilt-disc boot. To compare bird selectors in a Visual Studio developer shell, run the following in a scratch directory with `$study` pointing here.

```powershell
cl /nologo /EHsc /O2 /std:c++17 "/I$output" "/I$talon\src" "$study\census21.cpp" /Fe:census21.exe
.\census21.exe $old
```
