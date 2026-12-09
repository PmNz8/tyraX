# H2 Stage 4 | Renderer decision

The control is [the complete Stage 3 delivery](https://github.com/PmNz8/tyraX/commit/5607b6f5449634fc205ac3bb7bff429a6a56a2f8) on codex/h2-stage3. The remote head, pinned fixture and PR 7 backup branch were confirmed before work. The transport SHA-256 is 7de41d399cbd2812a4f294fcb9660f5a76f11e162ff8e45e9f7d96cca56d8062. The [game](../stage3/results/game.zip) and [input manifest](../stage3/results/manifest.json) are unchanged.

## Before candidate tests

Three current starts each of flight, turn and pivot used the recovered box_copy_blend_pack ELF f9ccd8150aac3deb42be894e9b94a969644aac19f4100e9af33bdd097e4db906. ISO hashes, normalized PCSX2 profile, camera samples and tracked work matched the archived cuts. The largest spans including the archived measurement were 0.000273 ms mean, 0.000082 median, 0.003010 P95, 0.001357 P99, 0.007125 maximum. At the stationary reveal all four samples gave 5.514547 ms.

Keep Stage 3 bands of 0.001 ms for means, 0.01 for percentiles and 0.05 for isolated observations. Review regressions against adjacent windows and repeated events. Require a reproducible work benefit with morph ON and no material regression, comparable output, matched RAM within 105% locally and globally, and no scored work above 10 ms. Use the existing raw RGB and surface tests and unchanged tolerances. Separate implementation counts from coverage, LOD output, publication timing and visual comparisons.

Test the cost of rebuilding pointer commands when only contents change, constructing temporary boxes on updates and retaining more complete packet bodies across returns. Evaluate each in isolation before combination. Only a promising locked candidate gets the full campaign. The final choice must justify its complexity.

Use a prepared external work directory per [Stage 3](../stage3/README.md#fresh-build-and-resume). From here run `py -3.14 -B s4lab.py $work controls`. A separate stage4 tree and runs/s4-* keep previous results intact. PR 7 remains frozen.
