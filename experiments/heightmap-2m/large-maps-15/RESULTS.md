# Stage 15 qualification

**Outcome B. Use the gradual high-view allocation and the faster terrain emitter for further emulator tests.** The NW terrain path still has repeatable updates over 10 ms. The nominal campaign ran on PCSX2.

| Area | Result |
| --- | --- |
| Terrain quality | G95 passed 9180/9180 visible high-view updates across nine routes and 31052/31052 across the eight boundary routes. |
| Terrain service | Both NW speeds improved. Pressure entry and sustained packing still exceed 10 ms at repeatable camera poses. |
| Full scene and resources | Maximum bounded process 6,340,608 B, terrain 4,184,813 B including the shared reserve once, and VRAM 2,998,272 B. |
| GS and presentation | The two-disc, two-executable crossover recorded 2/31528 visible service overruns and 2 lost periods across eight starts. Historical A14 only timed the full alignment call. |
| Dragon and input | 0 poses penetrated more than 3 mm, 440/440 walking poses had support within 5 mm, and 0 left the camera frame. The standalone flight completed. One lost A hold required an explicit release and second press. |

## High-view allocation

A14 failed 17 of 924 visible updates on the original interiorband. At step 197 all seven pending target nodes had resident pages and seven outgoing nodes occupied the slots during morph retirement. The settled intended cut met G95. B15 ramps the projected lead from 0.40 to 0.55 between 57 and 61 degrees of camera pitch in the existing high-view branch. At the old worst camera the score improved from 2,157 to 2,234 of 2,304 hits. The new route minimum is 2,194/2,304. The independent highbank flight is frozen at 724e9bb8. The eight boundary routes reached a worst 98.911% and M1 passed 26,215 updates, against 26,215 in A14. [Per-route denominators](results/qualification15.json).

The constant 0.55 variant met G95 but moved the projected surface up to 3.28 pixels in critical interior frames. A14 and the gradual finalist peaked at 0.32 pixels in those windows. The matched motion study expands this comparison to every short high-view route and resamples its largest differences at 144 × 144. Independent actual emitted witnesses covered 3,952,503 triangles. Maximum height discrepancy was 0.00006104 m and maximum seam error was 0.00003052 m. [Paired surface motion](results/paired-motion15), [withdrawn candidate receipts](results/screening15/observations.json).

The original guest screenshot path overwrote 28,672 bytes of positions retained for the following frame. The dedicated film builds give those pixels a private aligned buffer. All 658 comparable NW frames, 71 corner frames and 190 high-interior frames matched exactly after that change. The emulator's own F8 captured 17 additional images from the actual minimal B15 on its DVD with guest readback disabled. Use the separate ZAPIS_GS executable for image capture. [Capture controls](results/capture15.json).

## Inclusive EE terrain service

| NW | A14 over 10 ms | B15 over 10 ms | A14 → B15 sustained mean | A14 → B15 entry mean |
| --- | ---: | ---: | ---: | ---: |
| 20 m/s, two starts each | 433/13074 | 215/13075 | 9.487 → 9.091 ms | 11.737 → 11.352 ms |
| 40 m/s, two starts each | 462/7876 | 219/7875 | 9.980 → 9.597 ms | 12.047 → 11.621 ms |

The separate profile measured NW40 sustained indexing at 2.661 → 2.531 ms and emission at 1.848 → 1.667 ms. B15 reuses a complete span only when its address, bank, generation, tile, geometry and stitch state still agree. The R5900 row path preserves triangle and vertex order. A preemptive pressure predictor at 7,040 triangles raised clear-state overruns and was dropped. Per-repetition timings include the full service and required synchronization. [Phase distributions](results/populations15.csv), [equal-work comparison](results/matched15.json), [memory deltas and selector work](results/comparison15.json).

## Streaming and standalone release

- tripB/long20-q1_10_1_3 travelled 6464.0 m, median 20.00 m/s, 131 evictions, 3,508,224 optical bytes and 3 stale completions. All final 256 stopped updates were recorded and 256 met G95.
- tripB/long40-q1_10_1_3 travelled 6464.0 m, median 40.00 m/s, 131 evictions, 3,508,224 optical bytes and 3 stale completions. All final 256 stopped updates were recorded and 256 met G95.
- returnB/long40-east_10_1_3 travelled 6464.0 m, median 40.00 m/s, 51 evictions, 2,136,064 optical bytes and 11 stale completions. All final 256 stopped updates were recorded and 256 met G95.

The independently rebuilt disc booted with HostFS disabled and its own startup ELF. The normal input route reached X=32562.5, Z=7639.2. The guest PAD matched 1412/1421 settled single-axis keyboard samples. Raw window-directed host edges, focus, guest axes, request, acceptance and rejection reasons remain in the private evidence package. The withdrawn controller attempt released orbit during its park and followed the boundary on the reverse leg. [Controller result](results/input-outcome15.json), [page readmission](results/journeys15.json), [source readiness](results/supply15.json).

The ordinary flight reproduced a lost A hold. Focus left the target between the last good sample at 5200 and the first neutral one at 5220. For 9 samples the pad remained connected, its axis was centred and the guest requested zero motion. The explicit release/repress at 5360 restored the raw axis and movement by 5400. This localizes the recorded loss upstream of game admission in the keyboard-to-PAD path. The Windows, Qt and PCSX2 contributions remain unresolved.

## GS crossover

| Executable and DVD | Visible updates | Over 16.683 ms | Lost periods | FINISH >2 ms | Worst FINISH |
| --- | ---: | ---: | ---: | ---: | ---: |
| gsHostA/DVD-A14 | 7882 | 1 | 1 | 4 | 18.570 ms |
| gsHostA/DVD-B15 | 7882 | 0 | 0 | 1 | 6.144 ms |
| gsHostB/DVD-A14 | 7882 | 0 | 0 | 0 | 1.621 ms |
| gsHostB/DVD-B15 | 7882 | 1 | 1 | 2 | 23.193 ms |

Both probe builds keep the same FINISH call sequence and include the same clock, CSR polling and host markers. The maximum difference between the EE and bus clocks was 0.001706 ms. Both observed overruns occurred while waiting for the requested FINISH. At the same positions, the other seven starts submitted the same geometry and completed the wait quickly. The underlying cause of these PCSX2 pauses and the behaviour on physical hardware remain open. [Event contexts and matched peers](results/gs15.json), [hardware and host correlation](results/summary-gs15.json).

## Reproduction

The measured playable and timed programs are from 6ae84a1b. A fresh extraction of the rebuild kit reproduced both programs and the complete 1,486,080,000-byte ISO byte-for-byte. The qualified schedule includes 195 independent starts and 0 overlaps. The original FP32 master and streamed pages are identified in the recovery instructions. [Rebuild guide](RESUME.md), [generated-source patch](results/A14-to-B15.patch), [complete build and run receipts](results/SOURCES.json).

| Artifact | SHA-256 |
| --- | --- |
| Playable ELF | `7d1cadca08751077ecb3646ac51650de7e2b5229feedbeae85007b9bc95dc648` |
| Full-scene timing ELF | `ff788de2284cfa2bb107574316163b9b97bd312799592f4127732f1e61f0ea33` |
| Standalone DVD | `95872d5580cc7c9e141a1e9a64d806e90b20aa114272817e19e2346a4ba6608b` |
| Private rebuild kit | `8ed15ed474be9e1f50609700290db56152449edea79892679ddf33c1960ae0cb` |
