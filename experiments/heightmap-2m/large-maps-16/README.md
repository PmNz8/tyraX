# H2 stage 16 · Settlements in flight

**Use C16b for play.** [Measurements, visual findings and decision](RESULTS.md) · [Build, play and reproduce](RESUME.md) · [Run and resource checks](results/checks16.json)

At 96 m the market is recognizable about a kilometre out in the open approach. The game places 236 buildings across 30 settlements. The paired short routes cost 7.099 / 7.782 ms at 20 / 40 m/s on nominal PCSX2. Rare alignment waits and terrain pressure in the northwest remain open. No physical PS2 result is claimed.

The following sections document the progression of the experiments. Use the anchored C16b catalogue and the C16b hashes in the recovery guide for play. Earlier builds and catalogues are research controls.

This experiment builds on the verified optical baseline in [RESUME.md](RESUME.md). The input art and captured game images stay with the owner. The supplied Fantasy set has 25 metre-scale families with a common floor at local Y = 0, three separately authored meshes each and one opaque 256 × 256 atlas. Some overhangs shift the centre of the bounds. Keep the original shared pivot across levels. The 25 families sum to 3,960 / 1,935 / 478 triangles. The GLB and OBJ checks cover every ordered triangle corner including UVs, winding, node transform, embedded texture and material. There are 244 different palette indices. Reversing the GS palette permutation reproduces every colour in the stage 15 RGBA32 village atlas.

## Incremental allowance fixed before rendering trials

Reserve at most **256 KiB extra for the complete minimum EE process** over 6,340,608 bytes, giving a test ceiling of 6,602,752 bytes. Require **zero extra GS allocation** above 2,998,272 bytes. Preserve the 4,499,327-byte terrain limit and account for its shared reserve once. The starting terrain charge is 4,184,813 bytes. These limits apply to play. Diagnostic arrays for offline evidence are outside the shipping builds. The extra EE allowance consumes 1.25% of a 20 MiB net game budget and leaves the separate 8 MiB reserve untouched.

The estimate uses about 120 KiB of indexed local meshes with shared UVs, up to 32 KiB of placement and selection data, and up to 240 KiB of extra position and texture streams plus their submission records. The old model and placement data release over 18 KiB. Replacing only the village atlas with 64 KiB of indices and 1 KiB of CLUT frees 191 KiB of raw texture space. The balance covers code, alignment and allocation peaks. Check actual EE high water and the GS allocator independently. A smaller peak is preferable.

## Design starting point

The TyraX template selects a model by camera distance to its box. The standard instance path reuses immutable streams for each model and material. Retaining all three tiers as expanded position/UV streams alone would cost 611,808 bytes. The H2 scene already has a batched StaPip path using the same atlas for all families, precise VU clipping, depth and the game's deferred queue and fence. Start with that path, indexed local coordinates, offline foundations and a bounded transient stream. Compare against identical views with buildings disabled and against stage 15. The terrain, actor and optical page format are controls.

Use the Windows environment in the recovery guide. Set `H16_BASE` to the completed gate directory, `H9_MEDIA` to its `kit/media`, `H16_MODELS` to the private Fantasy directory, and choose a fresh work directory. Run `py -3.14 -B assets16.py` for the asset audit and palette test.

## Initial settlement trials

`world16.py` verifies every decoded position and material coordinate before writing the scene. The library stores shared local points, packed 10/6-bit corner indices, a two-level UV table and explicit settlement plans. It preserves the player bytes and the original actor animation loop. The permanent floor for each building is sampled from the 2 m master and its coarser grids. The scene uses hierarchical bounds for view rejection and the distance to the joint AABB for selection. A previous frame can be reused only when its site, representation and offset agree. Changed streams are written after the previous submission has retired. The validation build recomputes each hit and checks every component. The separate capture band never aliases a terrain buffer.

