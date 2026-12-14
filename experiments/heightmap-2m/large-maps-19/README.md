# H2 stage 19 · Talon PLAY-Q

Talon lets the dragon spend energy in flight and hunt moving wildlife on the 32,768 m square Rush map. This standalone PS2 experiment builds on [Rush #26](https://github.com/PmNz8/tyraX/pull/26) at `99e3b37d16a9c5193bb5d0c06d5d02f83fabdb5b`. The [measurements](RESULTS.md) cover the optical game, the diagnostic runs and their limits.

![Three HUD states from the same flight. A gull at 11 m, the Cross prompt and the resulting 26 energy gain.](../../../docs/img/h2-talon-hud.png)

## Play

Fly straight ahead from the initial position at normal speed and altitude. Watch for an amber marker over a gull. The lower left shows its distance and any height correction. When the marker turns mint and **POLUJ** appears, tap **Cross**. The glints and the amount credited to the energy bar confirm a catch.

| Control | Action |
| --- | --- |
| Left stick | Move forward, back or sideways |
| Right stick | Turn or pitch the camera. Hold L2 to look independently |
| R1 / L1 | Climb or descend between 5 and 96 m in flight |
| Triangle | Land, walk at 4 m/s or take off |
| Square | Toggle normal and fast flight at 20 and 40 m/s |
| Cross | Attempt one catch. A tap can lead the encounter by 0.31 s |

The dragon starts at 72 out of 100. Hover, normal motion and fast motion cost 0.135, 0.345 and 0.61 units/s. At zero the dragon can still fly at 11 m/s, climb at 6 m/s, hunt and land. Contact with the ground restores 2.6 units/s up to 22. Reaching 10 removes exhaustion. A hare gives 24, a boar 42, a gull 26 and a raven 32, capped by the available space. Reach is 8.6 m for mammals and 9.8 m for birds in three dimensions. There is no line-of-sight test against props. One catch per second is possible.

## Integration

- `build19.py` applies checked substitutions to the archived Rush translation units. The optical stream, terrain selection, lighting, settlements, camera, plant budgets, 448 × 448 buffers and queued PLAY-Q logging remain in place.
- `birds19.inc` samples the installed 8 m habitat cells on 512 m pages. An unavailable page leads to a retry. Each of three spatial grids retains copies in an 8 × 8 ring. The game visits at most 25 ground, 25 lower air and 9 upper air cells. The stable identity includes the layer and world coordinates. Motion, LODs and the 84 s suppression timer share active game time. A 128-entry ledger outlives the page and the ring, until the session ends.
- `wildlife19.py` bakes two rigged meshes per species into a private, palette-coloured pose library. `wildlife19.inc` interpolates the poses, handles nearby footprints, and sends up to 1,100 faces in a single untextured GS packet before translucent vegetation. `talon19.hpp` samples the actual ground triangles, selects the target and applies energy changes. `panel19.inc` draws the instrument with GS sprites.
- `test19.inc`, scripted controls and the large telemetry buffer are compiled only into the observer. The ordinary DVD reads the controller and plays without HostFS.

## Rebuild on Windows

Use Python 3.14 and the private inputs below. The game build needs only the Python standard library. Point `RUSH` at the preserved stage 18 release containing these three files.

| File | Reused contents |
| --- | --- |
| `TyraX_H2_18_Rush_PLAY-Q.iso` | Disc header, unchanged PAGES.BIN and its digest |
| `surowe/programy18.zip` | Generated play18 sources, link settings, materials, actor and plant data |
| `odtworzenie/zrodla17/odtworzenie.zip` | Frozen EE compiler, SDK and Tyra kit |

Run the following command from this directory. Use a short, fresh output path and supply the stage 19 private `wild.bin`. It produces `TyraX_H2_19_Talon_PLAY-Q.elf` and `TyraX_H2_19_Talon_PLAY-Q.iso`.

```powershell
py -3.14 -B build19.py $RUSH $WILD $OUT --dvd
```

An optional authoring path uses `py -3.14 -B wildlife19.py $MODELS $WILD` with NumPy and Pillow. It expects matched single-rig, palette GLBs under `<species>/<species>_LOD{0,1}.glb` for Rabbit, Boar, Gull and Raven. The packer is specific to those assets. The game, assets, BIOS, emulator profiles and dumps stay outside the repository.

### Optional measurements

Use a separate private scratch area. The scripts use the preserved `surowe/narzedzia.zip` PCSX2 profile, the BIOS selected by a local INI and the historical tables in `surowe/pomiary18.zip`. The isolated emulator data directory includes a local BIOS copy and must stay private. `dvd19.py` sends key events only to the window owned by its own process. `campaign19.py --only` selects individual cases, for example `charge` or `eviction`.

```powershell
py -3.14 -B dvd19.py $AREA $RUSH $INI $ISO pad
py -3.14 -B build19.py $RUSH $WILD "$AREA/build/Talon" --arm canopy18
py -3.14 -B campaign19.py $AREA $RUSH $INI $ISO
py -3.14 -B compare19.py $AREA $RUSH "$AREA/tables"
```

These commands are independent of the release rebuild. The camera harness saves the same service and presentation fields as Rush plus the 56-field `H19.bin` stream decoded by `compare19.py`. `survey19.py` samples selected habitat pages directly from the parent disc.
