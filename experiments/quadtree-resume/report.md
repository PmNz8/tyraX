# Stage 3 reproduction on the second Windows PC

The recovered inputs reproduce the published large-world and captured-checkpoint host results for S2b and S3b. The archived Stage 3 diagnostic and playable game both booted from the emulated optical drive on the second PC. A locally compiled DVD timing baseline requires the instrumented game project.

## Decisions

| Question | Status | Evidence |
|---|---|---|
| Has Stage 3 been reproduced? | **ZABLOKOWANE** for a fresh PS2/DVD baseline. | Host replays, route generation and six optical controls succeeded. Eleven original files in each game’s `inc` and `src` directories are still missing. |
| Did a new planner improve performance? | No optimization run. | The instruction requires a confirmed fresh same-slot baseline before profiling or changing the planner. |
| Does the complete system qualify? | Historical S3b **FAIL**. New build unassessed. | The archive exceeded the work and RAM limits and missed the image and detail targets. No fresh EE build reached the qualification campaign. |

## What blocks the source build

The PR2 editor regenerated both the height header and the camera inputs. With the game files extracted from the disc, 66 of 77 paths under `inc/` and `src/` in each frozen project match their published digests. Both projects also have 27 historical object entries. The source builder recompiles these objects. Of 105 selected paths from the original native scene and its camera and instrumentation tools, 90 were recovered. This includes the material definition, the shipped indexed texture, the heightfield and all six camera files. The original source PNG has a different published digest from its shipped texture. [File-by-file recovery](reconstruction.json)

The compact packer's source explicitly copied only the heightfield from the scene directory. Its two Stage 1 visual overlays and the Stage 2/3 diagnostic tarballs contain later overlays or finished executables. The Stage 2 and Stage 3 Git bundles are incremental quadtree experiment commits. The original scene descriptor, build-settings file and instrumented game loop are recorded by digest. The ordinary PR2 donor lacks the measured `startFrame()` hook at the insertion site. Applying the unmodified S3b overlay to it stops with `Expected one frozen source anchor:     startFrame();`. The stage requires the original row, memory, route and clock data used by `qdvd_stats.hpp`. A successful stock game build does not supply these.

The fastest recovery from the old PC is the two source trees under `%TEMP%\tyra-editor-test\s2` and `s2final`. The following eleven relative paths are sufficient additions to the partial reconstruction. Only `inc/scene_data.hpp` and `src/terrain_game.cpp` have different digests between the two projects. This makes thirteen distinct file contents.

| Files still needed from each project | Use |
|---|---|
| `inc/stage2.hpp`, `src/terrain_game.cpp` | Native diagnostic clock, row and memory types, route and fixed-pose sampling, frame/drain ordering, and the measured or playable main loop. |
| `src/gen/game_physics.gen.cpp`, `inc/terrain_game.hpp`, `inc/game_runtime.gen.hpp` | Terrain lifecycle and render hooks, generated game declarations and native physics integration. |
| `inc/scene_data.hpp`, `inc/terrain_config.hpp`, `src/gen/scene_objects.gen.cpp`, `src/gen/flow_graph.gen.cpp` | Measured/playable scene settings, terrain configuration, player/object initialization and scene behaviour. |
| `inc/live_pad.gen.hpp`, `src/gen/live_debug.gen.cpp` | Original input interface and the source on which the recovered optical fallback guard operates. |

The same files can be extracted from `buildkit/inputs.tar.xz` (SHA-256 `74a06de9b9757f6fb70e8a9a23fbca82c7aa4001ccedce93add3705d07f0b505`) inside the full quadtree Stage 1 kit. For an editor-level reconstruction, the earlier **native** `build-terrain-stage3.zip` contains `reference/scene/t2m.tyra`, `reference/scene/stage2-build-settings.json`, the editable material texture and `repro/stage2-tools/`, including `stage2.hpp`, `instrument.py` and `build_game.sh`. The missing paths have SHA-256 entries in the linked inventory. The finished diagnostic ELF and its thin symbol file suffice for the published optical control. Their contents do not include the C++ bodies or these editable scene files.

## Archived optical controls on this PC

PCSX2 2.8.2 booted the six control discs from `cdrom0:`. Each rebuilt ISO matched its historical SHA-256 and the live entry bytes matched the ELF in that disc. PINE used each archived ELF's matching symbol file. The benchmark profile used D3D11 1×, EE cycle rate/skip 0, MTVU on and the original synchronization settings. The local adapter is Intel UHD 730, compared with GTX 660M in the archive. Other profile differences were the temporary paths and PINE port. The shipped playable ISO also booted. Its ten-second sample reached frame 209, with three 64 KiB reads, nine publications and zero CRC errors. [Control receipts](archive-controls.json)

