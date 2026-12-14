# H2 stage 20 · Kestrel PLAY-Q

Kestrel gives the dragon momentum on the 32,768 m square map from [Talon #27](https://github.com/PmNz8/tyraX/pull/27), revision `2f2fc8a9756b7ac0237a67e9ef6ce7466f023263`. Press and hold R2 to feel the downstrokes, release to glide, then bank into a turn or trade height for speed. See the [measurements and remaining limits](RESULTS.md).

![The right-hand flight instrument at takeoff, under power, diving and gliding](../../../docs/img/h2-kestrel-hud.png)

## First flight

Start in a hover. Hold R2 straight ahead for about five seconds. Watch the lower left for the gull and tap Cross when **POLUJ** appears. To approach the village, bank slightly right, ease the nose down, then release the stick. At speed, leave room to brake. In the training flight the approach from 35 m/s took 36 m.

| Input | In flight | On the ground |
| --- | --- | --- |
| Left stick or D-pad | Left/right banks, forward dives, back climbs | Turn, walk forward/back at up to 4 m/s |
| Right stick | Stick position sets the view angle on both axes | Same |
| R2 or Square | Hold for wing power, release for coasting | Hold through takeoff for a running start |
| L2 | Brake to hover | Hold to sidestep |
| R1 / L1 | Add climb or descent input | — |
| Triangle | Start or cancel the landing approach | Take off |
| Cross | Try to catch the marked animal | Same |

The camera eases toward the selected angle and holds it for as long as the stick stays there. After the dead zone, half travel looks 89° to the side and full travel looks 178° back. Vertical travel offsets the chase pitch by up to 36° up or 49° down, subject to camera limits and terrain clearance. Releasing either axis recentres just that axis.

The right meter shows horizontal speed, vertical input response and height above the ground. Normal flight stays between 5 and 96 m, with an automatic pullout near the ground. The landing sequence can go lower. The left meter starts at 72/100. Sustained level power averages about 0.44 units/s, clean gliding 0.042 and hovering 0.14. A climb costs an additional 0.019 per commanded metre. Exhaustion bleeds speed toward 11 m/s and limits climb demand to 5 m/s. Hunting, landing and takeoff remain available. Ground recovery adds 2.6/s up to 22 and removes exhaustion at 10. The four species retain Talon's rewards and reach.

## Integration and tuning

- [flight20.hpp](flight20.hpp) holds the shared stick input, flight state and `Tune` parameters. A phase pulse drives thrust, heave, wing motion and the HUD. Bank drives heading, followed by ground track. A separate damped camera arm follows heading. Free look never steers the animal.
- [rider20.inc](rider20.inc) blends the existing walking, hovering and powered poses. The wings spread in a glide. The tail tucks near touchdown. Low poses use the full set of 287 vertices against the emitted ground. [instrument20.inc](instrument20.inc) draws the new GS sprites.
- [build20.py](build20.py) overlays the preserved Rush and Talon sources. The camera, clip tests, fast terrain wedge and scenery projection share the lens angle. The optical stream and its integrity checks are reused. The disc has the regular controller path and queued PLAY-Q logging.
- [probe20.inc](probe20.inc) records input and motion only in a diagnostic executable. Prescribed tours retain their original camera and positions. The new manoeuvres feed the same integrator as the pad.

## Rebuild on Windows

Use Python 3.14 and the following private dependencies. The release build uses only the standard library. Point the first two arguments at the respective release roots. Use a short, fresh output path.

| Release | Files |
| --- | --- |
| Rush | `surowe/programy18.zip` and `odtworzenie/zrodla17/odtworzenie.zip` |
| Talon | `TyraX_H2_19_Talon_PLAY-Q.iso` and `wejscie/wild.bin` |
| Talon `src/` | `build19.py`, `birds19.inc`, `panel19.inc`, `talon19.hpp` and `wildlife19.inc` |

```powershell
py -3.14 -X utf8 -B build20.py $rush $talon $output --dvd
```

This creates `TyraX_H2_20_Kestrel_PLAY-Q.elf`, the matching ISO, and the expanded sources under `src`. A player needs the ISO alone. Discs, model data, SDK and firmware are kept offline.

### Optional measurements

Use a separate scratch directory. The instruments also need Rush `surowe/narzedzia.zip` and `surowe/pomiary18.zip`, Talon `pomiary/steps19.npz` and `src/{campaign19,fly19,dvd19}.py`, NumPy, and a local PCSX2 profile with a working BIOS. Set `$ini` to the profile file and `$disc` to the new ISO. The PCSX2 helper copies the selected BIOS into private scratch. Keep that folder out of version control.

```powershell
py -3.14 -B build20.py $rush $talon "$area\build\Kestrel" --trace
py -3.14 -B campaign20.py $area $rush $talon $ini $disc
py -3.14 -B compare20.py $area $talon "$area\measurements"
py -3.14 -B dvd20.py $area $rush $talon $ini $disc pad
```

Use `--only ridge` on the campaign for an isolated descent. [ridge20.py](ridge20.py) takes the same five paths as the campaign and adds a diagnostic visit to the normal entry scene followed by relocation. Its frames are kept separate. The short disc test sends keyboard events to its own PCSX2 window. `--boot` skips those events.
