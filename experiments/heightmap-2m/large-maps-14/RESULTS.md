# Stage 14 qualification

The selected release combines the certified visibility and packing changes, the high-view selector correction and the low-flight dragon correction. The terrain-only time comparison uses the original stage 13 camera, actor and pilot. The integrated scene has its own measurements.

## Terrain time on the nominal EE

Each row is a new DVD comparison. “Over” counts service times above 10 ms after the entry panel opens. The last column uses the entire requested series, including time behind the panel. The A13 control is the preserved B13 executable.

| NW speed and repetition | Visible over / frames, A13 | Visible over / frames, B14 | Visible P95, A13 → B14 (ms) | Longest over, A13 → B14 | Whole-series P95, A13 → B14 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 m/s · 1 | 805 / 6,537 | 194 / 6,538 | 10.874 → 9.704 | 29 → 17 | 10.874 → 9.713 |
| 20 m/s · 2 | 816 / 6,538 | 210 / 6,537 | 10.877 → 9.727 | 33 → 13 | 10.880 → 9.733 |
| 40 m/s · 1 | 421 / 3,938 | 210 / 3,937 | 11.168 → 10.042 | 84 → 13 | 11.167 → 10.047 |
| 40 m/s · 2 | 423 / 3,938 | 225 / 3,938 | 11.186 → 10.089 | 91 → 17 | 11.185 → 10.110 |

The paired repeats still exceeded 10 ms at the same moving or stationary poses with at most 0.25 ms of GS alignment in both trials. The 20 m/s count dropped from 525 to 142, and the 40 m/s count from 209 to 157. Pooled visible counts fell from 1,621 to 404 at 20 m/s and from 844 to 435 at 40 m/s. The four complete candidate series contain 201/6,600, 216/6,600, 215/4,000 and 232/4,000 overruns respectively. Mean service under sustained pressure fell from 10.62–10.65 to 9.45–9.46 ms at 20 m/s and from 11.04–11.07 to 9.91–9.98 ms at 40 m/s. The visibility, timing and movement populations include every admitted update.

On the separately instrumented NW40 path, sustained pressure cost 2.93 ms in the prefix index, 2.64 ms in emission and 0.19 ms in ordering on A13. B14 took 2.63, 1.85 and 0.18 ms respectively. Both walked about 473 ranges and 321 leaves and packed once. Direct child/edge lookup and cheaper sampling reduce the cost per visit. Translation certificates reused an average of 176 masks in 231 eligible tests. Link construction averaged 0.106 ms including unchanged frames and peaked at 0.203 ms. The nominal timing includes construction, refresh, emission and synchronization. The seven prefix tests, contact-first order, safe DMA drain and GS FINISH retain their original semantics. [Paired repeats](results/repeats14.json), [profile](results/profile-comparison14.json), [full distributions and work](results/pooled14.json).

The NW40 screening counts were 416 visible overruns for A13, 242 for direct links and leaf reads, 304 with packet retention, 438 with a shared tile vertex grid, 236 with subtree bounds, and 221 with visibility certificates. Packet validation and grid expansion cost more than the work they saved on this route. The smaller gain from subtree bounds did not justify selecting it over certificates. An orientation change, allocation or publication invalidates the relevant candidate state. The horizontal clip and exact fallback remain active. [Variant measurements](results/screen14.json).

## Terrain quality and viewing thresholds

The eight historical boundary routes gave both control and candidate 31,052/31,052 G95 passes and the same 57,471,777/57,516,125 good ray hits. The worst image retained 98.91%. The original east route passed 943/943. The eight saved cameras were also evaluated at their historical coordinates, including the final 1,234/1,235 at 48 × 48 and 11,103/11,106 at 144 × 144. The full scene kept its 16.683 ms presentation period on all eight routes. The separate repeated side and corner are north and northwest. [Fixed cameras](results/fixed14/B14.json), [hardest routes](results/hardest14.json), [quality by run and population](results/quality14.json).

