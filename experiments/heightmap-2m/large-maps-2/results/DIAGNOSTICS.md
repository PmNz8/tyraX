# Additional diagnostics

First counts a crossing on or before +30. At30 is the exact deadline. Held requires every remaining update through the end of the event. DataLate and LateWithData partition missed deadlines.

| Cut | Set | Events | Data30 | First | At30 | Held | LateWithData | DataLate |
|---|---|---|---|---|---|---|---|---|
| view | regular | 28 | 15 | 0 | 0 | 0 | 15 | 13 |
| view | high | 4 | 3 | 0 | 0 | 0 | 3 | 1 |
| axis | regular | 28 | 15 | 0 | 0 | 0 | 15 | 13 |
| axis | high | 4 | 1 | 0 | 0 | 0 | 1 | 3 |
| hull | regular | 28 | 24 | 18 | 11 | 9 | 13 | 4 |
| hull | high | 4 | 4 | 3 | 3 | 1 | 1 | 0 |
| belt | regular | 28 | 25 | 22 | 14 | 13 | 11 | 3 |
| belt | high | 4 | 4 | 3 | 3 | 1 | 1 | 0 |

## Publication and spacing

Same 144-unit cone, eight steps, 972 input samples. A causal screen only.

| Ladder | IO | Policy | Passing | Cold30 | GridPeak | TriPeak | InputPeak | Reads | Δm |
|---|---|---|---|---|---|---|---|---|---|
| full | disc | serial | 72.81% | 14.54% | 8748 | 5323 | 972 | 21 | 14.328 |
| full | disc | overlap | 73.63% | 29.59% | 7776 | 5323 | 972 | 21 | 14.328 |
| full | ideal | serial | 73.27% | 20.07% | 8748 | 5323 | 972 | 21 | 14.328 |
| full | ideal | overlap | 77.56% | 94.26% | 10530 | 5323 | 972 | 21 | 14.328 |
| sparse | disc | serial | 69.05% | 29.95% | 6960 | 5761 | 948 | 16 | 8.281 |
| sparse | disc | overlap | 69.27% | 35.90% | 6914 | 5761 | 948 | 16 | 8.281 |
| sparse | ideal | serial | 69.80% | 45.58% | 6960 | 5761 | 948 | 16 | 8.281 |
| sparse | ideal | overlap | 72.31% | 85.46% | 8278 | 5761 | 948 | 16 | 8.281 |
| mixed | disc | serial | 68.37% | 8.43% | 8895 | 5560 | 972 | 21 | 9.547 |
| mixed | disc | overlap | 68.59% | 13.71% | 9127 | 5656 | 972 | 21 | 9.547 |
| mixed | ideal | serial | 68.77% | 22.04% | 8895 | 5540 | 972 | 21 | 9.547 |
| mixed | ideal | overlap | 72.57% | 81.17% | 9462 | 5656 | 972 | 21 | 9.547 |

## Matched spacing on belt

| Route | Ladder | Passing | Pass30 | Reads | Bytes | Prep | Inputs | GridVertices | GridB | BoundsB | Records | PeakTri |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| turn | full | 84.80% | 4 | 18 | 421888 | 251 | 20331 | 453762 | 1815048 | 162648 | 5030421 | 5531 |
| turn | sparse | 81.85% | 1 | 12 | 294912 | 108 | 19980 | 534441 | 2137764 | 159840 | 5743629 | 6889 |
| turn | mixed | 80.22% | 1 | 19 | 391168 | 181 | 19237 | 578066 | 2312264 | 153896 | 4492794 | 4971 |
| ridge | full | 84.73% | 2 | 24 | 460800 | 438 | 35478 | 1186731 | 4746924 | 283824 | 7255194 | 6145 |
| ridge | sparse | 78.14% | 1 | 17 | 325632 | 203 | 32667 | 1157871 | 4631484 | 261336 | 7655130 | 6385 |
| ridge | mixed | 82.92% | 1 | 21 | 403456 | 323 | 31571 | 1114633 | 4458532 | 252568 | 7678767 | 5751 |
| start | full | 65.35% | 0 | 12 | 292864 | 192 | 15552 | 200718 | 802872 | 124416 | 2074104 | 5058 |
| start | sparse | 63.78% | 0 | 11 | 204800 | 48 | 11376 | 182360 | 729440 | 91008 | 2071851 | 5063 |
| start | mixed | 64.09% | 0 | 11 | 208896 | 120 | 13464 | 226746 | 906984 | 107712 | 2172069 | 5407 |

