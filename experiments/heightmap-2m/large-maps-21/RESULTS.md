# Cirrus · altitude decision

**Keep the 256 m ceiling for playtesting at 60 FPS.** Matching the views showed lower tail cost at the ceiling. At 176 m the terrain exceeded 10 ms more often during turns. Four full-scene updates missed one presentation each. Hardware timing remains open.

## Matched views and flight

PCSX2 2.8.2 ran with nominal EE timing, MTVU on and normal optical latency. [Routes](routes21.py) hold XZ, speed, yaw, pitch and 60° FOV equal over 480 inputs each above a forest, village and slope. All 1,440 terrain triangle counts matched at 96 m. The second moving pair, starting at 96 and 256 m over snow, matched all 740 XZ positions, speeds, angles and lens settings. The height difference stayed within 0.001 m of 160 m.

| Full scene | Frames | Mean ms | P95 | P99 | Max | Late / lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kestrel 96 m | 1,440 | 9.193 | 14.330 | 15.421 | 16.318 | 0 / 0 |
| Cirrus 96 m | 1,440 | 9.197 | 14.358 | 15.478 | 27.480 | 1 / 1 |
| Cirrus 176 m | 1,440 | 9.332 | 13.864 | 14.619 | 15.508 | 0 / 0 |
| Cirrus 256 m | 1,440 | 8.282 | 11.407 | 12.112 | 13.082 | 0 / 0 |
| Kestrel snow | 740 | 9.600 | 13.636 | 14.488 | 15.315 | 0 / 0 |
| Cirrus snow | 740 | 9.103 | 13.002 | 13.761 | 25.425 | 2 / 2 |
| Cirrus continuous takeoff area flight | 2,924 | 7.789 | 9.930 | 10.998 | 12.579 | 0 / 0 |
| Cirrus visible regression | 16,063 | 8.910 | 13.652 | 14.868 | 27.480 | 4 / 4 |
| Cirrus entry and preroll separately | 1,798 | 8.600 | 13.016 | 15.719 | 22.444 | 6 / 5 |

[Service](results/times.csv) includes required waits before the blocking flip. Late counts service above 1001/60 ms. Lost counts excess periods between flips. Rows overlap. The regression combines the matched Cirrus views, ten input sequences and three existing optical tours. The single held command on the prescribed 40 m/s tour came from the existing admission gate. [Control inputs](results/flight.csv) had no held moves, short protected prefixes or invalid reads. The largest next-contact discrepancy was 0.0764 m or less.

**Terrain only** averaged 7.408 ms for Kestrel at 96 m and 7.419 / 7.548 / 6.449 ms for Cirrus at 96 / 176 / 256 m. Corresponding counts over 10 ms were 201 / 200 / 322 / 12 per 1,440. Of the 322 at 176 m, 319 occurred while panning. Across 10,708 terrain steps there were 767 over 10 ms, three late and four periods lost. P95 was 10.570 ms, P99 12.262 and max 42.488 including 34.598 ms at the fence.

[Submitted triangles](results/mesh.csv) in a downward forest view fell from 7,058 to 5,153. The longest horizontal span was 2 m on 4,465 triangles at 96 m and at least 4 m on every triangle at 256 m. [Scenery](results/scene.csv) grew from 159 to 226 groups on average while individual trees stayed near 117. The 192-grid plan cost 0.584 to 0.640 ms to choose. Packing fell from 2.516 to 2.015 ms. Visible reads fell from 28 to 17. Missing wildlife queries at the slope fell from 630 in both 96 m builds to 206 at 176 m and zero at 256 m. No large coverage loss was apparent during flight. The short foliage transitions and earlier G95 limits remain.

## Targeted correction and exceptions

- At 176 m, command 104 over the village installed a page and packed a saturated cover twice. With 12 new grids, room to add more, a steep view and altitude above 96 m, the existing cost index can now start one step earlier. The estimated increment is half a batch of 96-face refinements, bounded by free slots. Service fell from 16.721 to 14.179 ms. Draw counts, poses and DVD events matched across 480 steps. This was the only new trigger in the recorded routes. The table substitutes just the affected full-scene and terrain runs, keeping other results from the single campaign.
- [Four misses](results/exceptions.csv) remain. A 96 m village frame spent 20.970 ms at the fence. Two isolated snow frames at 256 m spent 6.672 and 12.838 ms there. One descent at 20.36 m spent 7.390 ms in scenery submission including its fence. No optical transfer started or finished in those frames.
- In [focused controls](results/checks.csv), snow command 138 reproduced on standalone starts including terrain only. Disabling MTVU in the initial height-only prototype cut that frame from 19.472 to 13.367 ms. Visiting the ordinary spawn before relocation on the normal profile brought both snow frames to 13.701 and 12.842 ms and the descent to 9.400 ms. Camera states matched throughout. Counts matched on those three commands. The earlier microVU1 `1b50` cache entry after ordinary spawn is consistent with a first-use effect. The tests do not establish hardware causality.

## Population and DVD

[All 245,883 homes](results/birds.csv) kept their species, XZ, radius and scale. The 180,347 low homes retained their height. The 65,536 wider circles include 7,274 centred at 180 m or above. No birds were submitted in the three fixed 256 m sweeps. Birds did appear during moving summit flight. [Catches](results/hunt.csv) included a gull at 196.73 m and a raven at 199.31 m. The host selector check exercised both resident and replaced entries at the 84 s return boundary.

The final disc moved the unchanged world from LBA 2491 used by the diagnostics to 2492. HostFS and ELF override were off. The disc reached 256 m, caught the low gull and hare, dived, levelled and landed. Closed windows covered 3,014 steps, peak 12.341 ms, zero late or lost and queue depth 7/32. A clean rebuild matched both digests and booted into hover.

The loaded segment grew by 1,024 B over position-look Kestrel. With the full 128 KiB stack and the larger historical heap allowance, EE totals 10,245,376 B within 20 MiB net plus the separate 8 MiB reserve. Core terrain stays at 4,188,909 of 4,499,327 B and GS at 3,281,920 of 4,194,304 B. Page capacity, the 7,168-triangle limit, 32,768 m square map, 2 m grid, 4,096 m horizon, 448 × 448 output and 60–64° lens are unchanged.