The stateful sweep of the B13 selector passed all 168 poses, but on EE the moving side missed G95 five times and the moving corner nine times, for both A13 and B14. Above 72 m at steep pitch the old 1,024 m cutoff cut the target from 192 to 168 nodes. The missing detail was already on disc and resident. Extending the same view-centred allocation to the interior repaired both moving routes (824/824 and 815/815). A finite overlap passed 33/45 additional screening poses and the selected rule passed 45/45. Both repairs passed the 170 poses drawn from the exposed faults. Those two routes subsequently served as tuning inputs. The earlier, independently frozen approach and turn passed 1,437/1,437 and 1,251/1,251 assessed images. The final stateful sweep passed 252/252 positions, in both directions. [Footprint screen](results/footprint-screen14.json), [stateful thresholds](results/threshold-final14.json).

A third, post-selection interior test exposed a residual limitation at 84.29 m and 61.52° pitch. A13 missed 242 of 924 assessed images. The final release missed 17 of 924, with a longest streak of 10 and worst score 2,157/2,304 (93.62%). On those frames, 192 nodes were active, 19 pages were resident, no page was pending and the triangle cap was inactive. The failed images had 2,177 LOD-spacing and 87 geometry misses. The selected repair improves this case but cannot guarantee G95 at every high interior view.

Full-phase M1 coverage remains a separate measurement from visible geometry. The cut and current M1 weights are recorded on every short update. Long circuits record every time, input and optical event, with sampled cuts and dense boundary windows. The 48 × 48 independent oracle checks spacing and master hits, 144 × 144 samples check selected hard frames, and emitted-stream witnesses validate ordered XZ and height. Height and seam tolerances remain 0.0001 m and 0.001 m. The analysis archive retains raw rays, actual triangle witnesses and fixed-world movement between successive cuts. [Quality, M1 and witness totals](results/quality14.json).

## Dragon contact and camera

The historical chase camera raised its eye to avoid terrain without re-aiming at the dragon. Low flight also estimated support without checking the full posed model at the 5 m flight height. B14 keeps that historical camera for the terrain comparison. The integrated release uses all 287 animated vertices near ground, a 1 mm support allowance and a slope-dependent landing rotation. A terrain-raised chase eye now adjusts the rendered pitch within the original controller bounds. Scale, FOV, all four clips and the 568-triangle asset are preserved.

At NW40 both historical-camera arms reproduced 38 penetrations (up to 0.571 m) and nine partly offscreen poses among 3,793 flying updates. The integrated build had zero of either at the same flight-height input, including a separate 25 landing-transition and 119 walking updates. All 119 walking poses had support within 5 mm. The independent solver found 13 raw sub-millimetre negatives, worst −0.831 mm, below the 3 mm comparison tolerance at world coordinates up to 32 km. The negative values are retained. The independent turn and orbit test reached the controller pitch limits and evaluated the full projected extent. [NW40 contact](results/dragon14/finalLive/nw-40-q1_10_1_3.json), [stationary orbit and threshold crossings](results/threshold-EE14/finalX/turncut.json), [separate scene costs](results/scene-cost14.json).

## Reproduction

The unchanged terrain master, DVD pages and model input are identified by their hashes and lengths. The archive commit for A13 is `f2cb2ccb255dea3be03b9dcbaf32a60c6991e3f4`. Its measured B13 source is `96e22b72aecbd952e3b7125770e64ca72ea2e2e4`. The stage 14 final binaries were built from `e701e94b`; the later commits add verification and reporting. The independent release rebuild matched both ELF hashes and the entire 1,486,065,664-byte ISO.

| Artifact | SHA-256 |
| --- | --- |
| Integrated playable ELF | `9ecd8f4bd160b14754a0b2e5381c53f17780a4cc84a609b9a94873cca6d6fc62` |
| Integrated full-scene timing ELF | `9c644c0637a5aeff89bdee7cdf689251123e799b15a2a9a4a86586627e918031` |
| Standalone release DVD | `f254d0d92a5c6d91f5ccae7c0852e0a3763b85b074fc688ce1b016218fc1f796` |
| Original B13 comparison DVD | `11a7748584692b219457e87f3b2a434dc50384b3570b7f87fef55d84c5eb707a` |
| Nominal PCSX2 profile | `28a11a48331ae8434bd8edbb5e1fe96f5a82ef07ad4d4b6391dd47d7aedc105b` |

The per-run manifests record the source generation, logger configuration, immutable inputs, optical image and nominal profile. The private analysis archive includes the portable rebuild kit, raw traces, film excerpts and detailed reductions. [Resume instructions](RESUME.md), [complete source inventory](results/SOURCES.json), [route totals](results/routes.csv), [all timing populations](results/phases.csv).