Run the following serially against the verified disc. The trial build accepts a diagnostic hundreds digit on policy 10. Values 1 to 3 isolate one market in LOD0 through LOD2, 4 and 5 test leaner and richer thresholds, 6 forces expansion, 7 disables hysteresis, 8 limits the range to 170 m and 9 extends it to 2,100 m. Parts 1 keeps only the dragon with terrain. Parts 3 enables the complete scene. The sidecar records the visible candidates, submissions, tiers, triangles and changes. It is flushed after the last flip.

~~~powershell
py -3.14 -B world16.py
py -3.14 -B build16.py screen:bx15:trial
py -3.14 -B lab16.py screen:market-s_10_1_1:market-s_110_1_3:market-s_210_1_3:market-s_310_1_3
~~~

The first three safe GS captures showed the indexed atlas on the hillside, at the market and from 96 m in flight. They reached 2,802,688 B of allocated GS memory. They are visual diagnostics only. Timings use separate runs without readback.

## Span relocation test

The initial test (`3e11a4b5`) rebuilt up to 41 spans on a one-site change. Preserve sorted site order across frames, move left-going spans in increasing order and right-going spans in decreasing order, then expand only new or changed meshes. Copy overlapping spans in their correct direction in whole triangles. Validation still builds the reference independently and checks every output vector.

Build each `shiftN:bx15:trial:3136:N` with N from 0 to 3. Use `shuttle-n805-s_10_1_3`, `bob-s_10_1_3`, `market-s_10_1_3` and `shuttle-n805-test_10_1_3_1012`. Trial 0 is scalar, 1 uses aligned quadwords, 2 adds in-place transfers and 3 splits the deferred flush. The custom routes hold commands until frame 150 to align the captures across optical starts. `compare16.py` checks matching camera and scene histories as well as native GS frames. In the first relocation trial all 68 frames matched byte for byte. Peak EE preparation after the lead-in fell from 1.181 to 0.296 ms on the market approach.

`stats16.py` checks the emitted tier transitions against every frame and total. It reports selection, preparation and submission separately. Submission is the village call up to its return, with deferred work included in joint model submission and final synchronization. Use paired full-service differences to measure the net cost. Never sum overlapping timer fields.

## Coverage and transition probes

The split flush produced all 68 reference frames and nearly the same combined model time. Use it to expose the deferred village work without changing the synchronization policy. The ID build uses 16 × 16 blocks in a separate indexed atlas, with each ID at the centre of its colour bin. `pixels16.py` normalizes the interpolated reference channel, checks each decoded ID against that frame's live set and counts only fragments that survive depth and clipping. The original art pass carries the visual judgment.

Use the `current` and `prior` modes on a shared custom route to expose only switching frames. The latter holds the previous level for one update, leaving selection history untouched. `transitions16.py` rejects pairs that differ in camera, dragon, active cut or terrain count. It measures all changed pixels and those that differ by at least 32 levels in any RGB channel. The initial paired approach and retreat had 88 matching views. The lean, default and rich variants averaged 54, 21.5 and 13.1 high-contrast changed pixels per observed event respectively.

`envelope16.py` builds an independent C++17 host test covering position and orientation cells. It allows each site its most expensive distance level anywhere within a cell, including the maximum hysteresis, then rejects only bounds wholly outside a view plane even under the full cell rotation. A closed tree provides a conservative limit for the catalogued sites under the stated rounding margins. A failed search is inconclusive. The runtime keeps an explicit guard and counts any reductions.

## Camera lanes, foundations and packed coordinates

The tuned thresholds reduced the largest high-contrast frame delta from 152 to 54 pixels on the approach and from 191 to 80 during high flight. The original street exposed a separate camera issue. `foot16.py` found 9 occluded sight lines in the tower pass and 157 on foot during orbit. It checks the segment joining the chase eye to the dragon's centre against actual triangles and samples bottom vertices and edge midpoints on reconstructed terrain triangles. A point outside the emitted ground must be reported separately. Use the same input paths for the corrected layouts.