## Prediction and paired reads on turn

Pre is the forward interval in seconds for a complete forecast cut. Loss includes stale, wasted and unused resident bytes. Outstanding jobs remain separate.

| Cut | IO | Pre | Pair | Passing | Reads | Bytes | Loss | Tests |
|---|---|---|---|---|---|---|---|---|
| hull | disc | 0 | 0 | 77.60% | 24 | 452608 | 0 | 61058 |
| hull | disc | 1 | 0 | 77.60% | 26 | 489472 | 36864 | 120622 |
| hull | disc | 0 | 1 | 79.17% | 19 | 442368 | 0 | 61058 |
| hull | disc | 1 | 1 | 79.17% | 21 | 479232 | 36864 | 120622 |
| hull | slow | 0 | 0 | 60.04% | 24 | 452608 | 0 | 61058 |
| hull | slow | 1 | 0 | 60.04% | 26 | 489472 | 36864 | 120622 |
| hull | slow | 0 | 1 | 60.25% | 23 | 450560 | 0 | 61058 |
| hull | slow | 1 | 1 | 60.25% | 25 | 487424 | 36864 | 120622 |
| belt | disc | 0 | 0 | 83.42% | 23 | 432128 | 20480 | 60790 |
| belt | disc | 1 | 0 | 83.42% | 25 | 468992 | 57344 | 120022 |
| belt | disc | 0 | 1 | 84.80% | 18 | 421888 | 0 | 60790 |
| belt | disc | 1 | 1 | 84.80% | 19 | 456704 | 36864 | 120022 |
| belt | slow | 0 | 0 | 66.20% | 22 | 411648 | 0 | 60790 |
| belt | slow | 1 | 0 | 66.20% | 24 | 448512 | 36864 | 120022 |
| belt | slow | 0 | 1 | 66.96% | 19 | 405504 | 0 | 60790 |
| belt | slow | 1 | 1 | 66.96% | 21 | 442368 | 36864 | 120022 |

## Collision request sensitivity

First is the first update with a native collision. Gaps counts unavailable collision updates after that first success. Stationary reserves the boundary neighbourhood even at rest. Motion only requests it on measured sub-guard movement. Both predict the native page 0.4 seconds ahead at speed.

