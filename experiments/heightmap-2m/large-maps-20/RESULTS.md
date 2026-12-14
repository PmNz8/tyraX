# Kestrel PLAY-Q · flight results

## Position-based look follow-up

The [stick test](results/camera.csv) held 10% horizontal input for 300 steps. The camera settled at 17.8° and stayed there. Half travel reached ±89°. Releasing one axis left the other active. A controller run on the updated DVD reached 178° and returned to zero, with both catches and no late or lost periods across 1,314 reported updates. The host test swept all 256 axis values. The original measurements below describe the earlier rate-based look build at `b2498a48`.

## Original campaign

**Keep the 34 m/s dive demand and the 60–64° lens for playtesting.** The 25 full-scene tours met the presentation target. One new high-speed descent missed one period. The narrowest full-tour margin was 0.419 ms. All figures come from PCSX2 2.8.2 with nominal EE timing, normal DVD latency and 448 × 448 rendering. Physical PS2 timing and player preference remain open.

## Motion and camera

- The quick drive prototype compressed the 10–15 m/s interval to about 0.13 s. More drag left the next version at 38.45 m/s after 10 s. The selected tuning reached 40 in 10.88 s, with 0.73 s for 10–15 and 4.15 s for 35–40. Releasing thrust took 27.96 s to get below 2 m/s and 30.15 s to stop. Braking from 13.7 m/s took 1.20 s.
- In the village a 20-step right input reached 34° bank while heading had changed by 3.9° and the ground track by 1.6°. The turn settled at 9.1°. Landing from 35.2 m/s took 2.87 s. Takeoff raised the wings before the dragon left the ground. A glide uses the open pose with a small drift.
- An unpowered descent increased speed from 33.8 to 40 m/s. Pulling back then traded 38.8 m/s at 5.38 m for 21.7 m/s at 38.3 m. The 50 m/s descent trial reached 49.72 vertically but cost a period on the ridge. The selected demand is 34 down and 19 up. Height follows terrain near the ground, so world vertical velocity can also include changes in terrain elevation.
- Across [12 input sequences](results/flight.csv) actual XZ displacement stayed at or below 39.99995 m/s. Peak 3D speed was 52.50 m/s. There were no motion denials, invalid reads, short protected prefixes or scenery overflows. The largest terrain versus page difference at the next contact was 0.0103 m. Pending requests include speculative pages. The low-pose support check applies through 9 m. The camera stayed at least 0.40 m above the emitted surface.
- A low orbit at a steep slope exposed a fast camera drop. Damping the return reduced the largest pitch step from 2.89° to 1.39°. Near the map boundary the camera rises over the last 21 m to preserve the arm. The edge of the finite map remains visible.

[Short lens trials](results/lens.csv) used the same 238 powered steps and camera inputs over a settlement. Varying the view changes the draw load. At 68°, keeping a fixed arm reduced the apparent size of the dragon. Full compensation brought the tail too close. The 54° view lost peripheral targets. The selected 45% compensation retains a modest sense of speed with a filtered lens and a level horizon.

| FOV at 40 m/s | Arm, m | Mean, ms | P99, ms | Mean terrain triangles | Mean buildings |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60° | 9.60 | 10.684 | 13.842 | 6,015 | 49.2 |
| 68° | 9.60 | 11.283 | 14.064 | 6,354 | 57.2 |
| 68° | 8.22 | 11.263 | 14.050 | 6,337 | 57.3 |
| 54° | 10.88 | 10.289 | 13.330 | 5,764 | 45.2 |
| 64° | 9.27 | 10.950 | 13.942 | 6,174 | 53.6 |

## One final campaign

[Frame service](results/comparison.csv) includes required waits before the blocking flip. Late counts service above 1001/60 ms. Lost periods use the interval between presentations. Paired samples share the prescribed view, step, XZ, height, yaw, 60° lens and counts of terrain triangles, buildings, trees, vegetation vertices, stone vertices and drawn animals. Heavy samples require 6,400 or more terrain triangles, 50 or more trees and at least one building. The Talon baseline uses archived steps. Separate flight rows cover the exact requested stick durations after entry.

