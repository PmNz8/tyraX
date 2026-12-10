# H2 · stage 9 · playable DVD

This experiment uses the unmodified stage 8 backup on [draft #16](https://github.com/PmNz8/tyraX/pull/16), handoff f273b213ebe91b37e23e1e72bf3d592974e61694, measured guest sources 54e6978493a1eb713230c8dacefb21a071609c57. It targets the pinned renderer, mode 12, scope 3, terrain 16179, geometry 15 and policy 4. No engine changes. All guest measurements use the PCSX2 software renderer.

## Decision

Keep the local play DVD with policy 2 and the b192ebd6 support loop. Qualification remains partial. The three short 40 m/s runs had 0/3561 late scenes. At 20 m/s the count was 1/7116. Two 6464 m runs at each speed gave 3/39106 late scenes at 20 and 2/19736 at 40. The worst 47.762 ms included 40.628 ms between the drained VIF queue and completed GS fence plus releases. No hardware claim. The two minimal full-scene replays also exceeded a period on the long runs.

Continuous quality reached 180/180 for stationary rotation in both views, 540/540 for mixed input and 800/800 in the historical flight. The historical diagonal remains 734/800 in the first candidate. The independent 76 m/s turn reached 625/625 after preparation. In that separate zone the projected actor left the image bounds on 16 warmup steps while movement was denied. Full phase still lags. The short T service target holds with the old view. The chase control exceeds 10 ms twice at 40 m/s. The screen does not imply a guarantee on arbitrary trajectories.

The release process peaked at 6,733,824 B, against 10 MiB. The comparable terrain charge is 4,020,572 B. GS residency is 2,998,272 B. Each long route used 116 keys, 131 evictions and 66 different keys requested again after eviction. Details are in [the tables](results/RESULTS.md), [frame comparisons](results/live-comparison.json), [event paths](results/live-causes.json), [poses](results/poses.json), [visible pixels](results/pixels.json) and [the replay guide](RESUME.md). The source index covers 106 runs, including preflight and diagnostics. Do not mix the first-candidate labels with the release labels.

| Terrain | Same frame with scenery |
|---|---|
| ![Terrain](docs/img/stage9-ground.png) | ![Village](docs/img/stage9-village.png) |

These are direct software GS readbacks at step 40. The local package includes the animated-player captures and the Polish report. The colour-key check found a maximum of 12 contributing buildings in short flight and 13 during mixed controls, out of at most 16 submitted. A one-channel edge rounding loss is excluded by counting only exact palette colours. Four or more pixels per instance give the same peaks. Report the filtered count separately from the conservative candidate count.

## Inputs and lock

The base and pages retain the [stage 8 identities](../large-maps-8/RESUME.md). Before any changes, the archived DVD booted without HostFS through frame 900. With the original guest, 40 m/s took 6.924 ms on average, 0 of 1187 over 10 ms and 1187 geometry passes. Stationary rotation reached 165/180 with the 89.3% minimum. See [receipts](results/pin).

The [asset index](results/assets.json) identifies the supplied low-poly .blend separately from the much larger PS2 comparison, the four loop actions, dependencies and the native payload. Both versions were inspected without running embedded scripts. The label PSX identifies the user-supplied low-poly revision. It does not certify the platform of an original game release. No model redistribution in this public branch. The local analysis archive carries the selected runtime payload. Use sample9.py and assets9.py to repeat the conversion with the original inputs.

The first integration capture (preview/watch) uses a stage 8 disc as the height source. Freeze the following configuration before testing planner changes. The five LOD1 building types share one 256-square opaque atlas. There are 170 seeded placements across ten populated groups (one additional candidate zone rejected by relief), a 170 m search radius and up to sixteen nearest candidates after a conservative horizontal test. One 256-square actor atlas contains six diffuse maps with the source alpha. The native mesh uses 287 points, 568 triangles and 90 baked frames. Interpolate every update with wrap, including the final 50 ms, plus a 180 ms transition on state changes. All models and the compressed-in-space indexed animation are resident. No model competes for streaming in motion. Decorations have no gameplay collision. The lower wall course continues below the published cut on slopes. Keep terrain at 7168 triangles including seams with 51 slots and 192 live nodes.

## Protocol

Compare 0 (previous policy), 1 (extend angular prediction below 20 m/s), 2 (also keep continuous direction at rest), 3 (220 ms prediction at low speed), 4 and 5 (same with 8 or 16 plan slots kept for overlapping retirements). Historical rotation, chase rotation and the mixed control sequence select the policy. Keep the northbound turn and long runs out of selection. The new camera is behind the commanded position. Flight speed, height, look and translation are distinct inputs. The observer sees the whole terrain pass regardless of occlusion by models.

Use the same trace guest per comparison. Select T, actor, buildings and full with bits 0, 1, 2 and 3. T has the 10 ms historical service boundary. With content the full window ends after the shared VIF and GS completion and all stream releases. The limit is 1001/60 ms. Collect cadence and warmup separately. Scripted short chase A/B arms take the same fixed 59.94 Hz input step. Report effective distance against the measured flip clock. Manual play, historical timing and the long route use measured guest deltas. The distance watchdog is 2593/1407 steps for the short 20/40 m/s route. The long route goes 3072 m east, rotates in place, returns, rotates and retraces 320 m, for 6464 m. Stop after 20000/10300 steps at 20/40, even on a permanent contact hold.

Set a 10 MiB ceiling for the minimum whole EE process including the 128 KiB stack and allocator slack, leaving nominally 22 MiB for the OS, future game systems and additional resources. The terrain charge retains its separate 4,499,327 B limit. Include real resident textures and model storage once. Diagnostic buffers are additional and unavailable to runtime. The public evidence excludes native assets and binaries containing them.

## Finalist lock

Select policy 2 for the matrix. [Screen](results/observer/preview) keeps the historical 192 nodes and 120 ms horizon, with continuous direction even at zero velocity, extrapolated only from past camera measurements and clamped to 25 degrees. The historical turn improves from 165 to 180 out of 180. The chase turn improves from 164 to 180. The mixed sequence improves from 521 to 540 out of 540. The 220 ms alternative improves one phase deadline on the turn but loses one on the mixed sequence and has a lower geometric floor on the chase turn. Reserving extra slots does not improve the geometric pass count. No held-out route has contributed to this decision.

The pilot [contact diagnostic](results/support) found up to 0.461 m of pose penetration on a slope with the original root offset. Rotate the pose rigidly to the local slope and fit its lowest clearance over the current cut using every animated point. Fade that adjustment up to 5 m during liftoff. Repeat the contact check before interpreting results.

The [first fitted run](results/audit/fit/mix_2_1_3.json) brought walking error down to 0.0000153 m. The [first timed candidate](results/final/mix_2_1_3) then missed 79 of 540 mixed deadlines. On step 67 actor preparation alone cost 7.58 ms. Qualify one targeted revision of the same scene and planner, using local float height deltas for the actor support loop only. Keep all pose points and the separate high precision checks. This code only executes below 5 m. The earlier guests are named final, check and dvd. The second set is live, proof and play. Keep both series separate. The first disc [booted through frame 900](results/dvd/disc/guest.txt) with the model and textures loaded.

## First candidate and follow-up

The first set completes all four long runs at 6464 m, using 116 distinct keys and 131 evictions each. Complete ownership and CRC checks use [review9.py](review9.py). The [initial comparison](results/final-comparison.json) shows one 20 m/s scene overrun in 7116 controlled steps and zero in 3561 at 40 m/s. Long runs show occasional larger shared-fence waits. Keep them in the evidence. The revised fit reduces the mixed peak from 18.692 to 11.523 ms, with 0 of 540 above budget.

[Source snapshots](results/source.zip) and [checks](results/rebuilds.json) cover every successfully linked ELF. The optional allocator-wrapper probe did not link because the standard linker command lacks the allocator wrap flags. It was never executed. Use the existing inventory mode 3 for the heap breakdown. Every binary has a receipt. The first pilot was built before committing its exact source, which matches 712b35e1. The release guest source is b192ebd6. Reruns can set H9_RESULTS to a fresh folder. The manifest in the local asset archive permits a repeat conversion using the selected inputs only, even when the comparison model is absent.

## Pixel visibility diagnostic

The actual 40 m/s readbacks show the player in all 297 matched samples. Buildings reach the renderer in 279 samples and change RGB in only 244. Keep the two numbers separate. Use the optional final build argument 1 solely for a third-party-reproducible count of individual visible instances. This diagnostic colours the opaque village atlas by sorted submission index, leaving player alpha and occlusion in place. It also tracks the largest base change of a site submitted on consecutive updates. Keep these readbacks out of performance and memory qualification. The playable release and its measured sources remain pinned.
