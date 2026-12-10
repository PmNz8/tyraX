# Paired PC regression

Replayed the unchanged stage 4 policy and control drivers. Compared stage 6 against the corrected stage 5 delivery at every step. Columns for counter instrumentation, lookup work and guard fallbacks may differ. The compatibility key C1 names the driver in the file and the 144² column.

## All traces

| Trial | Steps | CRC | Decisions | Cells | Clipped | Survivors | Mismatch | Peak-edge |
|---|---|---|---|---|---|---|---|---|
| arc-disc-r4096-w32768-cap3000 | 541 | same | same | 5025600 | 898924 | 0 | 0 | 0.00003052 |
| arc-disc-r4096-w32768-cap4500 | 541 | same | same | 5507184 | 944754 | 0 | 0 | 0.00003052 |
| arc-disc-r4096-w32768-delay | 541 | same | same | 5507184 | 944754 | 0 | 0 | 0.00003052 |
| arc-disc-r4096-w32768 | 541 | same | same | 5507184 | 944754 | 0 | 0 | 0.00003052 |
| breakwater-disc-r4096-w32768 | 601 | same | same | 6129600 | 1088365 | 0 | 0 | 0.00003052 |
| crossing-disc-r4096-w32768 | 781 | same | same | 8039136 | 1353492 | 0 | 0 | 0.00003052 |
| descent-disc-r4096-w32768-cap3000 | 3001 | same | same | 22525584 | 3703731 | 0 | 0 | 0.00003052 |
| descent-disc-r4096-w32768-cap4500 | 3001 | same | same | 29565648 | 4335009 | 0 | 0 | 0.00003052 |
| descent-disc-r4096-w32768 | 3001 | same | same | 30163680 | 4389736 | 0 | 0 | 0.00003052 |
| edge-disc-r4096-w32768-cap3000 | 442 | same | same | 940000 | 129259 | 0 | 0 | 0.00003052 |
| edge-disc-r4096-w32768-cap4500 | 442 | same | same | 974320 | 130786 | 0 | 0 | 0.00003052 |
| edge-disc-r4096-w32768 | 442 | same | same | 974320 | 130786 | 0 | 0 | 0.00003052 |
| exchange-disc-r4096-w32768 | 8401 | same | same | 88065168 | 13599083 | 0 | 0 | 0.00003052 |
| exposure-disc-r4096-w32768 | 302 | same | same | 2840240 | 489251 | 0 | 0 | 0.00003052 |
| flat-disc-r4096-w32768 | 302 | same | same | 2914176 | 447945 | 0 | 0 | 0.00003052 |
| high-disc-r4096-w32768 | 901 | same | same | 9340560 | 1328378 | 0 | 0 | 0.00003052 |
| jitter-disc-r4096-w32768 | 421 | same | same | 4214640 | 610910 | 0 | 0 | 0.00003052 |
| lap-disc-r4096-w32768 | 1893 | same | same | 19724016 | 3468480 | 0 | 0 | 0.00003052 |
| long-disc-r4096-w32768 | 6121 | same | same | 64175760 | 9644600 | 0 | 0 | 0.00003052 |
| orient-disc-r4096-w32768 | 608 | same | same | 6180288 | 1050100 | 0 | 0 | 0.00003052 |
| pressure-disc-r4096-w32768 | 541 | same | same | 4780320 | 738701 | 0 | 0 | 0.00003052 |
| pressure-fast-r4096-w32768 | 541 | same | same | 4807392 | 750979 | 0 | 0 | 0.00003052 |
| pressure-ideal-r4096-w32768 | 541 | same | same | 4816608 | 752995 | 0 | 0 | 0.00003052 |
| pressure-slow-r4096-w32768 | 541 | same | same | 4542144 | 681266 | 0 | 0 | 0.00003052 |
| relief-disc-r4096-w32768 | 361 | same | same | 3366672 | 510714 | 0 | 0 | 0.00003052 |
| ridge-disc-r4096-w32768 | 631 | same | same | 6448560 | 1162210 | 0 | 0 | 0.00003052 |
| ridge-fast-r4096-w32768 | 631 | same | same | 6554736 | 1186473 | 0 | 0 | 0.00003052 |
| ridge-ideal-r4096-w32768 | 631 | same | same | 6563952 | 1189010 | 0 | 0 | 0.00003052 |
| ridge-slow-r4096-w32768 | 631 | same | same | 6087696 | 1087567 | 0 | 0 | 0.00003052 |
| scale-disc-r512-w1024 | 302 | same | same | 2588480 | 353133 | 0 | 0 | 0.00003052 |
| scale-disc-r512-w32768 | 302 | same | same | 2423360 | 358746 | 0 | 0 | 0.00003052 |
| scale-disc-r512-w4096 | 302 | same | same | 2423360 | 358746 | 0 | 0 | 0.00003052 |
| scale-disc-r512-w8192 | 302 | same | same | 2423360 | 358746 | 0 | 0 | 0.00003052 |
| start-disc-r4096-w32768 | 151 | same | same | 1446000 | 211864 | 0 | 0 | 0.00003052 |
| stress-slow-r4096-w32768 | 951 | same | same | 7979328 | 1222309 | 0 | 0 | 0.00003052 |
| swivel-disc-r4096-w32768 | 541 | same | same | 4775232 | 809379 | 0 | 0 | 0.00003052 |
| turn-disc-r1024-w32768 | 361 | same | same | 3095472 | 427056 | 0 | 0 | 0.00003052 |
| turn-disc-r2048-w32768 | 361 | same | same | 3290272 | 479477 | 0 | 0 | 0.00003052 |
| turn-disc-r4096-w32768-cap3000 | 361 | same | same | 2618304 | 437874 | 0 | 0 | 0.00003052 |
| turn-disc-r4096-w32768-cap4500 | 361 | same | same | 3422880 | 516030 | 0 | 0 | 0.00003052 |
| turn-disc-r4096-w32768-delay | 361 | same | same | 3622080 | 537648 | 0 | 0 | 0.00003052 |
| turn-disc-r4096-w32768 | 361 | same | same | 3622080 | 537648 | 0 | 0 | 0.00003052 |
| turn-disc-r512-w32768 | 361 | same | same | 2990704 | 377491 | 0 | 0 | 0.00001526 |
| turn-fast-r4096-w32768 | 361 | same | same | 3716496 | 555257 | 0 | 0 | 0.00003052 |
| turn-ideal-r4096-w32768 | 361 | same | same | 3725712 | 557098 | 0 | 0 | 0.00003052 |
| turn-slow-r4096-w32768 | 361 | same | same | 3155568 | 467303 | 0 | 0 | 0.00003052 |
| valley-disc-r4096-w32768 | 601 | same | same | 6161040 | 1114086 | 0 | 0 | 0.00003052 |
| walk-disc-r4096-w32768-cap3000 | 421 | same | same | 2771184 | 506465 | 0 | 0 | 0.00003052 |
| walk-disc-r4096-w32768-cap4500 | 421 | same | same | 3497232 | 549202 | 0 | 0 | 0.00003052 |
| walk-disc-r4096-w32768 | 421 | same | same | 4270368 | 693259 | 0 | 0 | 0.00003052 |