| Route | Cut | Policy | First | Gaps | Pass30 | Passing | Reads | Bytes |
|---|---|---|---|---|---|---|---|---|
| high | hull | ordinary | 3 | 4 | 3 | 89.71% | 27 | 524288 |
| high | hull | stationary | 3 | 0 | 3 | 89.71% | 27 | 524288 |
| high | hull | motion | 3 | 0 | 3 | 89.71% | 27 | 524288 |
| high | belt | ordinary | 3 | 6 | 3 | 89.43% | 27 | 575488 |
| high | belt | stationary | 3 | 0 | 3 | 89.43% | 27 | 575488 |
| high | belt | motion | 3 | 0 | 3 | 89.43% | 27 | 575488 |
| descent | hull | ordinary | 3 | 11 | 1 | 90.13% | 34 | 661504 |
| descent | hull | stationary | 3 | 0 | 1 | 90.13% | 34 | 661504 |
| descent | hull | motion | 3 | 0 | 1 | 90.13% | 34 | 661504 |
| descent | belt | ordinary | 3 | 11 | 1 | 86.03% | 34 | 645120 |
| descent | belt | stationary | 3 | 0 | 1 | 86.03% | 34 | 645120 |
| descent | belt | motion | 3 | 0 | 1 | 86.03% | 34 | 645120 |
| jitter | hull | ordinary | 4 | 2 | 1 | 81.34% | 21 | 430080 |
| jitter | hull | stationary | 4 | 0 | 1 | 81.41% | 22 | 432128 |
| jitter | hull | motion | 4 | 2 | 1 | 81.34% | 21 | 430080 |
| jitter | belt | ordinary | 4 | 2 | 1 | 80.01% | 21 | 428032 |
| jitter | belt | stationary | 4 | 0 | 1 | 80.08% | 22 | 430080 |
| jitter | belt | motion | 4 | 2 | 1 | 80.01% | 21 | 428032 |
| turn | hull | ordinary | 3 | 0 | 3 | 79.17% | 19 | 442368 |
| turn | hull | stationary | 3 | 0 | 3 | 79.17% | 19 | 442368 |
| turn | hull | motion | 3 | 0 | 3 | 79.17% | 19 | 442368 |
| turn | belt | ordinary | 3 | 0 | 4 | 84.80% | 18 | 421888 |
| turn | belt | stationary | 3 | 0 | 4 | 84.80% | 18 | 421888 |
| turn | belt | motion | 3 | 0 | 4 | 84.80% | 18 | 421888 |
| ridge | hull | ordinary | 3 | 0 | 2 | 80.02% | 23 | 458752 |
| ridge | hull | stationary | 3 | 0 | 2 | 80.02% | 23 | 458752 |
| ridge | hull | motion | 3 | 0 | 2 | 80.02% | 23 | 458752 |
| ridge | belt | ordinary | 3 | 0 | 2 | 84.73% | 24 | 460800 |
| ridge | belt | stationary | 3 | 0 | 2 | 84.73% | 24 | 460800 |
| ridge | belt | motion | 3 | 0 | 2 | 84.73% | 24 | 460800 |
| pressure | hull | ordinary | 3 | 0 | 1 | 59.60% | 19 | 475136 |
| pressure | hull | stationary | 3 | 0 | 0 | 54.21% | 22 | 432128 |
| pressure | hull | motion | 3 | 0 | 1 | 59.60% | 19 | 475136 |
| pressure | belt | ordinary | 3 | 0 | 1 | 58.56% | 18 | 471040 |
| pressure | belt | stationary | 3 | 0 | 0 | 53.92% | 22 | 430080 |
| pressure | belt | motion | 3 | 0 | 1 | 58.56% | 18 | 471040 |
| stress | hull | ordinary | 13 | 20 | 0 | 56.44% | 39 | 753664 |
| stress | hull | stationary | 13 | 20 | 0 | 55.16% | 38 | 751616 |
| stress | hull | motion | 13 | 20 | 0 | 56.44% | 39 | 753664 |
| stress | belt | ordinary | 13 | 20 | 0 | 55.78% | 40 | 772096 |
| stress | belt | stationary | 13 | 20 | 0 | 54.80% | 40 | 772096 |
| stress | belt | motion | 13 | 20 | 0 | 55.78% | 40 | 772096 |
| valley | hull | ordinary | 3 | 0 | 1 | 84.36% | 27 | 522240 |
| valley | hull | stationary | 3 | 0 | 1 | 84.36% | 27 | 522240 |
| valley | hull | motion | 3 | 0 | 1 | 84.36% | 27 | 522240 |
| valley | belt | ordinary | 3 | 0 | 2 | 87.57% | 26 | 538624 |
| valley | belt | stationary | 3 | 0 | 2 | 87.57% | 26 | 538624 |
| valley | belt | motion | 3 | 0 | 2 | 87.57% | 26 | 538624 |

## Split time attribution

Shares count split-updates. The last three columns refer to durations between data availability and a full interior phase in one continuous demand. Open or cancelled observations have no invented completion time.

