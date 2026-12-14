# H2 stage 23 · Lark PLAY-Q

**[23a update](23a.md)** fixes a missed page at diagonal crossings. The build below now produces `TyraX_H2_23a_Lark_PLAY-Q.iso`. Right-stick travel maps to ±135° horizontally. Look movement runs at one third speed and holds the last offset for two seconds after release. The original measurements and listening sample below describe [23 before the patch](https://github.com/PmNz8/tyraX/commit/406e22100b675b6bad500bebed718bf8aed7c54d).

Lark adds stereo flight, animal and landscape sounds to [Merlin](../large-maps-22/README.md) at [PR #30 head](https://github.com/PmNz8/tyraX/commit/4cf509f1501c04d6c4a33aebad711a0cf770dd7f). It loads the whole sound bank before flight. The DVD drive is then available exclusively to the world.

**[Listen to the flight](results/lark-flight.mp3)** · [Measurements](RESULTS.md) · [Sound sources and authoring](AUDIO.md) · [Controls](../large-maps-20/README.md#first-flight)

![The rhythm of the wings gives way to continuous airflow in the dive. Flight height, horizontal speed and sound level share one timeline.](../../../docs/img/h2-lark-flight.png)

The preview is a 160 kb/s stereo transcode of the in-game SPU2 signal. Listen for two catches around 6 and 10 s, a landing and push-off around 13–16 s, the climb to 256 m, the long dive from 36 s and the return to ground ambience. The game retains the 32,768 m square world, 2 m finest spacing, 4,096 m horizon, 51 slots, UINT16 heights, INT32 morphing, 448 × 448 output, 40 m/s cap and position-controlled camera.

## What drives the sound

- [mix23.hpp](mix23.hpp) reads the current flight phase. It leads the power peak near phase 0.46 by the attack of a heavy downstroke. The softer outer membrane starts on the opposite side. Recovery, braking, paw plants, takeoff, landing and exhaustion have separate triggers. Stroke, membrane and fold each avoid consecutive repeats.
- Seven continuous voices play five loops. The two sides of the rush and whistle run at different pitches. Speed, vertical motion, bank, camera orbit, shelter and altitude change their balance smoothly. The mix leaves space for hunting cues and sparse high harmonics. There is no music stream.
- Every ninth active step, the mixer samples resident cover and nearby houses. Calls follow the tracked animal. Panning uses the camera heading. Each confirmed catch gets its own sound, including buffered inputs. The mixer uses a private random sequence and never writes to the simulation.
- For listening adjustments, start with `sound23::gain`, then `Mixer::air`, `body` and `world`. The sample library is independent of those controls.

[spu23.hpp](spu23.hpp) uses Tyra's bundled libsd and ps2snd IOP modules. The EE wrapper for `sceSdProcBatch` in this kit returns an error. Lark sends `PS2SND_ProcBatch` directly to the existing [IOP service](https://github.com/ps2dev/ps2sdk/blob/master/iop/sound/ps2snd/src/ps2snd.c) using its [libsd batch format](https://github.com/ps2dev/ps2sdk/blob/master/iop/sound/libsd/src/batch.c). A 32-word request holds a count and up to 15 operations. One packet can be in flight. Three new sounds at most share a key-on and take priority over gradual loop updates. Eleven event slots reserve their pitched tails. The retail path never waits for a reply during flight.

## Build from the preserved releases

Use Python 3.14 on Windows with the standard library. Set `$project` to the directory containing the following private inputs. The packed world, game assets, PS2 toolchain and BIOS stay outside Git.

| Folder under `$project` | Required files |
| --- | --- |
| `Etap18/Wydanie` | `surowe/programy18.zip` and `odtworzenie/zrodla17/odtworzenie.zip` |
| `Etap19/Wydanie` | `wejscie/wild.bin` and `src/{build19.py,talon19.hpp,birds19.inc,panel19.inc,wildlife19.inc}` |
| `Etap20/Wydanie_Kamera` | `src/{build20.py,flight20.hpp,instrument20.inc,rider20.inc}` |
| `Etap21/Wydanie` | `src/build21.py` |
| `Etap22/Wydanie` | `TyraX_H2_22_Merlin_PLAY-Q.iso` and `src/{build22.py,layout22.hpp,morph22.hpp,page22.inc,update22.inc}` |

From this directory, choose a short new `$work` path.

```powershell
py -3.14 -X utf8 -B build23.py $project $work --dvd
```

[build23.py](build23.py) expands the earlier source layers, reads the packed root and payload from Merlin, compiles the new game and inserts `bank/AIR.BIN` just before the original page stream. The ISO and ELF appear together in `$work`. Boot `TyraX_H2_23a_Lark_PLAY-Q.iso` directly. Rebuilding needs neither the previous FP32 disc nor a sound design environment.

## Optional probes

Use a separate `$area`, the PCSX2 profile `$ini` with a working local BIOS and the built `$image`. These tools reuse the earlier diagnostic scripts and stage 18 `surowe/narzedzia.zip`. Run serially. Only instrumented routes use HostFS and an ELF override.

```powershell
py -3.14 -B capture23.py $project $area $ini $image Flight
py -3.14 -B build23.py $project "$area\build\Trace" --trace
py -3.14 -B routes23.py $project $area $ini $image Trace
py -3.14 -B results23.py $project $area "$area\tables" Trace
```

The last command needs NumPy and the retained stage 22 `runs/Fix` and `runs/D51` traces. It compares matching active steps and checks the frame of each catch. `--only town` limits the route runner to one case. `--revisit` and `--paced` select the two short low-pass follow-ups. The capture uses PCSX2's internal recorder. Keep its temporary runtime and profile private.
