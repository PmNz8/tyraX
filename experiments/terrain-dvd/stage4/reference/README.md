# Stage 4 terrain planner results

**Retain S2b as the default.** A fixed structural cache and resumable admission reduce planner peaks on the 1,024 m Skalna Dolina terrain. Five of seven captured views lose quality against the matched control. At both reversals the candidate leaves 6,495 native near pixels uncovered.

Both arms have 64 slots, a 3 MiB arena and the same two optical buffers. Each ran legacy, central, paced 20 m/s and paced 40 m/s from reset three times. The distributions below pool 62,988 post-start frames per arm. The report retains the twelve startup frames separately.

| Measured result | S2b control | Stage 4 candidate |
| --- | ---: | ---: |
| Planner P50 / P95 (ms) | 6.501 / 14.180 | 0.430 / 0.891 |
| Planner P99 / maximum (ms) | 22.387 / 43.213 | 0.964 / 1.105 |
| Full frame work above 10 ms | 13,899 frames | 24 frames |
| Peak submitted triangles | 20,544 | 19,608 |
| Persistent demand delivered within 30 frames at 20 / 40 m/s | 17 of 209 / 23 of 292 | 18 of 209 / 31 of 292 |

The pooled P99 and maximum pass the 1 ms and 2 ms limits. Candidate P99 is 1.032 ms at 40 m/s, 1.006 ms on cache misses and 1.029 ms on invalidation. The worst frame takes 18.582 ms, including 17.387 ms in `endFrame`. The P95 duration of 30 frames is about 500.5 ms on both paced runs.

## Optical quality

Each row uses the actual draw list captured with that view’s GS image and a native-height reference at the same camera pose.

| Camera / frame | S2b near-depth P95 (m) | Candidate near-depth P95 (m) | Missing near pixels, S2b / candidate |
| --- | ---: | ---: | ---: |
| central / 1088 | 0.5634 | 0.8890 | 0 / 0 |
| central / 1092 | 0.5623 | 0.8445 | 0 / 0 |
| central / 1096 | 0.5313 | 0.6792 | 0 / 0 |
| central / 1104 | 0.4473 | 0.4473 | 0 / 0 |
| central / 1696 | 0.5313 | 0.0001 | 0 / 0 |
| legacy / 1188 | 0.8382 | 3.8709 | 1,359 / 6,495 |
| legacy / 1980 | 0.8382 | 3.8709 | 1,359 / 6,495 |

Only central f1696 meets the 0.10 m near-depth and coverage requirements in the candidate. At the reversal below, pink marks reference pixels missing from the submitted surface. The archive includes the original 448 × 448 GS screenshots and the depth comparisons for both arms.

![Depth comparison at the first legacy reversal](../../../../docs/img/terrain-dvd-stage4-reversal.png)

## Progress, fault handling and memory

- In the last 120 stationary frames, historical Q2 changed cut 119 times. S2b and the candidate each held one cut. The candidate had zero exact steps, optical reads and queued variants in that window. After motion resumed at f1920, it first published at f2057 in the extended run.
- The host harness compared 138,932 completed decisions with uncached recomputation. All eight 8,192 m host histories completed. The extended optical fault test recovered all three failed reads at their original LBAs. Audited cuts remained balanced and covered the terrain.
- The terrain/no-terrain optical pair ran 29,460 frames per arm. Across 962 paired anchors, the charged peak was 7,666,026 bytes. Allowing 371,844 additional bytes for unattributed sections brings it to 7.666 MiB within the 8 MiB limit. The final stationary sample was 5,811,002 bytes.

## Reproduce or inspect the evidence

The complete replay from a clean Git clone on the same Windows PC rebuilt matching executables, all 24 timing discs and the ordinary ISO. It repeated host, fault, stop/restart, GS, RAM and free-flight checks in PCSX2 2.8.2 with HostFS disabled. The second timing campaign measured planner P99 / max of 22.580 / 43.219 ms for S2b and 0.964 / 1.119 ms for the candidate. The new optical captures regressed in 4 of seven views. At legacy f1980 the candidate measured 0.838 m with 1,359 missing near pixels in this repeat. The archive keeps both timing series and their optical captures. [Second-machine setup and commands](../PORTABLE.md)

```powershell
git clone --single-branch --branch codex/quadtree-stage4-repro https://github.com/PmNz8/tyraX.git
cd tyraX
```

Download and extract `measurements.zip`. Start at `report.md` for the decision, `details.md` for attribution and counters, and `game/README.md` to play the ordinary disc. The archive contains 524 files covered by its SHA-256 manifest. The compressed download is 27,315,448 bytes and its SHA-256 is `c29ebdf7fc1f1318f2ab3d383d49722550254b2c5bfbaca562756e01e74c6028`. [Download the reference measurements](measurements.zip)

- Playable ISO SHA-256 `ee0afc3bd641143f654cabc58dd851eb8d145de45b766aa51645fde77f7335ef`
- Embedded playable ELF SHA-256 `8312b35cefb050cbbeae74165a4cdeca86e4e10a7dcf743c5f4b4bf1ff89e34d`
