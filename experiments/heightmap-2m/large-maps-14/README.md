# Budgeted terrain packing on the 32 km DVD map

The [qualification report](RESULTS.md) covers the selected release, remaining 10 ms overruns, high-view detail, animated dragon contact and reproduction. Use the [resume procedure](RESUME.md) to rebuild the playable DVD or inspect a recorded trial.

Stage 14 starts at the archive commit f2cb2ccb255dea3be03b9dcbaf32a60c6991e3f4 of draft PR 21. A13 uses the archived B13 executable for each historical scenario. Both arms use the B13 disc for paired measurement. The baseline terrain-only NW and original east route run before candidate selection.

The two new threshold routes begin at (1000,18727) and (998,1006), fly across the 1024 m decision boundary, climb from 60 m to 84 m and descend, cross pitch hysteresis in both directions and orbit the stationary pilot. The unused approach and turning routes start at (278,302) and (158,34). Their inputs are frozen in tour14.hpp before selection. The new route numbers exist only in the extended diagnostic controls and finalists. Ordinary inputs use the original controller.

The paired historical comparison retains the same camera and actor controls. Experiments on the dragon are qualified separately. The ceiling remains 192 active nodes, 51 pages and 7168 triangles. A measured partial result is an acceptable outcome.

The first candidate reuses published parent and adjacent slot identities, classifies the two exposed child edges once per leaf and reads interior height grids directly on prefix cuts. The second additionally retains previously emitted triangles when the leaf ID, mask, stitches, collapsed edges, height update, bank and unwritten byte interval all agree. Both retain the exact seven-step prefix search and its contact-first rank.

The third emitter expands shared tile vertices once per visible tile. A separate profile build records the inclusive order, index and emission cycles, range and leaf visits and pack calls without entering the timing qualification. The optional contact experiment enforces support under all 287 posed vertices during low flight and landing and re-aims the chase view if terrain raises the eye. Historical timing pairs disable that experiment.

The fourth candidate forms conservative vertical bounds for the full published subtree after baking. A membership change invalidates them. Prefix traversal can exclude the entire subtree or pass a fully contained frustum plane down to every child. Root samples and parent envelopes are included when checking the split itself.

The fifth candidate reuses vertical visibility only while the identical view orientation and an explicit translation margin certify every plane sign. It repeats the horizontal test and invalidates newly baked slots. The threshold sweep uses the real persistent selector in both directions. The dragon reducer reconstructs all 287 animated vertices through the transition and walking phases.

The NW40 screen selected strategy 5 for qualification. The 3,937 visible frames included 221 over 10 ms and its mean sustained pack was 4.667 ms. The archived control replay had 416/3,938 and 5.750 ms. Strategy 1 had 242/3,938, strategy 2 had 304/3,938, strategy 3 had 438/3,938 and strategy 4 had 236/3,937. The finalist keys its view epoch from the final submitted camera, including the optional terrain-induced change in pitch. The full optical matrix is in matrix14.py.

The [screening receipts](results/screen14.json) retain the four pressure populations. The diagnostic [baseline profile](results/profile14.json) averaged 473 range visits, 321 emitted leaves and one final pack during sustained NW40 pressure. The [stateful offline sweep](results/threshold-offline14.json) met G95 on all 168 poses. The original population reducer reproduces the [stage 13 reference counts](results/archival-counter14.json).

The moving side and corner threshold routes exposed five and nine G95 misses on both A13 and the unchanged-camera B14. At 84.29 m and 61.52° the interior plan had dropped to 168 slots just beyond the 1024 m zone. The 48-square observations attributed the misses to LOD spacing. The follow-up screens a projected footprint everywhere against a finite overlap set by the far ground-ray distance at the existing 60° field of view. These two threshold routes are now tuning inputs. The separate approach and turning routes retain their original definitions.

Both corrections passed the 170 recorded-camera screening poses. The finite overlap passed 33 of 45 additional side and interior poses. Applying the existing high-view rule throughout the map passed all 45 and removes the 1024 m transition entirely. It is the selected repair for the integrated qualification. A further EE holdout crosses height and pitch thresholds at (20137,15259), with an initial heading of −33.75°. This location was frozen before observing its EE result. The ordinary pilot, steep-view height threshold, M1 and hard submission cap retain their existing settings.
