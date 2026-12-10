# Paired GS captures

Raw RGB differences in 8-bit channel values at the same logical step. Clear pixels use the exact GS sky colour. The edge column gives the largest vertical displacement of the top terrain pixel across all 448 columns. The last columns count sky pixels under terrain. The pressure pair is an exact byte comparison of the two raw GS streams.

## Matched frames

| Route | Window | N | Mean-RGB | Peak-RGB | Step | Max-sky-XOR | Edge-px | Interior-before | Interior-after |
|---|---|---|---|---|---|---|---|---|---|
| flight | outbound | 173 | 0.2833 | 0.5134 | 182 | 1 | 1 | 3 | 2 |
| flight | turn | 35 | 0.5264 | 1.0929 | 382 | 0 | 0 | 1 | 1 |
| flight | back | 117 | 0.2192 | 0.4311 | 474 | 1 | 0 | 1 | 1 |
| flight | descent | 25 | 0.1347 | 0.1972 | 680 | 1 | 1 | 0 | 0 |
| flight | land | 50 | 0.0024 | 0.0443 | 700 | 0 | 0 | 1 | 1 |
| restore | pressure | 108 | 0.0000 | 0.0000 | 0 | 0 | 0 | 1 | 1 |
| restore | release | 15 | 0.0000 | 0.0000 | 216 | 0 | 0 | 0 | 0 |
| restore | after | 107 | 0.0000 | 0.0000 | 246 | 0 | 0 | 1 | 1 |

[Flight control](control/gsFlight/gsFlight.mp4) · [Flight candidate](final/gsFlight/gsFlight.mp4) · [Restoration control](visualBase/gsRestore/gsRestore.mp4) · [Restoration candidate](final/gsRestore/gsRestore.mp4) · [Per-frame differences](gs.json)

The videos sample every second logical step at 30000/1001 fps. Readback follows the flip. The EE waits for the transfer, so these captures are unsuitable for service, DVD or pacing measurements. Matching controls do not force identical page or morph state. A difference alone does not establish a visible defect.