## Original event decisions at 95 percent

| Trace | Tick | Event | D2-48 | Both-48 | D2-144 | Both-144 | Held48 |
|---|---|---|---|---|---|---|---|
| high | 0 | rise | 77.0980 F | 77.0980 F | 75.0091 F | 75.0091 F | F |
| high | 240 | cruise | 95.1242 P | 95.1242 P | 95.3317 P | 95.3317 P | F |
| high | 480 | descend | 95.0181 P | 95.0181 P | 95.0521 P | 95.0521 P | F |
| high | 720 | land | 96.5665 P | 96.5665 P | 97.2968 P | 97.2968 P | P |
| lap | 0 | out | 44.4770 F | 44.4770 F | 44.0611 F | 44.0611 F | F |
| lap | 240 | reverse | 99.4358 P | 99.4358 P | 99.3345 P | 99.3345 P | P |
| lap | 300 | back | 92.8819 F | 92.8819 F | 93.1375 F | 93.1375 F | F |
| lap | 540 | home | 95.7822 P | 95.7822 P | 96.0976 P | 96.0976 P | P |
| lap | 631 | out | 92.7175 F | 92.7175 F | 92.6864 F | 92.6864 F | F |
| lap | 871 | reverse | 99.4358 P | 99.4358 P | 99.3345 P | 99.3345 P | P |
| lap | 931 | back | 92.8819 F | 92.8819 F | 93.1375 F | 93.1375 F | F |
| lap | 1171 | home | 95.7822 P | 95.7822 P | 96.0976 P | 96.0976 P | P |
| lap | 1262 | out | 92.7175 F | 92.7175 F | 92.6864 F | 92.6864 F | F |
| lap | 1502 | reverse | 99.4358 P | 99.4358 P | 99.3345 P | 99.3345 P | P |
| lap | 1562 | back | 92.8819 F | 92.8819 F | 93.1375 F | 93.1375 F | F |
| lap | 1802 | home | 95.7822 P | 95.7822 P | 96.0976 P | 96.0976 P | P |
| long | 0 | warm | 31.3695 F | 31.3695 F | 30.4720 F | 30.4720 F | F |
| long | 120 | depart | 95.8226 P | 95.8226 P | 95.3972 P | 95.3972 P | F |
| long | 3000 | reverse | 95.1011 P | 95.1011 P | 96.8574 P | 96.8574 P | P |
| long | 3060 | return | 95.5526 P | 95.5526 P | 95.7678 P | 95.7678 P | F |
| long | 5940 | home | 97.7778 P | 97.7778 P | 97.1023 P | 97.1023 P | P |
| ridge | 0 | out | 2.9080 F | 2.9080 F | 2.8935 F | 2.8935 F | F |
| ridge | 240 | reverse | 95.6570 P | 95.6570 P | 95.8758 P | 95.8758 P | P |
| ridge | 300 | back | 91.7081 F | 91.7081 F | 91.7035 F | 91.7035 F | F |
| ridge | 540 | home | 99.1753 P | 99.1753 P | 99.1995 P | 99.1995 P | P |
| turn | 0 | cold | 35.7993 F | 35.7993 F | 34.8979 F | 34.8979 F | F |
| turn | 120 | turn | 99.0451 P | 99.0451 P | 99.1078 P | 99.1078 P | P |
| turn | 180 | return | 97.3698 P | 97.3698 P | 96.8158 P | 96.8158 P | P |
| turn | 240 | restart | 95.4639 P | 95.4639 P | 95.3069 P | 95.3069 P | F |
| turn | 300 | stop | 97.3237 P | 97.3237 P | 97.0920 P | 97.0920 P | P |
| walk | 0 | walk | 73.2132 F | 73.2132 F | 72.4528 F | 72.4528 F | F |
| walk | 300 | stop | 96.9622 P | 96.9622 P | 96.2782 P | 96.2782 P | P |