Run `catalogue16.py tuned:3584 rich:3328 lanes:3584 packed:3584` after the initial library. The last two versions offset houses away from six central travel lanes, accounting for the entire 9.6 m boom. Static props remain exterior decoration. This does not implement building collision across free flight. The final encoding trial stores one reference per position into a lossless FP32 dictionary. The 562 vertical bit patterns come first. The three indices fit in 11, 10 and 11 bits. A bit-exact round trip saves 41,856 bytes over the uncompressed placement trial.

Build syntax is `arm:parent:mode:capacity:flow:catalogue`. Compare `lanes` and `packed` under flow 3 with the same 3,584-triangle limit. GS captures and the independent geometric checks use the same positions and camera commands.

## Selection for qualification

Select **C16**, the revised street layout with size-dependent distances, hysteresis, span relocation, split deferred submission and the packed dictionary. The packed input SHA-256 is `c9dbce3918d4716b7210893726103127d46a809834017ee8ed479a725e3a3df3`. The two revised camera passes had zero sight-line intersections. Both coordinate encodings produced byte-identical GS data on 45 walking and 65 dense-flight frames. The packed variant added 0.0003 ms of mean expansion on approach and 0.096 ms when forcing a rebuild every frame. It saves 41,856 bytes on every play session. The initial minimum extended-route process peaked at 6,508,544 bytes on the dense test. The complete memory qualification takes the maximum over more routes.

Use `matrix16.py` to build the release, master the new DVD and run exactly one guest at a time. `observe16.py` reads completed traces with an independent FP32 master, a fresh stage-local cache and the inherited geometry and stream oracles. Keep the validation, capture and PLAY builds separate from the timed populations. For each available validation trace, `topology16.py` compares the submitted XYZ stream with the host reconstruction and checks the whole selected grid immediately after enforcing the triangle budget. Under pressure it explicitly evaluates the uncapped grid, then reconstructs the selected grid again and requires the same coordinates. This isolates the incidence test from the cached ray diagnostics. Both `observe16.py` and `rollup16.py` perform this check. A complete run records [per-frame hashes](results/boundTopology16.json) for the final audit.

The longer travel controls retain the original turn and 320-update tail. The new custom routes include orbit on the ground, close passes, the 96 m ceiling, a hill reveal, reversals, a dense approach and a fort flyover.

## Independent geometry checks

`geometry16.py motion foot pose` uses only completed measurements. Run it again after all routes are complete. The motion test pairs the two consecutive actual camera positions with B15, looks at the same world point on both surfaces on a 48 × 48 grid up to 800 m, then checks the strongest changes and neighbours at 144 × 144. The foundation test intersects the reconstructed emitted ground with bottom vertices and edge midpoints on all recorded cuts. It counts missed rays separately and tests the actual triangles between the camera and dragon. The pose test independently reconstructs all 287 animated vertices with interpolation, blending, banking and camera projection. It uses no measurements from film capture.

## Measurement populations

`rollup16.py` enumerates the optical matrix without running a guest, reconciles each timing population to the previous timing reducer and checks issued bytes against the independent stream audit. The service clock is measured on the EE from the start of the update until the end of release, before the blocking flip. For 59.94 Hz the limit is 1001/60 ms. Lost periods use complete flip intervals and exclude k = 0. Keep panel, preparation and accepted visible updates separate. Visible includes movement denied by the entry latch. `service16.csv` includes the all-updates group so those costs stay visible.

The log counts candidates passing conservative distance and frustum tests, then actual submissions and triangles at each tier. `pixels16.py` separately counts which buildings survive the real GS depth test. The paint pass changes the village texture lookup to an object code. `visibility16.py` checks matching colour frames, samples terrain and house occlusion to roof and centre points on zero-pixel objects and keeps the cases it cannot classify. A zero-pixel building can be subpixel, clipped or hidden. An address inside a candidate box is insufficient to identify an occluder.

