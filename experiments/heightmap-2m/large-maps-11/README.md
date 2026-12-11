# H2 stage 11 · stable entry and placement

![Entry panel from a GS readback](docs/img/entry.png)

Continue with **play**, policy 10, flags 799, entry 3 and the original 170 sites / 16 submissions. The [release DVD](results/play/disc.json) boots without HostFS or an external ELF. Its first panel appears at 1530.21 ms from program entry and the first world at 3031.72 ms. The [boot trace](results/play/disc/boot.txt) reaches frame 900. Control was scripted through the same decoded pilot function. A human controller and physical PS2 remain untested.

See the [full measurements](RESULTS.md), [restore and play instructions](RESUME.md), [per-build sources and launch index](results/SOURCES.json), [22 exact rebuilds](results/rebuilds.json) and [serial schedule](results/schedule.json). All 137 launches used the pinned PCSX2 profile. Exclude capture, witness and allocator builds from timed statistics. The original stage 10 handoff remains at 072a70b435a74080ac5d60215a78918541ab5d25.

## What changes during entry

The [entry latch](entry.hpp) starts only at launch or an explicit relocation in the chase view. Keep the requested contact page first. During preparation order the rest of the current list from coarse to fine by optical offset. Continue submitting the world and stepping M1 under a simple untextured GS panel. After safe contact, full phase on all planned cells intersecting 192 m and at least 95% of the planned count active, reveal the scene. The external ray observer still measures the original geometric threshold separately. Movement resumes on the following update. Ordinary flight and cache churn cannot reopen the panel.

| Cold walk | Geometric passes | Continuous from | First movement |
| --- | ---: | ---: | ---: |
| [Stage 10](results/entry/base/start-new_10_1_3.json) | 112 / 220 | 108 | 20 |
| [Hold and fixed sites](results/entry/gate/start_10_1_3.json) | 124 / 220 | 96 | 98 |
| [Add optical ordering](results/entry/sweep/start_10_1_3.json) | 143 / 220 | 77 | 92 |
| [Selected release timer](results/entry/live/start-new_10_1_3.json) | 143 / 220 | 77 | 92 |

The first panel test showed only its background, so the final release uses explicit GS sprites. The cold scripted walk reaches sustained geometry at 1955.76 ms instead of 2472.95 ms. Movement shifts from 1004.81 to 2206.01 ms. All 129 exposed updates pass. The first height still arrives around 788 ms. The withheld zone reaches the geometric threshold 150 ms later, with 735/805 raw and 726/726 shown passes. Its idle camera and actor stop moving with the ground after reveal. A [replaced destination](results/entry/live/relocate_10_1_3.json) stays hidden and its late completion cannot install. The deliberately delayed fault test costs 330 holds over 430 steps. The [motion log](results/motion.json) records each block, cause and duration.

## Building and camera checks

Each building uses a fixed FP32 height derived from its centre on the original 2 m grid. The renderer reuses geometry by site, offset and height. The 680-byte table sits after the unchanged private scene. Foot contact and the camera still follow the published triangles. Site 143 shifted by 1.652 m in a single update in the old withheld entry. [Placement](results/placement/live/blind-new_10_1_3.json) now has zero adjacent, cumulative and return drift. The largest exposed difference between a centre and displayed terrain in the primary timing checks was 0.229 m at 147 m. None of the 1,243,279 tested base points cleared the ground. The separate 250-site pivot reaches 0.293 m at 159 m. Sampling a footprint cannot prove every point on a wall.

All 38 [depth-visible sites](results/pixels.json) on the 40 m/s capture reach four pixels on the same sampled update. Site 32 previously had one isolated early pixel at 156 m. [Frame comparisons](results/gs.json) keep both byte identity and comparisons after sorting the published keys. Do not use readbacks as a timing source. The [camera checks](results/camera.json) and [slope fits](results/support.json) separate real low poses, flight and out-of-range pitch. The pressure script still loses the actor at steps 444–459 below the controller range. The edge fit differs by up to 0.000552 m in the independent FP64 reconstruction. The [terrain witnesses](results/coverage.json) stay within 0.0001 m. The −37° control remains 800/800 geometric and 206/800 full phase, with a 488-step phase gap.

## Cost and remaining risk

| Full scene | Control mean ms | Selected mean ms | Selected late / N | Lost |
| --- | ---: | ---: | ---: | ---: |
| Short 20 | 7.341 | 7.215 | 0 / 7116 | 0 |
| Short 40 | 7.964 | 7.821 | 1 / 3561 | 2 |
| Long 20 | 7.032 | 6.971 | 0 / 39110 | 0 |
| Long 40 | 7.580 | 7.508 | 0 / 19738 | 0 |

Short flight uses the same published nodes and phases in a different order. Long timing includes every controlled frame. Geometry covers 523 and 489 controlled samples per pass respectively, plus preparation. All sampled installations, turns and return sections passed. Terrain alone exceeds 10 ms in 3/4744 controlled updates at 20 m/s and 0/2374 at 40 m/s. Its warmup costs more. See the [separate terrain account](results/terrain.json).

The [minimal process](results/memory.json) peaks at 6,254,592 bytes including all 128 KiB of stack. This is 45,056 bytes above the previous release and 86,016 below the allowed ceiling. Terrain charge is 4,035,328 bytes, including shared reserve. GS residency stays at 2,998,272 bytes. The larger scene peaks separately at 6,279,168 bytes.

A controlled short flight at 40 m/s takes 42.936 ms at its peak, including 34.787 ms in align3D. Neither the primary long pairs nor the one additional split pair per speed reproduced a late flight frame. The [split trace](results/fences.json) retained the same barriers. Its maximum FINISH wait in controlled flight was 3.106 ms. The rare cause remains unresolved. [Incidents](results/incidents.json) and the surrounding records in results/tails preserve the pre-flip work, VIF drain, GS call, both releases, endFrame and actual interval. The panel is inside the final release bracket on hidden updates. The [isolated timer](results/meter.json) measures about 0.008 ms for the submission.

Keep both drafts unmerged. The local analysis archive includes the private scene and the playable build. The master, optical pages, tools, BIOS, emulator and video files remain external. The public draft contains code, source snapshots, timing and validation data and the untextured panel image.