| Archive-ELF observation | Historical | Same ELF on this PC | Difference | Explanation |
|---|---:|---:|---:|---|
| Cold, S2b and S3b, eight frames each | 1 read, 32 submits, 1 publication | Same on both | 0 | All data came from the emulated optical image. No CRC failures. |
| Ready, S2b and S3b, eight frames each | 40 submits, 2 publications | Same on both | 0 | Archived warm-group sidecar. Each arm's cumulative read count was one. |
| Fault, S2b, 720 frames | 17 reads, 1 CRC failure, 23 publications, 6,640 submits | 17, 1, 23, 6,656 | +16 submits | Node 5 was ready at f61 and published at f72 on both machines. |
| Fault, S3b, 720 frames | 17 reads, 1 CRC failure, 22 publications, 6,926 submits | 17, 1, 22, 6,874 | −52 submits | Readiness/publication for node 5 moved from f58/f69 to f59/f70. |

The original stream analyzer verified coverage, balance and the cost of the submitted geometry on every reported cut in the six controls. Both fault runs recorded two failed optical completions and three retries, as in the archive. Frame and memory log losses were zero. There was no physical PS2 measurement.

## Archive comparison

Historical figures come from `recovery/stage3-report.md` and `recovery/stage3-repro.md` in the verified recovery ZIP. The primary loop includes waits other than the separately measured paced presentation stall. The rich and GS observations each use their own draw sets.

| Measurement | Historical | New baseline | Difference | Explanation |
|---|---:|---:|---:|---|
| Host replay from the Q2 witness | Six cases per slot count | All twelve raw traces and needs logs match | 0 | Same captured Q2 starting state and full 780-frame host paths. |
| Native reference poses and draw/build/keep windows | 23,163 rows across four routes | Same CSV, byte for byte | 0 | Compiled original route sampler and verified regenerated height table. |
| Large-world published counters | 16 configurations, 11 fields each | 176/176 fields matched | 0 | Both radii (4000/4096 m), altitudes (30/500 m), availability delays (0/6 frames) and slot limits. |
| Large-world stationary surface / restart publications | One final signature, S2b 4–7, S3b 13–24 publications | Same | 0 | Every host case ran from the root over the complete 1280-frame route. |
| S3b worst legacy loop / selection / preparation / endFrame at f9595 | 103.837 / 103.018 / 0.155 / 0.473 ms | Pending | — | Requires cold EE/DVD replay. |
| S3b work median, legacy / central | 14.72–15.59 / 15.29–16.66 ms | Pending | — | Three fresh boots per route. |
| Separate renderer spike, legacy-1 f1188 | endFrame 25.577 ms in a 36.087 ms loop | Pending | — | Measured independently of the worst selection frame. |
| S2b/S3b EE optical stop and restart | Both stable over last 120, 3 restart publications each | Pending | — | Historical Q2 alternated between 52 and 55 leaves. |
| S3b seven camera views | 4/7 rich, 5/7 GS | Pending | — | Both historical reversals failed near coverage. |
| S3b persistent needs delivered by frame 30 | 32/209 at 20 m/s, 43/292 at 40 m/s | Pending | — | Requires independent targets and complete denominators. |
| S2b RAM including renderer cache and stack | 7.544 MiB, 7.898 with allowance | Pending | — | Paired 29,460-frame terrain and zero-terrain runs per arm. |
| S3b RAM including renderer cache and stack | 8.302 MiB, 8.656 with allowance | Pending | — | Same observer ELF for the two arms. |
| S3b visible triangle peaks | 27,752 primary, 28,200 rich | Pending | — | Admission used the nominal 15,000 cap. Turning towards the published surface could expose more geometry. |

Each slot configuration completed twelve host routes, including four 1 km controls. The 8192 m fixture's verifier checked 87,380 parent edges and the corner leaf with ID 87,380. The delayed atomic group, cancellation, stale generation and mask, two-frame renderer protection and cache reuse checks passed. The R16 decoder checked 2604 equal-neighbor pairs, 1240 fine/coarse interfaces and six malformed package controls. These measurements cover the host decision model. EE, DVD, GS and console memory have separate measurement paths. [Host receipts and counters](host-results.json)

The 513 × 513 height header matches the frozen source digest. The regenerated PR2 donor ELF and both archived measurement ELFs contain the exact same 1,052,676-byte collision grid as native reference A. Each table was located using that build's symbol and ELF load segment. The original compiler's rounding differs from the host parser at 130,590 samples, by up to 0.000030518 m. The independently rebuilt camera CSV reproduces the original host parser's results. [Grid identities and four route counts](routes.json)