`cost16.py pairs` matches the entire camera and dragon pose and the actual cut between the same route with B15, C16 and the latter with buildings disabled. Use the first 150 updates of each custom route only for admission, keeping them in the complete timing tables. `cost16.py run isolated` repeats the forced-tier and range probes in reverse order using the packed trial executable, including both cache fills and steady holds. The matrix uses the same game disc within each comparison. `ledger16.py` charges a 128 KiB stack reserve with the minimum loaded bytes and heap high water. It bounds additional-route requirements using the larger of the measured peak and normal post-init heap plus the extra route's incremental high water. The terrain-only process is a separate projection with its inherited shared reserve, never added to the full process.

The independent foundation check includes a second ray from the eye towards each in-frame bottom point lacking vertical coverage. The emitted ground can still block that ray. Report unresolved points separately. The game uses one immutable ground anchor per site, including during LOD changes. The test does not infer a full collision system.

## Revision after long-route evidence

The first campaign (C16a, source `d62d0eb7`) found two unsupported bases when a coarse 128 m surface dominated the return view. Site 45 was up to 1.6454 m above that surface, worth about half a pixel at the measured range. Site 199 reached 0.2537 m. The initial floor used only the first six grids. Extending all skirts in place would require an extra 23.56 m on one hillside.

C16b retains the EE implementation, atlas, thresholds, anchors on unchanged lots and input sizes. `siting16.py` screens rigid translations of complete settlement plans on the FP32 source. It evaluates grade, the possible range of coarser elevations, lane clearance and distance moved. `supports16.py` uses 13 selected translations (73 lots), keeping the hero approach, landing, main market and eastern keep. It computes the joint convex hull of all actual base vertices. On each of the seven triangular source grids it tests every hull corner, covered lattice vertex, boundary intersection and anti-diagonal crossing. The minimum over each piecewise affine surface lies on this set. Only the bottom is extended, with 22 cm allowance below the minimum. The largest base-to-foot interval is now 4.076 m. Mixed cuts and morphing are tested independently on real guest routes.

The anchored scene hash is `e5b50f8a5cb1fe4c0df6f34a0026d3a55f706bf9107934ce658ee69af89ffbb4`. Rerunning the conservative camera bound closed 370,049 cells at 3,584 triangles. Program names in the final receipts retain the family name C16. The earlier 11 programs are prefixed with `pre_` in the final archive. Each revision has its own output tree and DVD. Carry forward only the authenticated control programs, earlier trials and receipts with `freeze16.py`. Do not replace an old scene in place. The normal rebuild uses the frozen sources and needs no previous work tree.

Run `foundation16.py` after regenerating C16b. It compares all eleven corresponding EE configurations and source sets and checks the packed float floors at all 1,652 site and terrain-level combinations. [The receipt](results/foundation16.json) binds the unchanged 737,448-byte prefix, the 1,279 changed bytes in the placement table, the stationary pivots and the minimum encoded allowance. For the [earlier gaps](results/returnChecks16.json), point `H16_RESEARCH` at the directory containing the earlier `results` and use `foundation16.py previous`. These checks replay the original camera cuts as an additional independent control.

For distance frames the ID mask is conservative. Require a high-confidence blue sample with alpha of at least 128. Verify that each decoded sample changes colour in the corresponding ordinary capture. The later dragon pass can partially blend an edge with a visible building. Three blended samples failed the colour-bin test in the first reduction. Exclude **all** mixed low-alpha candidates from the site counts, even when they decode to an active building. The colour-bin and live-list tests still apply to every accepted ID.

The paired images retain colour changes outside the mask in three columns. They include one channel step, mixed low-alpha differences above one step, and two-step differences where both alpha values equal 129. The last category occurred only in a small region of the dragon at 95.28 m. The analysis retains the 17 coordinates and RGBA values. Larger opaque differences fail the check. These residuals have no assigned site and never count as a readable fragment. The separate 32-level contrast test compares the original colour image with the same view rendered without buildings.

## Distinguishing submitted geometry, surviving fragments and image contrast

