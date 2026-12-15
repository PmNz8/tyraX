# H2 23b · Oxide-VCL in Lark PLAY-Q

Keep **A** as the default. **H** is an opt-in playable DVD. The six full-scene routes recovered 0.0061 ms per frame on average in PCSX2. The most demanding descent avoided a missed presentation twice, but three route means went up and the aggregate P99 rose by 0.051 ms. [Measurements and decision](RESULTS.md)

The game starts at [23a](../large-maps-23/23a.md), commit `ea6d1ef69f60e6f3095f3c692fb4cdab0e436b16`. That local commit follows the remote sound branch at `406e22100b675b6bad500bebed718bf8aed7c54d`. It keeps page-corner recovery, the ±135° look control with a two-second hold, and the asynchronous mix.

## Build a playable disc

Use Windows, Python 3.14 and the [preserved 18–22 inputs](../large-maps-23/README.md#build-from-the-preserved-releases) in their original relative paths. Those include the frozen EE 15.2.0 toolchain, Tyra library and the Merlin ISO. Keep the two sibling directories `large-maps-23` and `large-maps-23b` together. The former contains the bank and 23a source patches. Each command needs a **new, short output path**. The builder reads the packed world, applies the source layers once and only compiles this game. It never writes to the editor, SDK or previous releases.

From this directory in PowerShell, choose **one** build. With no `--variant`, A links the preserved `libtyra.a`. For H, put the previous experiment's `TyraX_H2_23a_Oxide_VU1.zip` under `$root\Oxide23` or pass `--bench PATH`. No benchmark replay is needed. The supplied private DVD folder has the four `.o` files in `micro`. This path verifies their exported ranges and every instruction against the pinned archive before linking.

```powershell
$root = 'F:\CD\PS2_ALT'
$release = "$root\Etap23b\Wydanie"
# A
py -3.14 -X utf8 -B build23b.py $root "$root\ReproA" --dvd
# H from the saved objects
py -3.14 -X utf8 -B build23b.py $root "$root\ReproH" --variant H --dvd --objects "$release\DVD\micro" --bench "$release\src\TyraX_H2_23a_Oxide_VU1.zip" --reference "$root\Etap23a\Wydanie\TyraX_H2_23a_Lark_PLAY-Q.elf"
```

`--reference` additionally checks the full ordered VU section against the original stripped 23a ELF, allowing only the selected four substitutions. The release used this check. `--kit` can point to an existing extracted `tools19` directory from 23a to skip extracting the toolchain. The builder refuses a mismatched layout, including the billboard and DrawFinish ranges. Start the resulting `TyraX_H2_23b_Lark_PLAY-Q.iso` directly. The variant and ELF sizes are in `build23b.json`.

### Regenerate the four objects instead

Use Git, Rust/Cargo and GNU `dvp-as` 2.45.1 with its DLLs available. The recipe follows `ODTWORZENIE.md` in the archive. Cargo may need to fetch its locked dependencies on a fresh machine. The original build used the local cache with `--offline`.

```powershell
$oxide = "$root\Oxide23\oxide"
git clone https://github.com/glampert/oxide-vcl.git $oxide
git -C $oxide checkout --detach 94361b28b29f8439fdeafb25d39496d482fe4cbc
cargo build --manifest-path "$oxide\Cargo.toml" --locked --release -p oxide-vcl
py -3.14 -X utf8 -B build23b.py $root "$root\ReproH" --variant H --dvd --oxide $oxide --dvp-as dvp-as.exe
```

[The link step](oxide23b.py) reads the four preprocessed VCL inputs and compares the originals to the kit. B means `--mode=vcl` for `cullC` and `cullTC`. C means `--mode=oxide --opt=all` for `clipC` and `clipTC` (the two FOLD programs). It replaces four members of a private archive, checks the linked symbol ranges, then compares the stripped `.vutext` bytes to the expected B/C outputs. Other programs, material classes, rendering settings and compiler flags are unchanged.

## Reproduce the measurement if needed

Diagnostics also use NumPy, PCSX2 2.8.2, a locally configured BIOS, the preserved Lark **23a DVD** and the earlier probe scripts. Keep `fly19.py` and `dvd19.py` in the stage 19 source folder, `probe20.inc`, `campaign20.py` and `compare20.py` in 20, `routes21.py` and `report21.py` in 21, `routes22.py` and `results22.py` in 22. Supply the original benchmark INI with `--template` or retain `Etap18\Wydanie\surowe\narzedzia.zip` for its profile. The release used the local 23a test INI and a separate disc INI for the pad driver. PCSX2 settings and traces are private.

```powershell
$area = "$root\Trial23b"
$exe = "$root\Etap23a\runtime\emulator\pcsx2-qt.exe"
$ini = "$root\.tyrax-tools\PCSX2\inis\PCSX2.ini"
$base = "$root\Etap23a\Wydanie\TyraX_H2_23a_Lark_PLAY-Q.iso"
$template = "$root\Etap23a\runtime\test\PCSX2\inis\PCSX2.ini"
py -3.14 -X utf8 -B build23b.py $root "$area\pair" --compare --oxide $oxide --dvp-as dvp-as.exe
py -3.14 -X utf8 -B campaign23b.py $root $area $exe $ini $base --template $template
py -3.14 -X utf8 -B report23b.py $root $area "$area\tables" --per-step
```

The measured build additionally passed `--prepared "$root\Etap23a\build\Final" --kit "$root\Etap23a\build\Disc\tools19"` to reuse the existing 23a diagnostic stage. One instrumented `game.o` feeds both links. The runner alternates order by route, uses isolated PCSX2 data and mounts one unchanged DVD with a diagnostic ELF override. `--only ridge-check` selects the separate short prefix. It is excluded from the standard campaign and totals. `report23b.py` reads existing traces without starting PCSX2.

For the single direct disc check, use a fresh tag with the local keyboard bindings. This path uses the 23a pad driver, `-fastboot <ISO>`, HostFS disabled and no ELF override.

```powershell
$disc = "$release\DVD\TyraX_H2_23b_Lark_PLAY-Q.iso"
$pad = "$root\Etap23a\runtime\disc\PCSX2\inis\PCSX2.ini"
py -3.14 -X utf8 -B campaign23b.py $root $area $exe $ini $disc --template $pad --disc-flight Flight --frames 3030
py -3.14 -X utf8 -B report23b.py $root $area "$area\tables" --disc-flight Flight
```