| Route | Cut | continuity | oldCut | support | work | transfer | queue | noPage | fence | Observed | Censored | P95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| turn | view | 24.03% | 12.44% | 23.36% | 2.86% | 15.29% | 22.02% | 0.00% | 0.00% | 61 | 9 | 26.0 |
| turn | axis | 22.52% | 13.22% | 26.81% | 2.58% | 13.17% | 21.69% | 0.00% | 0.00% | 62 | 4 | 38.95 |
| turn | hull | 43.47% | 18.62% | 3.31% | 6.73% | 8.65% | 19.21% | 0.00% | 0.00% | 445 | 33 | 31.0 |
| turn | belt | 40.66% | 8.96% | 4.67% | 1.76% | 14.17% | 29.79% | 0.00% | 0.00% | 266 | 43 | 32.0 |
| ridge | view | 25.67% | 33.68% | 25.00% | 1.45% | 7.62% | 6.59% | 0.00% | 0.00% | 138 | 41 | 42.0 |
| ridge | axis | 26.93% | 29.02% | 26.60% | 1.36% | 8.28% | 7.80% | 0.00% | 0.00% | 116 | 64 | 40.25 |
| ridge | hull | 45.71% | 25.19% | 4.30% | 4.11% | 8.90% | 11.78% | 0.00% | 0.00% | 642 | 142 | 28.0 |
| ridge | belt | 43.84% | 19.29% | 6.22% | 1.72% | 11.61% | 17.32% | 0.00% | 0.00% | 488 | 68 | 30.3 |
| pressure | view | 6.62% | 0.00% | 14.96% | 0.57% | 5.89% | 71.97% | 0.00% | 0.00% | 40 | 0 | 34.55 |
| pressure | axis | 8.11% | 0.00% | 10.86% | 1.19% | 7.27% | 72.57% | 0.00% | 0.00% | 40 | 0 | 22.1 |
| pressure | hull | 9.13% | 0.00% | 8.57% | 0.40% | 4.36% | 77.54% | 0.00% | 0.00% | 192 | 0 | 203.0 |
| pressure | belt | 10.20% | 0.00% | 5.61% | 0.60% | 4.55% | 79.04% | 0.00% | 0.00% | 192 | 0 | 199.45 |
| long | view | 31.38% | 55.18% | 8.98% | 0.25% | 2.52% | 1.69% | 0.00% | 0.00% | 1012 | 186 | 38.0 |
| long | axis | 31.91% | 46.82% | 17.06% | 0.28% | 2.41% | 1.52% | 0.00% | 0.00% | 1072 | 164 | 37.0 |
| long | hull | 51.44% | 42.39% | 0.43% | 0.85% | 1.96% | 2.93% | 0.00% | 0.00% | 4211 | 1111 | 22.5 |
| long | belt | 49.52% | 41.79% | 0.73% | 0.29% | 3.19% | 4.48% | 0.00% | 0.00% | 3634 | 2110 | 20.0 |
| exchange | view | 31.37% | 55.97% | 8.72% | 0.08% | 2.00% | 1.86% | 0.00% | 0.00% | 1438 | 268 | 38.0 |
| exchange | hull | 51.03% | 43.10% | 0.93% | 0.32% | 1.62% | 2.99% | 0.00% | 0.00% | 5812 | 1647 | 21.0 |
| exchange | belt | 48.66% | 42.76% | 0.95% | 0.11% | 2.41% | 5.10% | 0.00% | 0.00% | 5124 | 3100 | 20.0 |
| stress | view | 11.46% | 9.11% | 8.99% | 1.58% | 18.87% | 49.99% | 0.00% | 0.00% | 109 | 91 | 54.6 |
| stress | axis | 12.27% | 15.46% | 4.09% | 1.88% | 20.35% | 45.96% | 0.00% | 0.00% | 111 | 89 | 47.0 |
| stress | hull | 18.28% | 1.65% | 3.55% | 3.71% | 17.54% | 55.27% | 0.00% | 0.00% | 488 | 433 | 27.0 |
| stress | belt | 18.11% | 1.54% | 4.96% | 3.56% | 17.13% | 54.70% | 0.00% | 0.00% | 482 | 439 | 28.0 |

## Back pressure inside Queue

Stall is updates with queued work and a free transfer slot but no eligible cache victim. NoVictim and Channel split the Queue column above in split-updates. AllPinned and Fence are separate split causes, followed by physical record counts. A needed higher-priority page may prevent replacement even when it has no grid pin.

