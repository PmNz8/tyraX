# Stage 3 reproduction on the second Windows PC

The recovered inputs reproduce the published large-world and captured-checkpoint host results for S2b and S3b. The archived Stage 3 diagnostic and playable game both booted from the emulated optical drive on the second PC. A locally compiled DVD timing baseline requires the instrumented game project.

## Decisions

| Question | Status | Evidence |
|---|---|---|
| Has Stage 3 been reproduced? | **ZABLOKOWANE** for a fresh PS2/DVD baseline. | The original native instrumenter and stock build succeeded. The generated scene has zero objects. Three source paths in `s2` and two in `s2final` still lack a matching original. |
| Did a new planner improve performance? | No optimization run. | The instruction requires a confirmed fresh same-slot baseline before profiling or changing the planner. |
| Does the complete system qualify? | Historical S3b **FAIL**. New build unassessed. | The archive exceeded the work and RAM limits and missed the image and detail targets. No fresh EE build reached the qualification campaign. |

## What blocks the source build

The supplied native `build-terrain-stage3.zip` matches its historical SHA-256. It supplied all 15 previously missing native paths, including the original `t2m.tyra`, material texture, instrumenter and `stage2.hpp`. All 105 selected native paths now match the inventory. The PR2 editor generated the project from an isolated copy of that scene. The original instrumenter added the unique `startFrame();` call with `--default-material 1`. Its settings file matched the archived one byte for byte. The original `build_game.sh` compiled and linked the instrumented native A project with the stock engine. [Recipe, file hashes and ELF identity](native-attempt.json)

| Source inventory | Before native archive | Direct matches after instrumenting the scene | Verified files including earlier recovery |
|---|---:|---:|---:|
| Measured `s2` | 66/77 | 72/77 | **74/77** |
| Playable `s2final` | 66/77 | 73/77 | **75/77** |

The original scene lists one object, ID `bf34ba04ffb03ab4`. Its body `objects/bf34ba04ffb03ab4.json` is absent from the source archive. The native packager's `obj*` exclusion also matches the `objects` directory. PR2 skips a referenced file it cannot open. In the actual generated game, `SCENE_OBJECT_COUNTS` is zero and the output has no `Player1` name. The previously recovered, hash-matched name table identifies it as `player-1`. The fresh native ELF therefore cannot establish a comparable game baseline.

The direct differences also include the missing empty `src/gen/vu_scripts.boot` and the altered `inc/tyrax/names.gen.hpp`. Both files were already recovered exactly. The instrumented `src/terrain_game.cpp` matches the entire playable source file. The difference from the measured loop remains unexplained. All 27 compile units built, and none of their object files matched the frozen object hashes. The local ELF differed from both archived A executable hashes. [Direct source differences](native-attempt.json) · [Complete recovery inventory](reconstruction.json)

| Remaining source path on the old PC | Project to copy from | Use |
|---|---|---|
| `inc/scene_data.hpp` | Both `s2` and `s2final` | Scene configuration and generated tables. The frozen versions have distinct hashes. |
| `src/gen/scene_objects.gen.cpp` | Either project | Player/object data, IDs and counts. Both projects require the same bytes. |
| `src/terrain_game.cpp` | `s2` | The measured frame loop and hook ordering. The playable version is already verified. |

These are four distinct original file contents under `%TEMP%\tyra-editor-test`. For an editable scene also retrieve `objects/bf34ba04ffb03ab4.json` from the original project. The full quadtree Stage 1 kit’s `buildkit/inputs.tar.xz` also contains the four generated files. The single native trial ended at the manifest comparison. The optical controls below are from the earlier checkpoint. [Exact reproduction commands](native-attempt.md)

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
