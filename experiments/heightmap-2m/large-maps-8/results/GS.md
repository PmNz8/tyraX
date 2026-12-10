# Paired GS captures

Raw RGB differences in 8-bit channel values at the same logical step. Clear pixels use the exact GS sky colour. The edge column gives the largest vertical displacement of the top terrain pixel across all 448 columns. The last columns count sky pixels under terrain. Compare software GS readbacks at every available sample, before video compression. Recheck both control streams against the hashes from the stage 7 archive.

## Matched frames

| Route | Window | N | Mean-RGB | Peak-RGB | Step | Max-sky-XOR | Edge-px | Interior-before | Interior-after |
|---|---|---|---|---|---|---|---|---|---|
| flight | outbound | 173 | 0.0000 | 0.0000 | 0 | 0 | 0 | 2 | 2 |
| flight | turn | 35 | 0.4770 | 0.8578 | 398 | 0 | 0 | 1 | 1 |
| flight | back | 117 | 0.0327 | 0.3793 | 422 | 1 | 0 | 1 | 1 |
| flight | descent | 25 | 0.0000 | 0.0000 | 650 | 0 | 0 | 0 | 0 |
| flight | land | 50 | 0.0000 | 0.0000 | 700 | 0 | 0 | 1 | 1 |
| restore | pressure | 108 | 0.0000 | 0.0000 | 0 | 0 | 0 | 1 | 1 |
| restore | release | 15 | 0.0000 | 0.0000 | 216 | 0 | 0 | 0 | 0 |
| restore | after | 107 | 0.0000 | 0.0000 | 246 | 0 | 0 | 1 | 1 |

[Flight control](../../large-maps-7/results/final/gsFlight/gsFlight.mp4) · [Flight candidate](final/gsFlight/gsFlight.mp4) · [Restoration control](../../large-maps-7/results/final/gsRestore/gsRestore.mp4) · [Restoration candidate](final/gsRestore/gsRestore.mp4) · [Per-frame differences](gs.json)

The videos sample every second logical step at 30000/1001 fps. Readback follows the flip. The EE waits for the transfer, so these captures are unsuitable for service, DVD or pacing measurements. Matching controls do not force identical page or morph state. A difference alone does not establish a visible defect.

[Turn at 398](turn.png) | [Restoration at 244](restore.png). Left is stage 7. Right is stage 8. At the peak RGB difference, the downward view shows small changes in the texture pattern. The restoration pair shows the same ridge and foreground. The material repeats visibly in both. The two samples cannot rule out every temporal artifact.