| Route | Cut | Stall | NoVictim | Channel | AllPinned | Fence | Refused | Late | Evict | Reload |
|---|---|---|---|---|---|---|---|---|---|---|
| pressure | view | 170 | 2720 | 325 | 0 | 0 | 0 | 0 | 0 | 0 |
| pressure | axis | 170 | 2210 | 295 | 0 | 0 | 0 | 0 | 0 | 0 |
| pressure | hull | 167 | 15509 | 2192 | 0 | 0 | 2 | 0 | 1 | 1 |
| pressure | belt | 167 | 14684 | 1942 | 0 | 0 | 2 | 0 | 1 | 1 |
| stress | view | 0 | 0 | 3376 | 0 | 0 | 0 | 4 | 0 | 0 |
| stress | axis | 0 | 0 | 2934 | 0 | 0 | 0 | 4 | 0 | 0 |
| stress | hull | 0 | 0 | 15930 | 0 | 0 | 0 | 4 | 0 | 0 |
| stress | belt | 0 | 0 | 15885 | 0 | 0 | 0 | 4 | 0 | 0 |
| long | view | 0 | 0 | 384 | 0 | 0 | 0 | 2 | 31 | 15 |
| long | axis | 0 | 0 | 335 | 0 | 0 | 0 | 9 | 33 | 17 |
| long | hull | 0 | 0 | 1991 | 0 | 0 | 0 | 0 | 65 | 35 |
| long | belt | 0 | 0 | 1915 | 0 | 0 | 0 | 9 | 58 | 29 |
| turn | view | 0 | 0 | 393 | 0 | 0 | 0 | 0 | 0 | 0 |
| turn | axis | 0 | 0 | 420 | 0 | 0 | 0 | 0 | 0 | 0 |
| turn | hull | 0 | 0 | 2019 | 0 | 0 | 0 | 0 | 0 | 0 |
| turn | belt | 0 | 0 | 1959 | 0 | 0 | 0 | 0 | 0 | 0 |

## Five updates around each turn peak