The renderer sees a conservative list of in-range boxes. A GS sample in the diagnostic ID atlas is stronger evidence of visibility. A roof can still have low contrast against a slope. `readable16.py run` supplies controls on the release DVD at eleven fixed cameras. The B15, buildings-off and longer-range controls share the original camera, active surface and animated character. Four additional cameras show the same market at each forced level. Use `readable16.py report` after `visibility16.py depth`. The latter exports the native ID and colour frames. The report counts changes of at least 16, 32 and 64 RGB levels within the verified market mask. It also measures the whole-frame difference from the 2,100 m experiment. Treat these as contrast proxies and inspect the actual private images at native resolution.

`study16.py coverage` links depth observations to the separate ordinary timing run. Require the active cut, planned cut, actor, pose and live representation of every submitted site to match over two successive updates. Keep the lead-in and unmatched views separate. Zero-pixel triangles count all triangles of buildings with no fragments in the high-confidence mask. It is a measure of submitted work and can miss subpixel details. It does not time the GS in isolation.

For the incident in short flight step 341, `study16.py fixture` compares the same two successive updates on both DVD images, including the control and the arm with buildings turned off. It keeps both the unusually long wait and the unremarkable ones. `study16.py repeat=PATH` also accepts an independent rebuild root with the two repeated C16 flights. The repeats are separate from the timing populations.

The private pilot archive `C16a.zip` contains 370 launches and 2,225 original 448 × 448 RGBA captures. Set `H16_RESEARCH` to its extraction directory and run `study16.py early` to recover the 42 short trial summaries, camera checks and transition statistics. The body of this study predates the final site translations. `archive16.py` compares the original ELF, every compressed trace, the raw frame buffer recordings and the completed run inventory. It reopens every delivered entry to verify its size and SHA-256. It omits generated emulator runtimes, BIOS, memory cards and caches.

## Independent checks on every submitted site

The camera event log is independent of the submitted list. `continuity16.py final` reconstructs the six stored floats of each joint LOD box from the audited scene, computes the camera basis and half-spaces in double precision and applies the distance bands, hysteresis and group history. It compares all 236 resulting site decisions with the recorded list at every update in the full-scene timing population. An additional comparison quantizes the three eye coordinates to FP32 as the renderer does, retaining the FP64 host math for the rest. The two results are reported separately, including any differing sites and distances to a selection boundary.

The same tool counts single-update reversals and changes between identical consecutive camera poses. Its `tierABA` field includes tier changes while continuously submitted. `onOffABA` covers one-step disappearances and appearances. Only consecutive visible, post-preparation updates qualify for either count. The full log remains available to interpret culled and clipped objects.

`inherited16.py` opens the two source archives directly. It compares the files, inherited defines, terrain-planning and contact section, actor animation, dispatch, synchronization and release blocks for each of the 12 release builds and its B15 parent. The compiled inputs preserve the B15 camera, selector, emitter, DVD page format and motion policies.

`waits16.py` classifies every over-period service time and long presentation interval as preparation, panel or visible. For a bounded recovery check it accepts `repeat=PATH`. It matches two consecutive cuts and building lists before treating a recovered step as identical. Camera-only agreement is reported separately. An absent first interval is left blank.

## Matched timing and pressure controls

Run `paired16.py final opening` after the timing matrix. The program writes each triplet's frame count and the three nested agreement counts to `matched16.csv`. The inputs are B15, the new executable with the dragon alone, and the same executable with dragon and buildings. The controls use a common DVD within each triplet. Keep only matching camera and actor poses, actual terrain cuts, terrain triangle counts and requested cuts for direct cost differences. Include both repeats in the pooled results and retain their individual timings. For a route with a fixed 150-update start, the paired population starts at step 150. The complete population, initialization of scene resources and first populated step remain separately available.

`breakdown16.csv` reports distributions of the input metrics. `effect16.csv` computes differences **per frame before estimating percentiles**. The categories describe the C16b frame. An unchanged list may still contain different amounts of geometry from a frame with a switch. A comparison between those categories is observational. The full-service differences include synchronization and optical variance. `largest16.csv` retains the worst positive differences with their actual trace coordinates. The zero-submission group still visits settlement bounds. See `study16.py coverage` for fragments that survived the depth test.