| Visible sample | Frames | Mean ms | P95 | P99 | Max | Late / lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Talon full | 24,610 | 9.013 | 13.518 | 14.763 | 16.195 | 0 / 0 |
| Kestrel full | 24,608 | 9.061 | 13.613 | 14.855 | 16.264 | 0 / 0 |
| Talon paired | 24,586 | 9.013 | 13.520 | 14.764 | 16.195 | 0 / 0 |
| Kestrel paired | 24,586 | 9.062 | 13.615 | 14.855 | 16.264 | 0 / 0 |
| Talon heavy paired | 2,303 | 11.836 | 14.830 | 15.282 | 16.195 | 0 / 0 |
| Kestrel heavy paired | 2,303 | 11.931 | 14.937 | 15.381 | 16.255 | 0 / 0 |
| Talon four canopy turns | 3,175 | 12.221 | 14.946 | 15.538 | 16.195 | 0 / 0 |
| Kestrel four canopy turns | 3,175 | 12.309 | 15.042 | 15.627 | 16.264 | 0 / 0 |
| Talon terrain only | 8,479 | 6.721 | 9.264 | 9.812 | 16.382 | 0 / 0 |
| Kestrel terrain only | 8,479 | 6.707 | 9.272 | 9.848 | 16.284 | 0 / 0 |
| New manoeuvres | 9,727 | 8.406 | 11.345 | 12.735 | 17.219 | 1 / 1 |
| New descent ≥20 m/s | 702 | 9.048 | 11.705 | 12.162 | 17.219 | 1 / 1 |

The input and camera control block averaged 0.0365 ms in new flight. Both full tours started 255 DVD reads for 5,928,960 bytes. The manoeuvres started 118 for 2,600,960 bytes. Full-scene loading and preroll had 28 late updates and 30 lost periods, versus 31 and 32. Only the deliberate fault case had an invalid read. Terrain-only service exceeded 10 ms in 53 steps versus 54. The terrain quality policy, optical data, 2 m finest grid and 4,096 m horizon remain in place. The earlier G95 stress exceptions remain open. No independent new G95 certification was run.

### One lost period

At [ridge command 230](results/exceptions.csv), no read began or finished. The first alignment took 0.128 ms. Later work, including the vegetation pass with its own fence, took 6.468 ms. A [focused replay](results/ridge.csv) first visited the ordinary spawn and then relocated to the ridge. All 632 camera states and FOV values matched. At command 230 both runs drew 6,736 terrain triangles, 53 buildings and 587 sprites. Later work fell to 0.512 ms and total service from 17.219 to 11.278 ms. Peak replay service was 12.717 ms. PCSX2 logged microVU1 PC `27e8` early on normal entry and later in the isolated start. This is consistent with a first-use effect. The log does not isolate its cost or establish a hardware cause. The original miss stays in the distribution.

## Release disc

An isolated PCSX2 profile booted the ISO directly with HostFS disabled. The keyboard mapping exercised both sticks, both thrust bindings, brake, landing, walking, takeoff and Cross. The gull was caught at 8.5 m and the hare at 6.9 m. Look reached 163.1° and returned to zero. Closed telemetry windows covered 1,314 updates, 12.242 ms peak, zero late or lost, and queue depth 7 of 32. Separate stick tests caught a boar at zero energy, missed an out-of-range tap and recovered from exhaustion by walking and resting.

The playable ELF loads 9,330,700 B. Adding the full 131,072 B stack and 782,324 B peak heap gives 10,244,096 B EE, up 36 KiB. This leaves 10.23 MiB of the 20 MiB net budget and the separate 8 MiB reserve. GS stays at 3,281,920 B with 891 KiB free. Core terrain stays at 4,188,909 of 4,499,327 B. Trace buffers are diagnostic only. The 1,688,231,936 B ISO moves the preserved world by ten sectors to LBA 2491. A clean rebuild reproduced both ELF and ISO SHA-256 values and booted into hover.

Remaining limits include the terrain timing outliers, short foliage transitions and Talon's ability to catch through props. The controller checks used automated input. The first human playtest should focus on coast length, braking distance and camera return.