| Cut | Peak | Frame | New | Refresh | Vertices | GridB | BoundsB | Tri | Records | OutputB | NativePackNs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| view | blendVertices | 298 | 1 | 8 | 648 | 3240 | — | 6712 | 13486 | 431552 | — |
| view | blendVertices | 299 | 0 | 10 | 810 | 3240 | — | 6712 | 13486 | 431552 | — |
| view | blendVertices | 300 | 0 | 11 | 891 | 3564 | — | 6712 | 13486 | 431552 | — |
| view | blendVertices | 301 | 0 | 11 | 891 | 3564 | — | 6712 | 13486 | 431552 | — |
| view | blendVertices | 302 | 1 | 9 | 729 | 3564 | — | 6704 | 13462 | 430784 | — |
| view | triangles | 98 | 0 | 3 | 243 | 972 | — | 6704 | 13462 | 430784 | — |
| view | triangles | 99 | 0 | 3 | 243 | 972 | — | 6704 | 13462 | 430784 | — |
| view | triangles | 100 | 1 | 4 | 324 | 1944 | — | 6712 | 13486 | 431552 | — |
| view | triangles | 101 | 0 | 5 | 405 | 1620 | — | 6712 | 13486 | 431552 | — |
| view | triangles | 102 | 0 | 5 | 405 | 1620 | — | 6712 | 13486 | 431552 | — |
| axis | blendVertices | 78 | 0 | 12 | 972 | 3888 | — | 6704 | 13462 | 430784 | — |
| axis | blendVertices | 79 | 0 | 11 | 891 | 3564 | — | 6608 | 13274 | 424768 | — |
| axis | blendVertices | 80 | 1 | 14 | 1134 | 5184 | — | 6712 | 13486 | 431552 | — |
| axis | blendVertices | 81 | 0 | 14 | 1134 | 4536 | — | 6712 | 13486 | 431552 | — |
| axis | blendVertices | 82 | 1 | 10 | 810 | 3888 | — | 6504 | 13062 | 417984 | — |
| axis | triangles | 313 | 0 | 2 | 162 | 648 | — | 6616 | 13298 | 425536 | — |
| axis | triangles | 314 | 0 | 2 | 162 | 648 | — | 6616 | 13298 | 425536 | — |
| axis | triangles | 315 | 1 | 2 | 162 | 1296 | — | 6720 | 13510 | 432320 | — |
| axis | triangles | 316 | 0 | 2 | 162 | 648 | — | 6720 | 13510 | 432320 | — |
| axis | triangles | 317 | 0 | 2 | 162 | 648 | — | 6720 | 13510 | 432320 | — |
| hull | blendVertices | 124 | 0 | 137 | 11097 | 44388 | 0 | 1532 | 4596 | 147072 | 114900 |
| hull | blendVertices | 125 | 0 | 137 | 11097 | 44388 | 0 | 1532 | 4596 | 147072 | 103100 |
| hull | blendVertices | 126 | 1 | 139 | 11259 | 45036 | 648 | 1534 | 4602 | 147264 | 99000 |
| hull | blendVertices | 127 | 12 | 108 | 8748 | 34992 | 7776 | 1753 | 5259 | 168288 | 169200 |
| hull | blendVertices | 128 | 12 | 93 | 7533 | 30132 | 7776 | 2001 | 6003 | 192096 | 119800 |
| hull | triangles | 53 | 0 | 22 | 1782 | 7128 | 0 | 5358 | 16074 | 514368 | 164100 |
| hull | triangles | 54 | 0 | 24 | 1944 | 7776 | 0 | 5340 | 16020 | 512640 | 163400 |
| hull | triangles | 55 | 2 | 23 | 1863 | 7452 | 1296 | 5514 | 16542 | 529344 | 159900 |
| hull | triangles | 56 | 0 | 18 | 1458 | 5832 | 0 | 5500 | 16500 | 528000 | 156800 |
| hull | triangles | 57 | 0 | 18 | 1458 | 5832 | 0 | 5490 | 16470 | 527040 | 169400 |
| belt | blendVertices | 18 | 9 | 110 | 8910 | 35640 | 5832 | 3135 | 9405 | 300960 | 103300 |
| belt | blendVertices | 19 | 0 | 110 | 8910 | 35640 | 0 | 3133 | 9399 | 300768 | 85100 |
| belt | blendVertices | 20 | 11 | 121 | 9801 | 39204 | 7128 | 3130 | 9390 | 300480 | 96100 |
| belt | blendVertices | 21 | 0 | 119 | 9639 | 38556 | 0 | 3126 | 9378 | 300096 | 114400 |
| belt | blendVertices | 22 | 12 | 113 | 9153 | 36612 | 7776 | 3434 | 10302 | 329664 | 102500 |
| belt | triangles | 65 | 0 | 21 | 1701 | 6804 | 0 | 5466 | 16398 | 524736 | 183600 |
| belt | triangles | 66 | 0 | 21 | 1701 | 6804 | 0 | 5448 | 16344 | 523008 | 243000 |
| belt | triangles | 67 | 1 | 18 | 1458 | 5832 | 648 | 5531 | 16593 | 530976 | 211800 |
| belt | triangles | 68 | 0 | 17 | 1377 | 5508 | 0 | 5511 | 16533 | 529056 | 158200 |
| belt | triangles | 69 | 1 | 15 | 1215 | 4860 | 648 | 5497 | 16491 | 527712 | 168100 |

## Per-update validation

Relapses and ColGap start with the first safe observation. Below and minimum clearance include startup. The final five fields compare submitted triangles against the displayed grid, separately from master quality. Over counts depth differences greater than 0.1 mm.

