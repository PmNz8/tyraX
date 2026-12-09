# H2 Stage 4 | Renderer decision

The control is [the complete Stage 3 delivery](https://github.com/PmNz8/tyraX/commit/5607b6f5449634fc205ac3bb7bff429a6a56a2f8) on codex/h2-stage3. The remote head, pinned fixture and PR 7 backup branch were confirmed before work. The transport SHA-256 is 7de41d399cbd2812a4f294fcb9660f5a76f11e162ff8e45e9f7d96cca56d8062. The [game](../stage3/results/game.zip) and [input manifest](../stage3/results/manifest.json) are unchanged.

## Before candidate tests

Three current starts each of flight, turn and pivot used the recovered box_copy_blend_pack ELF f9ccd8150aac3deb42be894e9b94a969644aac19f4100e9af33bdd097e4db906. ISO hashes, normalized PCSX2 profile, camera samples and tracked work matched the archived cuts. The largest spans including the archived measurement were 0.000273 ms mean, 0.000082 median, 0.003010 P95, 0.001357 P99, 0.007125 maximum. At the stationary reveal all four samples gave 5.514547 ms.

Keep Stage 3 bands of 0.001 ms for means, 0.01 for percentiles and 0.05 for isolated observations. Review regressions against adjacent windows and repeated events. Require a reproducible work benefit with morph ON and no material regression, comparable output, matched RAM within 105% locally and globally, and no scored work above 10 ms. Use the existing raw RGB and surface tests and unchanged tolerances. Separate implementation counts from coverage, LOD output, publication timing and visual comparisons.

Test the cost of rebuilding pointer commands when only contents change, constructing temporary boxes on updates and retaining more complete packet bodies across returns. Evaluate each in isolation before combination. Only a promising locked candidate gets the full campaign. The final choice must justify its complexity.

Use a prepared external work directory per [Stage 3](../stage3/README.md#fresh-build-and-resume). From here run `py -3.14 -B s4lab.py $work controls`. A separate stage4 tree and runs/s4-* keep previous results intact. PR 7 remains frozen.

## Gate A freeze

Only `links_bounds` advances, with the original 250 update lifetime and Stage 3 game settings unchanged. The light ELF is `da96c281026f549c94bafd49c1fae7626cf50b8b3ce91e3e5de126d79ddbe9f4`. Two independent trials averaged 3.70511 and 3.70510 ms moving versus 3.93345, and 4.46001 and 4.45888 ms in the difficult turn versus 4.68264. Charged short RAM matched the control. Seven RGB views, 63 surfaces and the separate command and bounds checks passed.

Reject extended retention even when conditioned on strip activity. Relative to the selected pair, its extra saving averaged 0.000225 ms in one exploratory lap. It used another 12,160 B of envelope and showed an isolated 0.388 ms loss against control on resuming motion. The pure pair keeps normal eviction. The long stationary reveal remains expensive. No retuning after this point.

Use `py -3.14 -B campaign.py $work build main controls` for the five additional diagnostic links, 12 light boots, five paired zeros, manual and bad-input smoke tests and selected diagnostics. The earlier probe link and light screen are reused. Only index zero of each boot is excluded. No emulator runs overlap.