Run `northwest16.py` for the inherited 10 ms terrain test. It checks that all actor and building counts are zero and identifies pressure entry by examining the previous update before filtering panels. It reports all frames and pairs the two builds separately where the terrain and input match. The older program in this comparison is the original terrain control. C16b here uses the same scene-off mode as the short tests.

## One-frame visibility and occlusion controls

The GS comparisons for model transitions keep only pairs with matching camera and actor poses, planned cuts, active cuts and terrain triangle counts at both the exposure and its preceding step. The earlier threshold screen retains its original comparisons and separate inputs.

`edge16.py` examines a one-update entry or disappearance in the list of submissions. The host projects the actual mesh corners for the adjacent updates. A positive margin indicates that the entire triangle set lies outside one screen boundary. The optional image probe requests the affected step directly on the same DVD and checks the camera, cuts and building history for three consecutive updates before counting marked pixels. Distinguish list changes from displayed pixels.

`occlusion16.py` compares the original marker run with an additional marker run using parts 2, which leaves buildings and terrain active and disables the dragon. It requires two consecutive matching views, cuts and submitted building lists. The comparison separates fragments hidden behind the dragon from other zero-pixel objects. It also checks the independent visibility rays and counts mismatches. The roof and centre rays sample a few points. An unobstructed ray through a point does not guarantee pixel coverage in the rasterizer.

`linked16.csv` joins marker captures to **separate timed runs** with no readback. A nonzero group contains at least one identified pixel. `groups50and3` is an additional descriptive count of settlements with at least 50 marked pixels across at least three surviving buildings. Both measures require ordinary image inspection for interpretation.

## Clearance and portable release

`clearance16.py` checks the complete full-scene timing population after `strata16.py final`. Find a sphere containing every authored dragon vertex across 90 poses. Linear interpolation and crossfades stay inside the sphere. The flight and banking transforms preserve its radius. Include another 3 cm for rounding. Test the actual eye point and actor origin against all 236 joint boxes, including culled sites. Verify the enclosure of all 708 transformed meshes before using the boxes. This test checks discrete positions on the chosen routes. It cannot certify arbitrary player actions between or outside the measured positions.

`chart16.py` renders the public numerical figure using the fixed-view ID counts and paired level costs. It reads no image pixels. For a fully local build using only the archived maps and tools see [the portable recipe](RESUME.md#build-on-another-drive).

## Coverage when extending the draw range

Run `py -3.14 -B envelope16.py extended` in the analysis environment after producing the anchored catalogue and its envelope. The first run compares every output field with [the selected certificate](results/envelope16/anchored-3584-catalogue.json). The other three calls replace all far ranges with 2,100 m in memory only, retaining the original near and middle bands and the 5% exit allowance. This matches the site rule of trial 9. Both bounds ignore the group rejection step.

[The extended trial](results/reachBound16.json) closes at 3,840 triangles. At 3,584 and 3,712 triangles the search is inconclusive. A failed bound does not establish a reachable overflow or a minimum capacity. Allowing an extra 256 triangles would require 24 KiB just for the two FP32 position and UV streams. Both profiles use three vertices per triangle and a 16-byte vector for each stream. For the actual trade-off see the [matched valley costs](results/isolated16.csv) and the private colour comparisons.

## Reading the memory evidence

`ledger16.py` compares 58 runs of the minimum and extended-route play programs. It charges the heap high-water mark, reserves a full 128 KiB for stack and treats the embedded library, scene and stream sizes as components of the loaded image. It reads `sizeof` values directly from H16 startup records in the unfiltered PCSX2 logs. Use the same allocation account for all B15 and C16b measurements. The common terrain control uses the historical shared allowance.

The stripped bare program writes zero for its GS counter. Use the scene executable with both parts disabled for the terrain allocator stage, then add the actor and the buildings. Match only whole field names in the logs so that `legs=` never contributes to `gs=`. No allocator maximum depends on the number of route legs. The final inventory includes both standard and diagnostic runs. Costs come from standard runs alone.