| Route | Cut | Safe | Relapses | ColGap | Below | MinClear_m | Rays | Missing | Extra | Over | Max_mm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| turn | view | 10 | 0 | 0 | 0 | 11.148 | — | — | — | — | — |
| ridge | view | 22 | 21 | 0 | 0 | 4.223 | — | — | — | — | — |
| lap | view | 16 | 19 | 0 | 0 | 8.344 | — | — | — | — | — |
| long | view | 3 | 0 | 0 | 0 | 11.993 | — | — | — | — | — |
| walk | view | 21 | 0 | 0 | 0 | 1.618 | — | — | — | — | — |
| high | view | 28 | 69 | 4 | 2 | -2.099 | — | — | — | — | — |
| start | view | 32 | 0 | 0 | 11 | -2.099 | — | — | — | — | — |
| pressure | view | 3 | 0 | 0 | 0 | 12.0 | — | — | — | — | — |
| valley | view | 35 | 0 | 0 | 7 | -2.663 | — | — | — | — | — |
| turn | axis | 10 | 0 | 0 | 0 | 11.148 | — | — | — | — | — |
| ridge | axis | 20 | 23 | 0 | 0 | 4.223 | — | — | — | — | — |
| lap | axis | 16 | 19 | 0 | 0 | 8.344 | — | — | — | — | — |
| long | axis | 3 | 0 | 0 | 0 | 11.988 | — | — | — | — | — |
| walk | axis | 21 | 0 | 0 | 0 | 1.618 | — | — | — | — | — |
| high | axis | 28 | 71 | 6 | 2 | -2.099 | — | — | — | — | — |
| start | axis | 32 | 0 | 0 | 11 | -2.099 | — | — | — | — | — |
| pressure | axis | 3 | 0 | 0 | 0 | 12.0 | — | — | — | — | — |
| valley | axis | 35 | 0 | 0 | 7 | -2.663 | — | — | — | — | — |
| turn | hull | 14 | 0 | 0 | 0 | 11.148 | 831744 | 0 | 0 | 51 | 0.46496 |
| ridge | hull | 23 | 0 | 0 | 0 | 4.223 | 1453824 | 0 | 0 | 28 | 0.27895 |
| lap | hull | 18 | 2 | 0 | 0 | 8.344 | 4361472 | 0 | 0 | 613 | 0.49117 |
| long | hull | 3 | 0 | 0 | 0 | 12.0 | 14102784 | 0 | 0 | 499 | 5.04859 |
| walk | hull | 21 | 0 | 0 | 0 | 1.682 | 969984 | 0 | 0 | 97 | 0.78451 |
| high | hull | 20 | 4 | 4 | 2 | -2.099 | 2075904 | 0 | 0 | 4 | 0.12528 |
| start | hull | 20 | 0 | 0 | 14 | -2.099 | 347904 | 0 | 0 | 3 | 0.11781 |
| pressure | hull | 3 | 0 | 0 | 0 | 12.0 | 1246464 | 0 | 0 | 1 | 0.46313 |
| valley | hull | 23 | 0 | 0 | 8 | -2.663 | 1384704 | 0 | 0 | 296 | 1.27206 |
| turn | belt | 14 | 0 | 0 | 0 | 11.148 | 831744 | 0 | 0 | 12 | 0.46496 |
| ridge | belt | 23 | 0 | 0 | 0 | 4.223 | 1453824 | 0 | 0 | 32 | 0.27895 |
| lap | belt | 18 | 2 | 0 | 0 | 8.344 | 4361472 | 0 | 0 | 497 | 0.49117 |
| long | belt | 3 | 0 | 0 | 0 | 12.0 | 14102784 | 0 | 0 | 499 | 5.04859 |
| walk | belt | 21 | 0 | 0 | 0 | 1.694 | 969984 | 0 | 0 | 112 | 0.74534 |
| high | belt | 21 | 6 | 6 | 2 | -2.099 | 2075904 | 0 | 0 | 4 | 0.12528 |
| start | belt | 21 | 0 | 0 | 14 | -2.099 | 347904 | 0 | 0 | 0 | 0.04756 |
| pressure | belt | 3 | 0 | 0 | 0 | 12.0 | 1246464 | 0 | 0 | 1 | 0.46313 |
| valley | belt | 23 | 0 | 0 | 8 | -2.663 | 1384704 | 0 | 0 | 282 | 1.27206 |
