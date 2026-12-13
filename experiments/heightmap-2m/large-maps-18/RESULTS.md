# H2 stage 18 measurement record

**Partial success. Continue with Rush in PCSX2.** Rush adds 0.932 ms on average over C17c on the matched representative sample. In the paired rapid turns with trees, buildings and an active terrain cap, P99 leaves about 1.54 ms of the nominal period. There were still missed periods elsewhere, some short-range visual discontinuities and inherited terrain quality exceptions. This result does not establish physical PS2 performance.

## Scope and reproducibility

Branch `codex/h2-large-maps-biomes` starts at [draft #25](https://github.com/PmNz8/tyraX/pull/25) commit `bf9b09c2ed2fcbed56e925ab05ebc314f859456d`. The game inherits the queued PLAY-Q controller from `2c40729fc17fa9ceed2f8dd66fad13e467531850`. The historical timed C17c controls come from `445da66f5f93f7b1cfd1ec4dce27fb41ea142d15`. Additional camera pairs use matched driver code. No changes were made to the parent branch.

Use the [experiment guide](README.md) for reproduction. The release overlay is `f7cbfd464c3d0464c69e33ace7573cc3e9a97b8a`. The sealed source kit is `08bc2eab3dfa07240d9c7619c6295637acf2250f`. Generated world inputs, original art, ROMs, gameplay images and local configurations are excluded from this repository. A complete offline build requires the separate owner packages. The game reads the disc. Reproduction does not need a BIOS. Playback requires the owner’s local setup.

The [measurement table](results/optical18.csv) has one row for each of the 298 timed runs. The [summary](results/qualification18.json) also records the 52 additional geometry and evidence runs in the check count. Each series has a different scope. The 440-job primary schedule also includes untimed tasks. Do not add these populations together.

The offline rebuild used a new empty directory on the same host. The scripts regenerated the parent resources, the world, the program set and the mastered DVD without starting an emulator. The SHA-256 digests of the ISO, standalone executable, all 32 distinct program entries including the game, 11 machine-readable receipts and 14 regenerated files matched. Performance data are observations on the tested images. Rebuilding does not imply a repeatable schedule for the optical drive or the host.

The two regenerated discs also reached step 900 in separate PCSX2 boots with HostFS off. They used the emulator and profile from the offline kit and a separate local BIOS. Additional diagnostic runs on both discs repeated the spruce and shale tours. The RGBA buffers matched the original recordings at 3,160 of 3,160 steps. These checks are independent of the timing sample.

The [playback record](results/playback18.json) contains the sequence digests and the digests of eight selected frame pairs. All eight matched exactly. The offline `verify18.py --capture` check reads a raw RGBA example or the complete recording for one of these runs.

| Product | Bytes | SHA-256 |
| --- | --- | --- |
| Ordinary queued DVD | 1,688,090,624 | `3275b529167d2f03b22849df1b3369eade491b3a178ce7d03a48cab6415b3670` |
| ELF on that DVD | 4,421,704 | `67c43fdcb66c88fceb9c0875cd92a5676cb8cc861c55b9a366c2077a523b3bee` |
| Packed terrain and coverage | 1,683,128,320 | `f94b7f413a25fc6e16da26acf01f756ccdf7a511976aac9cd415eebe778b6558` |
| 8 m site records | 67,108,864 | `19ebee0ca4441c4ca710ea8f39ecea153a795ad922d7526d79a7c0a1a8cfbcb7` |

## Costs on the optical path

The benchmark uses PCSX2 2.8.2 at stock EE parameters and normal CDVD speed. Service time includes required synchronization. The wait for a scheduled presentation is separate. A late service exceeds 1001/60 ms. Loss counts missed display periods. A single service can lose multiple periods, and a short service can miss a deadline. The diagnostic runs read settings and write measurements through HostFS. They load the terrain and decoration pages from DVD. The independent game sessions below use the executable on the disc with HostFS off.

Aggregate rows retain all visible observations, including mismatches. Case rows use the established play window. Where the camera driver has a stationary 150-step lead-in, the case window starts after it. The two paired rows use the same step, camera, rider, capped cut, request and house list, with incoming animation state checked separately. Quantiles are taken over frames. Displayed values are rounded to the nearest 0.001 ms.

| Sample | Version | Frames | Mean | P95 | P99 | Max | Terrain over 10 ms | Late | Lost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Full scene, all visible | C17c | 185,510 | 7.195 | 9.867 | 12.648 | 45.166 | — | 13 | 15 |
| Full scene, all visible | Rush | 185,514 | 8.010 | 11.023 | 13.459 | 36.568 | — | 16 | 17 |
| Main routes | C17c | 115,262 | 6.973 | 9.219 | 10.333 | 45.166 | — | 6 | 7 |
| Main routes | Rush | 115,252 | 7.650 | 10.055 | 11.104 | 29.319 | — | 10 | 10 |
| 20 m/s | C17c | 4,744 | 7.052 | 8.309 | 9.346 | 33.075 | — | 1 | 1 |
| 20 m/s | Rush | 4,744 | 7.620 | 8.868 | 10.011 | 29.319 | — | 1 | 1 |
| 40 m/s | C17c | 2,374 | 7.887 | 9.282 | 10.228 | 11.451 | — | 0 | 0 |
| 40 m/s | Rush | 2,374 | 8.449 | 9.826 | 10.713 | 12.707 | — | 0 | 0 |
| Dense settlement | C17c | 1,260 | 8.696 | 9.990 | 10.426 | 11.172 | — | 0 | 0 |
| Dense settlement | Rush | 1,260 | 9.585 | 10.801 | 11.367 | 22.928 | — | 1 | 1 |
| Long flight at 20 m/s | C17c | 19,874 | 6.833 | 7.894 | 8.727 | 27.254 | — | 1 | 1 |
| Long flight at 20 m/s | Rush | 19,873 | 7.628 | 8.589 | 9.485 | 28.714 | — | 3 | 3 |
| Long flight at 40 m/s | C17c | 10,189 | 7.621 | 8.870 | 9.669 | 15.946 | — | 0 | 0 |
| Long flight at 40 m/s | Rush | 10,189 | 8.338 | 9.506 | 10.271 | 25.883 | — | 1 | 1 |
| Biome tours | C17c | 17,530 | 6.751 | 8.745 | 9.505 | 36.792 | — | 2 | 3 |
| Biome tours | Rush | 17,533 | 7.902 | 9.925 | 10.942 | 32.513 | — | 3 | 3 |
| Stress tours | C17c | 12,318 | 8.034 | 10.073 | 10.880 | 16.819 | — | 1 | 1 |
| Stress tours | Rush | 12,326 | 9.434 | 11.636 | 12.777 | 36.568 | — | 2 | 3 |
| Settlement rim | C17c | 9,925 | 7.975 | 10.223 | 10.793 | 16.136 | — | 0 | 0 |
| Settlement rim | Rush | 9,929 | 9.030 | 11.454 | 11.999 | 16.421 | — | 0 | 0 |
| Inhabited high turns | C17c | 6,343 | 11.068 | 13.846 | 14.663 | 16.955 | — | 1 | 1 |
| Inhabited high turns | Rush | 6,346 | 11.829 | 14.543 | 15.083 | 15.985 | — | 0 | 0 |
| Paired representative | C17c | 39,198 | 7.230 | 9.125 | 9.839 | 36.792 | — | 5 | 6 |
| Paired representative | Rush | 39,198 | 8.162 | 10.087 | 10.839 | 32.513 | — | 6 | 6 |
| Paired fast turns under pressure | C17c | 2,255 | 12.841 | 14.110 | 14.824 | 16.955 | — | 1 | 1 |
| Paired fast turns under pressure | Rush | 2,255 | 13.545 | 14.709 | 15.143 | 15.907 | — | 0 | 0 |
| Terrain only, all visible | C17c | 43,911 | 6.386 | 9.136 | 10.076 | 26.764 | 500 | 5 | 5 |
| Terrain only, all visible | Rush | 43,915 | 6.199 | 8.846 | 9.713 | 19.800 | 274 | 3 | 3 |
| Terrain only, high orbit | C17c | 1,056 | 6.469 | 8.958 | 10.937 | 14.891 | 39 | 0 | 0 |
| Terrain only, high orbit | Rush | 1,056 | 6.226 | 8.816 | 10.805 | 12.162 | 25 | 0 | 0 |
| Terrain only, NW at 20 m/s | C17c | 13,077 | 5.895 | 9.153 | 10.219 | 18.390 | 173 | 1 | 1 |
| Terrain only, NW at 20 m/s | Rush | 13,078 | 5.712 | 8.820 | 9.978 | 19.800 | 128 | 1 | 1 |
| Terrain only, NW at 40 m/s | C17c | 7,876 | 6.098 | 9.642 | 10.494 | 12.554 | 190 | 0 | 0 |
| Terrain only, NW at 40 m/s | Rush | 7,877 | 5.921 | 9.272 | 10.094 | 12.848 | 84 | 0 | 0 |

The representative comparison keeps 39,198 pairs. Its mean delta is +0.932 ms and its difference between P99s is +1.000 ms. P99 of the individual differences is +1.950 ms. The first two values are below the preselected +1.6 ms and +2.6 ms limits. This sample covers both speeds, the world tours and 23 normal biome routes. It excludes forced stress.

Across all Rush observations, 3,778 frames combined at least 50 individual tree submissions, one house, an active terrain cap and at least 6,400 submitted terrain triangles. Their mean, P95, P99 and maximum were 11.812, 14.550, 15.032 and 15.907 ms. None lost a period. Requiring at least 90 degrees per second on the eight designated canopy tours gave the 2,255 matched frames in the paired fast-turn row above. House submission does not prove a visible house.

The worst single full-scene service took 36.568 ms in the rapid turn. The ordinary alignment accounted for 25.34 ms. A repeat at the same state took about 11.34 ms. The long flight also includes a spike in the layer submission and fence window after stopping. Other episodes involve the base alignment. Attributing individual causes to emulation would require more evidence. No required wait was removed.

## Incremental rendering and data

| Rush population | Frames | Trees | Sprites | Spatial triangles | Batches | Prepare ms | Submit and fences ms | Total ms | Total P99 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All visible | 185,514 | 49.75 | 329.89 | 65.72 | 1.72 | 0.960 | 0.144 | 1.104 | 2.303 |
| Biome tours | 17,533 | 82.12 | 486.69 | 123.46 | 2.12 | 1.225 | 0.212 | 1.437 | 2.293 |
| Settlement rim | 9,929 | 113.65 | 314.01 | 161.40 | 2.21 | 1.017 | 0.317 | 1.335 | 2.335 |
| High turns | 6,346 | 166.37 | 349.40 | 3.64 | 1.03 | 1.174 | 0.046 | 1.220 | 1.732 |
| Cap with trees and houses | 3,778 | 177.54 | 408.54 | 2.41 | 1.02 | 1.253 | 0.048 | 1.300 | 1.735 |

The first four graphics columns are average submission counters. Occlusion, transparent texels and masking can reduce the visible result. The direct clock includes extra synchronization and overlaps with prior GS work. A separate single-switch diagnostic holds the extended disc and faster terrain code constant. In 12,905 matched steps on 16 selected routes it measured +1.445 ms average scene cost with the layer, versus 1.501 ms on its internal clock. These controls are excluded from the absolute timings.

| Resource in bytes | PLAY-Q | Rush | Increase | Increase budget |
| --- | --- | --- | --- | --- |
| EE process | 7,569,408 | 10,027,008 | 2,457,600 | 3,145,728 |
| GS peak | 2,886,656 | 3,281,920 | 395,264 | 458,752 |
| DVD | 1,614,776,320 | 1,688,090,624 | 73,314,304 | 100,663,296 |

Base terrain uses 4,188,909 bytes, leaving 310,418 bytes below its limit. Charging every new byte to the extended terrain and graphics account gives 7,674,605 bytes. The EE figure includes the full reserved stack and a conservative heap peak. The 20 MiB net target has 10,944,512 bytes left, separate from an 8 MiB project reserve. GS has 912,384 bytes remaining. The incremental GS cost includes the 512-square and 512 by 256 indexed sheets, their palettes and alignment.

In the visible full-scene sample, C17c issued 1,760 page reads for 32,440,320 bytes and Rush 1,828 for 41,443,328 bytes. Both had zero blocked moves. The 51 slots remain shared with the terrain. Selected page types grow from nine to seventeen sectors. The ordinary controller pulse counters do not identify page types, so those counters alone cannot establish byte volume.

## Landscape and screen evidence

On the authoring host, the measured placement and page build took 47.48 s with a private-memory high water of 3,848,036,352 bytes, including reading existing data. This excludes the parent build, model conversion, audit and mastering. The 4,096 by 4,096 site grid spans the full 32,768 m square. It contains 3,819,436 tree and snag choices and 7,895,947 occupied sites in total. Small plants use a second population of 33,957,132 occupied samples. Another 322 extended peak forms are resident independently of the page cache.

The generator samples the unlit material field, slope, relief and local spatial variation. A deliberately reversed exposure test changed 16,727,202 plot exposures without moving sites or changing habitat. Use the site at floor(X / 8), floor(Z / 8) and bits 28 to 30 for a future habitat query after checking map bounds. Bit 31 identifies reserved cells. The corresponding 512 m level carries these records with the original terrain data. Preserve an unknown state for unloaded pages. Do not infer habitat from visible objects, the current LOD or the brightness of a screenshot.

The range test masks selected contributions and measures the final GS output at 448 by 448. The value in each column is the median or maximum number of pixels with at least the specified absolute change in any RGB channel. All 13 forest directions are included. Some have no unobstructed view of a given band. These are counts of changed pixels. Recognition still depends on contrast and the shape they form.

| Forest band in m | Median ≥8 | Max ≥8 | Median ≥24 | Max ≥24 |
| --- | --- | --- | --- | --- |
| 600–1000 | 5,935 | 14,719 | 4,058 | 8,686 |
| 1000–1500 | 3,520 | 10,396 | 1,927 | 5,128 |
| 1500–1850 | 1,895 | 3,510 | 986 | 1,902 |
| 1850–2400 | 1,852 | 4,157 | 864 | 1,971 |
| 2400–3000 | 1,020 | 2,598 | 94 | 253 |
| 3000–4096 | 35 | 153 | 0 | 4 |

Stands are legible at 1–1.5 km in suitable valleys. Forest groups use 3,420 m as the outer setting. Alpha and size rejection end actual submissions earlier, around 3,158 m at most. A longer prototype added little on the skyline. Rock groups stop earlier still. The largest peaks retain the terrain horizon. At 3,805.5 m one peak contributed 16 pixels at threshold 24. Another view at 4,013.2 m contributed none at threshold 8. Of 86 single-house submissions across 45 house IDs, 81 changed pixels at threshold 8. The farthest qualifying example at 1,609.1 m changed a single column of four pixels. Such a trace is insufficient to identify an individual house.

Sampling, early exit and shape choices remain visible. Spatial models, crossed undergrowth and facing groups preserve a stronger close silhouette than the cheapest paths. The crown pattern can repeat from above, transitions can expose flat shapes, a large cluster can sink into a slope and a foreground branch can temporarily obscure the player. A visibility test with four matched images per sample found 6 of 2,706 cases hiding more than 5% of the reference dragon pixels. The largest loss in this every-third-step sample was 15.58%. The finer sample below found a larger loss on a neighbouring step. These findings apply to selected tours. Decorations do not have collision or AI.

## LOD, coverage and motion

An independent decode of the mastered disc covered all 1,376,256 far groups. Their source is the same site grid as the near objects. At the 128 m level, rounding counts up to multiples of four changed the density class of 2,801 of the 64,997 occupied groups. This has a visible tradeoff. For example, 679 groups of nine tree sites use the wider representation for twelve. Across 200,321 potential projections of these groups, median absolute error against the span of the tree bases was 5.41 px with the wider choice and 14.12 px with the narrower one. The estimate precedes occlusion and excludes crown shapes. It cannot establish the true pixel area.

The 7, 13 and 21 m distances for trees and large rocks are deliberate. Shrubs and small rocks make the last transition at 15 m instead. Instance size and a stable hash scale all three thresholds. The metric uses 3D camera distance to the anchor. Across 51 guest traces, all 93,818 individual submissions at 8,572 locations in 2,906 frames agreed with this rule at single precision. A double-precision calculation made one different decision, within 0.08 mm of a threshold. See the [distance census](results/thresholds18.json) and [trace audit](results/checkedLevels.json).

We captured 28 paired tours at every step and 19 at every third step. The 22,175 and 5,045 paired images respectively, plus additional views, yielded 28,128 camera and actor comparisons. All matched, including the saved animation pose during clip transitions. A match does not require the same order of terrain nodes. Frame readback affects the optical run, so these captures are separate from the timing data.

For a one-sample change we required the centre luminance to be at least 24 above or below all four neighbours, two on each side. Those neighbours had a range of at most 8, and so did all five samples in the other edition. Of 22,063 full-rate windows, 1,766 in Rush and one in C17c had an eight-connected region of 64 or more qualifying pixels. Of the 1,766, 1,682 occurred in turns of at least 90 degrees per second, excluding yaw reversals at the centre. Just 20 of the 10,823 windows with fixed view angles met this criterion. This also detects genuine motion across a clear background.

A fast pass above a tall spruce shows a real silhouette discontinuity. At `oak40` steps 350 and 351 the camera crossed the 22.42 m threshold for this tree. Removing only that tree in a separate build isolated a 140 px vertical jump in the tip. Three projection experiments reduced it to 14, 13 and 12 px. All increased the number of large luminance changes in the 120 by 158 px tip window. The best of the three on this measure still had 2,791 against 2,020. The cheaper release keeps a visible pop in exchange for less of a blurred crown before the switch.

The largest single-step event occurred at `warpturn` step 538. Removing one oak confirmed that an overhanging branch of the same LOD1 model crossed the camera. It altered the colour of 1,874 of 8,831 reference actor pixels by at least 8 in an RGB channel. All retained an actor contribution. An extra fade on crowns with the base behind the camera brought the largest group from 9,044 pixels to 11 here. Across seven tours it removed seven qualifying windows and introduced thirteen. In the separate 5,669 strictly matched timing pairs, mean service went from 9.657 to 9.751 ms. This option was also rejected.

Four tours were also captured at every step with and without the player in all three versions. The 3,410 matched sets included 11 steps with over 5% of the control actor pixels losing all measurable contribution in Rush. All were in the same settlement turn. At `marketspin` step 652 the peak was 1,775 out of 9,263 pixels, or 19.16%. The extra fade left the peak unchanged. It restored one pixel on each of two other steps. A zero RGB difference includes rounding effects. Foreground colour can also affect legibility while the actor still contributes to the pixel.

The same blue wedge appears beneath the slope in the C17c and Rush controls at `shale` step 335. All four recordings matched camera, actor, terrain order, request and buildings for 490 steps. A fifth run recorded the actual capped mesh. Its terrain set matched throughout and its order matched in 330 steps including the peak. With the eye 0.40 m above the slope, 2,972 of the 3,063 clear-colour pixels in the lower quarter mapped below the submitted surface on the near clipping plane. In both separate test builds, changing only the clip margin to bring that plane from about 0.35 to 0.25 m removed the entire wedge in that frame. At step 473 the same change also affected 23,387 Rush pixels outside the original clear-colour mask at a threshold of 8. The projected shell of a close LOD0 rock accounts geometrically for 22,217 of them. The shipping disc retains the original clipping rule.

For a single rock spire at `shale` steps 227 and 228, the eye moved from 26.48 to 26.37 m from the base. When the camera crossed 26.44 m, the game replaced one sprite with a 54-vertex LOD2 mesh. Omitting only the spire changed 15,924 pixels before the switch and 13,279 after it at an absolute RGB channel threshold of 8. The corresponding experiment on a nearby oak at `warpturn` steps 535 to 540 showed a contribution varying from zero to 74,802 pixels at the same LOD1 throughout. Large changes can also come from a branch crossing the camera.

We also compared two separate recordings of 19 tours within each version. One recorded every third frame, the other every frame. In each version 5,009 of 5,045 common steps matched exactly in RGBA and 5,004 had the same active terrain nodes and morph weights.

Both programs differed from their respective reruns at the same 36 steps. In all 36 the active terrain nodes or their morph weights also differed. With an absolute channel change of at least 24, only eight steps in C17c and seven in Rush contained any such pixels. In a separate set of 29 Rush comparisons the decoration counters differed but the buffers were identical. In 28 cases only the number of blocks and sites examined changed. At `thicket` step 333 the additional sprite for a distant stand made no difference to the final image. The time of page publication can vary when GS readback changes the schedule.

## Checks on retained behaviour

The 2 m finest terrain, 4,096 m horizon, 7,168 triangle cap, 192 nodes, 51 slots, existing update path, fog, lighting, AO, 236 buildings, three building LODs, camera and flight speeds remain. The mesh checks compare post-cut data. Across 3,459 sampled meshes, 96,031,628 edge comparisons found no disagreement and 19,454,955 submitted triangles had no unexpected colour, UV or seam mismatch. With matching poses on the first-motion alignment, 11,238,121 triangles in 1,754 frame pairs agreed in order. Other poses and different arrival times can produce different cuts.

The independent G95 check still failed in both versions in the deliberate pressure case, 115 samples in each of terrain-only and full-scene timing. The additional validation arm reproduced this. Both versions also missed once at perch step 528, with 2,185 of 2,304 reference hits correct. Do not count those repeated checks as independent terrain defects. Separate strict full-phase diagnostics do not replace the per-frame update test.

In the sampled terrain states, 221 building sites had support observations. All 952 in-frame point misses were behind terrain. None was an unresolved exposed foundation. In the 15,821 grounded poses of Rush, every reconstructed pose was within 5 mm of contact and none went below the ground. During flight the lowest reconstructed clearance was −0.917 mm. The previous animation state explained every one of the 121 differences in minimum clearance after aligning the starts of movement. It did not change any contact classification.

The 5.6 km out-and-back test evicted 82 pages and recovered all ten tracked start keys. Two phase-matched views reproduced their full RGBA buffers. A separate conservative test on all 185,514 visible full-scene frames found 2,678 potentially relevant absent coarse groups over 592 frames, the nearest at 2,819.6 m. In a separate controlled replay of one delayed page, the changed pixels fit a 44 by 9 rectangle. This is a known distant streaming limitation.

## Game disc with emulated controller input

Ordinary boot reached the 900-step check. The nominal-speed journeys used mapped keyboard messages to the test PCSX2 process, a standard-speed optical profile, PINE and HostFS disabled and no executable override. The retail path reports deferred summary windows. Only complete windows contribute here. These are different samples from the diagnostic full-scene distributions.

| Journey | Sessions | Intervals | Late | Lost | Movement requests sampled | Shortened | Neutral on held direction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rush long flight | 1 | 29,414 | 0 | 0 | 1,437 | 0 | 0 |
| Rush valley returns | 4 | 17,456 | 0 | 0 | 680 | 0 | 8 |
| PLAY-Q to the forest | 3 | 22,642 | 2 | 2 | 987 | 0 | 24 |
| Rush to the forest | 3 | 22,342 | 3 | 4 | 987 | 0 | 8 |

The three forest journeys per edition follow similar routes from spawn, over four kilometres to a landing and a short walk. One run per edition uses F8. The other four alternate the order of the editions. The journeys use real input paths and positions differ slightly between runs. Of the 4,021 held-direction checks across all journeys, 40 were neutral. All five eight-sample episodes began within one sample of the test window losing focus. Reissuing the key restored movement. The eight-sample duration reflects the test script’s retry rule. One other check missed held buttons after a successful mode change. The logs do not establish which part of the input chain lost the holds.

## Decision

We stopped qualifying Sorrel after 18 lost periods on the combined turns. A later Rush build failed a separate NW geometry check. We retained the failed run, corrected the register width for integer rounding and repeated qualification. Rush now reduces repeated terrain work and leaves room for future systems. Wider jitter, a larger mix of lower-resolution crowns and coverage closer to the horizon did not provide a convincing overall improvement. The remaining risks are rare late submissions, limited time in the busiest turns, GS memory for future content, near-camera foliage and the inherited terrain misses. Further game work should keep the old queued disc as a comparison and repeat the worst turns when adding actors.
