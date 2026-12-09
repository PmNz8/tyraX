# Every event window

Start included, end excluded. All lags here are relative to that start. Held is the first 48² pass maintained to the end. Ground metrics use the same definition as GROUND.md. The final column classifies failures of credit at exactly +30 with the original priority, including permanently unpaired boundaries. The full overlap set is retained in the raw files.

| Trial | Start | End | Label | At30% | Held | First | Stable | Locked | Wait-ms | Count | After | Longest | Misses |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B1-turn-disc-r4096-w32768 | 0 | 120 | cold | 34.196 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | coverage 2 · stableSeam 16 · moving 954 · source 300 |
| B1-turn-disc-r4096-w32768 | 120 | 180 | turn | 98.915 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 · selection 1 |
| B1-turn-disc-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 50 |
| B1-turn-disc-r4096-w32768 | 240 | 300 | restart | 96.907 | 56 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · unpublished 17 |
| B1-turn-disc-r4096-w32768 | 300 | 361 | stop | 96.294 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 66 · selection 4 |
| F1-turn-disc-r4096-w32768 | 0 | 120 | cold | 35.799 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | coverage 2 · stableSeam 20 · moving 919 · source 300 |
| F1-turn-disc-r4096-w32768 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| F1-turn-disc-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| F1-turn-disc-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| F1-turn-disc-r4096-w32768 | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| C1-turn-disc-r4096-w32768 | 0 | 120 | cold | 35.799 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | coverage 2 · stableSeam 20 · moving 919 · source 300 |
| C1-turn-disc-r4096-w32768 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| C1-turn-disc-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| C1-turn-disc-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| C1-turn-disc-r4096-w32768 | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| B1-ridge-disc-r4096-w32768 | 0 | 240 | out | 1.649 | 167 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | moving 2225 · source 41 |
| B1-ridge-disc-r4096-w32768 | 240 | 300 | reverse | 96.993 | 5 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 54 |
| B1-ridge-disc-r4096-w32768 | 300 | 540 | back | 88.060 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 37 · coverage 2 · moving 177 |
| B1-ridge-disc-r4096-w32768 | 540 | 631 | home | 98.958 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 |
| F1-ridge-disc-r4096-w32768 | 0 | 240 | out | 2.908 | 150 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | moving 2019 · source 41 · selection 5 · unpublished 172 |
| F1-ridge-disc-r4096-w32768 | 240 | 300 | reverse | 95.657 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 60 · selection 18 |
| F1-ridge-disc-r4096-w32768 | 300 | 540 | back | 91.708 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 46 · coverage 2 · selection 10 · moving 91 · unpublished 1 |
| F1-ridge-disc-r4096-w32768 | 540 | 631 | home | 99.175 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 19 |
| C1-ridge-disc-r4096-w32768 | 0 | 240 | out | 2.908 | 150 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | moving 2019 · source 41 · selection 5 · unpublished 172 |
| C1-ridge-disc-r4096-w32768 | 240 | 300 | reverse | 95.657 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 60 · selection 18 |
| C1-ridge-disc-r4096-w32768 | 300 | 540 | back | 91.708 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 46 · coverage 2 · selection 10 · moving 91 · unpublished 1 |
| C1-ridge-disc-r4096-w32768 | 540 | 631 | home | 99.175 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 19 |
| B1-lap-disc-r4096-w32768 | 0 | 240 | out | 44.770 | — | 18 | 22 | 20 | 333.667 | 1 | 2 | 18 | coverage 4 · stableSeam 3 · moving 863 · height 1 · source 207 · unpublished 52 |
| B1-lap-disc-r4096-w32768 | 240 | 300 | reverse | 99.566 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 10 |
| B1-lap-disc-r4096-w32768 | 300 | 540 | back | 89.714 | 187 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 231 · stableSeam 6 |
| B1-lap-disc-r4096-w32768 | 540 | 631 | home | 96.077 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 68 · height 1 |
| B1-lap-disc-r4096-w32768 | 631 | 871 | out | 90.176 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 4 · stableSeam 39 · height 1 · moving 152 · unpublished 5 |
| B1-lap-disc-r4096-w32768 | 871 | 931 | reverse | 99.566 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 10 |
| B1-lap-disc-r4096-w32768 | 931 | 1171 | back | 89.714 | 187 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 231 · stableSeam 6 |
| B1-lap-disc-r4096-w32768 | 1171 | 1262 | home | 96.077 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 68 · height 1 |
| B1-lap-disc-r4096-w32768 | 1262 | 1502 | out | 90.176 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 4 · stableSeam 39 · height 1 · moving 152 · unpublished 5 |
| B1-lap-disc-r4096-w32768 | 1502 | 1562 | reverse | 99.566 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 10 |
| B1-lap-disc-r4096-w32768 | 1562 | 1802 | back | 89.714 | 187 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 231 · stableSeam 6 |
| B1-lap-disc-r4096-w32768 | 1802 | 1893 | home | 96.077 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 68 · height 1 |
| F1-lap-disc-r4096-w32768 | 0 | 240 | out | 44.477 | — | 18 | 22 | 20 | 333.667 | 1 | 2 | 18 | coverage 4 · moving 863 · stableSeam 7 · height 1 · source 207 · unpublished 52 · selection 2 |
| F1-lap-disc-r4096-w32768 | 240 | 300 | reverse | 99.436 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| F1-lap-disc-r4096-w32768 | 300 | 540 | back | 92.882 | 142 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 145 · stableSeam 9 · selection 6 · unpublished 4 |
| F1-lap-disc-r4096-w32768 | 540 | 631 | home | 95.782 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 65 · height 2 · selection 8 |
| F1-lap-disc-r4096-w32768 | 631 | 871 | out | 92.717 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 5 · height 2 · unpublished 21 · stableSeam 26 · moving 93 · selection 2 |
| F1-lap-disc-r4096-w32768 | 871 | 931 | reverse | 99.436 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| F1-lap-disc-r4096-w32768 | 931 | 1171 | back | 92.882 | 142 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 145 · stableSeam 9 · selection 6 · unpublished 4 |
| F1-lap-disc-r4096-w32768 | 1171 | 1262 | home | 95.782 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 65 · height 2 · selection 8 |
| F1-lap-disc-r4096-w32768 | 1262 | 1502 | out | 92.717 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 5 · height 2 · unpublished 21 · stableSeam 26 · moving 93 · selection 2 |
| F1-lap-disc-r4096-w32768 | 1502 | 1562 | reverse | 99.436 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| F1-lap-disc-r4096-w32768 | 1562 | 1802 | back | 92.882 | 142 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 145 · stableSeam 9 · selection 6 · unpublished 4 |
| F1-lap-disc-r4096-w32768 | 1802 | 1893 | home | 95.782 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 65 · height 2 · selection 8 |
| C1-lap-disc-r4096-w32768 | 0 | 240 | out | 44.477 | — | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | coverage 4 · moving 863 · stableSeam 7 · height 1 · source 207 · unpublished 52 · selection 2 |
| C1-lap-disc-r4096-w32768 | 240 | 300 | reverse | 99.436 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| C1-lap-disc-r4096-w32768 | 300 | 540 | back | 92.882 | 142 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 145 · stableSeam 9 · selection 6 · unpublished 4 |
| C1-lap-disc-r4096-w32768 | 540 | 631 | home | 95.782 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 65 · height 2 · selection 8 |
| C1-lap-disc-r4096-w32768 | 631 | 871 | out | 92.717 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 5 · height 2 · unpublished 21 · stableSeam 26 · moving 93 · selection 2 |
| C1-lap-disc-r4096-w32768 | 871 | 931 | reverse | 99.436 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| C1-lap-disc-r4096-w32768 | 931 | 1171 | back | 92.882 | 142 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 145 · stableSeam 9 · selection 6 · unpublished 4 |
| C1-lap-disc-r4096-w32768 | 1171 | 1262 | home | 95.782 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 65 · height 2 · selection 8 |
| C1-lap-disc-r4096-w32768 | 1262 | 1502 | out | 92.717 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 5 · height 2 · unpublished 21 · stableSeam 26 · moving 93 · selection 2 |
| C1-lap-disc-r4096-w32768 | 1502 | 1562 | reverse | 99.436 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| C1-lap-disc-r4096-w32768 | 1562 | 1802 | back | 92.882 | 142 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 145 · stableSeam 9 · selection 6 · unpublished 4 |
| C1-lap-disc-r4096-w32768 | 1802 | 1893 | home | 95.782 | 4 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 11 · stableSeam 65 · height 2 · selection 8 |
| B1-long-disc-r4096-w32768 | 0 | 120 | warm | 31.731 | 44 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 1 · stableSeam 17 · source 651 · moving 109 · unpublished 543 |
| B1-long-disc-r4096-w32768 | 120 | 3000 | depart | 94.430 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 31 · unpublished 17 · moving 59 |
| B1-long-disc-r4096-w32768 | 3000 | 3060 | reverse | 94.517 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 119 |
| B1-long-disc-r4096-w32768 | 3060 | 5940 | return | 94.744 | 2870 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 25 · unpublished 2 · moving 89 |
| B1-long-disc-r4096-w32768 | 5940 | 6121 | home | 97.416 | 6 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| F1-long-disc-r4096-w32768 | 0 | 120 | warm | 31.370 | 39 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 2 · stableSeam 14 · moving 898 · unpublished 12 · source 402 |
| F1-long-disc-r4096-w32768 | 120 | 3000 | depart | 95.823 | 2875 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 28 · height 1 · selection 16 · unpublished 35 |
| F1-long-disc-r4096-w32768 | 3000 | 3060 | reverse | 95.101 | 5 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 4 · selection 18 · stableSeam 86 · height 1 |
| F1-long-disc-r4096-w32768 | 3060 | 5940 | return | 95.553 | 2870 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · height 3 · selection 23 · stableSeam 33 · unpublished 38 |
| F1-long-disc-r4096-w32768 | 5940 | 6121 | home | 97.778 | 5 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 41 |
| C1-long-disc-r4096-w32768 | 0 | 120 | warm | 31.370 | 39 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 2 · stableSeam 14 · moving 898 · unpublished 12 · source 402 |
| C1-long-disc-r4096-w32768 | 120 | 3000 | depart | 95.823 | 2875 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 28 · height 1 · selection 16 · unpublished 35 |
| C1-long-disc-r4096-w32768 | 3000 | 3060 | reverse | 95.101 | 5 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 4 · selection 18 · stableSeam 86 · height 1 |
| C1-long-disc-r4096-w32768 | 3060 | 5940 | return | 95.553 | 2870 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · height 3 · selection 23 · stableSeam 33 · unpublished 38 |
| C1-long-disc-r4096-w32768 | 5940 | 6121 | home | 97.778 | 5 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 41 |
| B1-walk-disc-r4096-w32768 | 0 | 300 | walk | 73.586 | 286 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | unpublished 3 · stableSeam 30 · coverage 2 · height 1 · moving 389 |
| B1-walk-disc-r4096-w32768 | 300 | 421 | stop | 96.962 | 15 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 47 · coverage 1 · height 1 |
| F1-walk-disc-r4096-w32768 | 0 | 300 | walk | 73.213 | 34 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | stableSeam 35 · coverage 2 · height 1 · moving 389 · selection 4 |
| F1-walk-disc-r4096-w32768 | 300 | 421 | stop | 96.962 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 47 · coverage 1 · height 1 |
| C1-walk-disc-r4096-w32768 | 0 | 300 | walk | 73.213 | 34 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | stableSeam 35 · coverage 2 · height 1 · moving 389 · selection 4 |
| C1-walk-disc-r4096-w32768 | 300 | 421 | stop | 96.962 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 47 · coverage 1 · height 1 |
| B1-high-disc-r4096-w32768 | 0 | 240 | rise | 77.098 | — | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | unpublished 19 · height 1 · stableSeam 7 · moving 396 |
| B1-high-disc-r4096-w32768 | 240 | 480 | cruise | 95.124 | — | 3 | 195 | 6 | 100.1 | 1 | 3 | 3 | stableSeam 96 · unpublished 8 · selection 4 |
| B1-high-disc-r4096-w32768 | 480 | 720 | descend | 95.018 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 28 · stableSeam 81 · selection 1 |
| B1-high-disc-r4096-w32768 | 720 | 901 | land | 96.352 | 6 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 67 |
| F1-high-disc-r4096-w32768 | 0 | 240 | rise | 55.333 | — | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | height 1 · stableSeam 30 · selection 13 · moving 781 |
| F1-high-disc-r4096-w32768 | 240 | 480 | cruise | 95.124 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 96 · unpublished 8 · selection 4 |
| F1-high-disc-r4096-w32768 | 480 | 720 | descend | 95.018 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 28 · stableSeam 81 · selection 1 |
| F1-high-disc-r4096-w32768 | 720 | 901 | land | 96.567 | 15 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · height 1 · selection 13 · stableSeam 49 |
| C1-high-disc-r4096-w32768 | 0 | 240 | rise | 77.098 | — | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | unpublished 19 · height 1 · stableSeam 7 · moving 396 |
| C1-high-disc-r4096-w32768 | 240 | 480 | cruise | 95.124 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 96 · unpublished 8 · selection 4 |
| C1-high-disc-r4096-w32768 | 480 | 720 | descend | 95.018 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 28 · stableSeam 81 · selection 1 |
| C1-high-disc-r4096-w32768 | 720 | 901 | land | 96.567 | 15 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · height 1 · selection 13 · stableSeam 49 |
| B1-start-disc-r4096-w32768 | 0 | 151 | spawn | 94.910 | 31 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | coverage 1 · height 1 · stableSeam 14 · moving 77 |
| F1-start-disc-r4096-w32768 | 0 | 151 | spawn | 93.049 | 33 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | stableSeam 17 · coverage 2 · height 1 · moving 102 · selection 5 |
| C1-start-disc-r4096-w32768 | 0 | 151 | spawn | 93.049 | 33 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | stableSeam 17 · coverage 2 · height 1 · moving 102 · selection 5 |
| B1-orient-disc-r4096-w32768 | 0 | 76 | sector0 | 9.806 | 49 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 4 · moving 1422 · stableSeam 3 · height 3 · source 40 · unpublished 18 |
| B1-orient-disc-r4096-w32768 | 76 | 152 | sector1 | 90.684 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 103 · coverage 5 · selection 22 · height 5 · source 23 |
| B1-orient-disc-r4096-w32768 | 152 | 228 | sector2 | 90.684 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 103 · coverage 5 · selection 22 · height 5 · source 23 |
| B1-orient-disc-r4096-w32768 | 228 | 304 | sector3 | 98.307 | 23 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 39 |
| B1-orient-disc-r4096-w32768 | 304 | 380 | sector4 | 97.700 | 23 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 53 |
| B1-orient-disc-r4096-w32768 | 380 | 456 | sector5 | 94.801 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 89 · coverage 1 |
| B1-orient-disc-r4096-w32768 | 456 | 532 | sector6 | 97.483 | 25 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 58 |
| B1-orient-disc-r4096-w32768 | 532 | 608 | sector7 | 90.254 | 32 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 4 · moving 90 · stableSeam 63 · height 4 |
| F1-orient-disc-r4096-w32768 | 0 | 76 | sector0 | 12.167 | — | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 4 · moving 1378 · stableSeam 11 · height 3 · source 42 · unpublished 10 · selection 3 |
| F1-orient-disc-r4096-w32768 | 76 | 152 | sector1 | 88.267 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 117 · coverage 5 · selection 49 · height 5 · source 23 |
| F1-orient-disc-r4096-w32768 | 152 | 228 | sector2 | 88.208 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 118 · coverage 5 · selection 49 · height 5 · source 23 |
| F1-orient-disc-r4096-w32768 | 228 | 304 | sector3 | 97.830 | 17 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 50 |
| F1-orient-disc-r4096-w32768 | 304 | 380 | sector4 | 99.523 | 16 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 11 |
| F1-orient-disc-r4096-w32768 | 380 | 456 | sector5 | 96.072 | 26 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 12 · stableSeam 53 · height 2 · coverage 1 |
| F1-orient-disc-r4096-w32768 | 456 | 532 | sector6 | 96.745 | 24 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 73 · selection 2 |
| F1-orient-disc-r4096-w32768 | 532 | 608 | sector7 | 87.409 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 4 · stableSeam 82 · height 4 · source 2 · moving 113 · selection 3 |
| C1-orient-disc-r4096-w32768 | 0 | 76 | sector0 | 12.167 | — | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 4 · moving 1378 · stableSeam 11 · height 3 · source 42 · unpublished 10 · selection 3 |
| C1-orient-disc-r4096-w32768 | 76 | 152 | sector1 | 88.267 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 117 · coverage 5 · selection 49 · height 5 · source 23 |
| C1-orient-disc-r4096-w32768 | 152 | 228 | sector2 | 88.208 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 118 · coverage 5 · selection 49 · height 5 · source 23 |
| C1-orient-disc-r4096-w32768 | 228 | 304 | sector3 | 97.830 | 17 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 50 |
| C1-orient-disc-r4096-w32768 | 304 | 380 | sector4 | 99.523 | 16 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 11 |
| C1-orient-disc-r4096-w32768 | 380 | 456 | sector5 | 96.072 | 26 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 12 · stableSeam 53 · height 2 · coverage 1 |
| C1-orient-disc-r4096-w32768 | 456 | 532 | sector6 | 96.745 | 24 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 73 · selection 2 |
| C1-orient-disc-r4096-w32768 | 532 | 608 | sector7 | 87.409 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 4 · stableSeam 82 · height 4 · source 2 · moving 113 · selection 3 |
| B1-descent-disc-r4096-w32768 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| B1-descent-disc-r4096-w32768 | 120 | 240 | nadir | 61.589 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 106 · selection 670 · source 109 |
| B1-descent-disc-r4096-w32768 | 240 | 360 | oblique | 70.530 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 103 · selection 495 · height 1 · source 80 |
| B1-descent-disc-r4096-w32768 | 360 | 2860 | descend | 69.575 | 2458 | 0 | 1778 | 11 | 183.517 | 5 | 11 | 3 | stableSeam 92 · unpublished 21 · selection 455 · moving 48 · height 1 · source 84 |
| B1-descent-disc-r4096-w32768 | 2860 | 3001 | land | 99.302 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · height 1 · stableSeam 11 |
| F1-descent-disc-r4096-w32768 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| F1-descent-disc-r4096-w32768 | 120 | 240 | nadir | 73.351 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 111 · selection 489 · source 14 |
| F1-descent-disc-r4096-w32768 | 240 | 360 | oblique | 81.467 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 97 · selection 314 · height 1 · source 15 |
| F1-descent-disc-r4096-w32768 | 360 | 2860 | descend | 80.382 | 2458 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 105 · selection 271 · moving 49 · height 1 · source 26 |
| F1-descent-disc-r4096-w32768 | 2860 | 3001 | land | 98.953 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · height 1 · stableSeam 16 · selection 2 |
| C1-descent-disc-r4096-w32768 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| C1-descent-disc-r4096-w32768 | 120 | 240 | nadir | 73.351 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 111 · selection 489 · source 14 |
| C1-descent-disc-r4096-w32768 | 240 | 360 | oblique | 81.467 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 97 · selection 314 · height 1 · source 15 |
| C1-descent-disc-r4096-w32768 | 360 | 2860 | descend | 80.382 | 2458 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 105 · selection 271 · moving 49 · height 1 · source 26 |
| C1-descent-disc-r4096-w32768 | 2860 | 3001 | land | 98.953 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · height 1 · stableSeam 16 · selection 2 |
| B1-pressure-disc-r4096-w32768 | 0 | 180 | restrict | 19.948 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 1 · stableSeam 12 · source 943 · unpublished 593 |
| B1-pressure-disc-r4096-w32768 | 180 | 541 | restore | 97.416 | 27 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| F1-pressure-disc-r4096-w32768 | 0 | 180 | restrict | 19.948 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 1 · stableSeam 12 · source 943 · unpublished 593 |
| F1-pressure-disc-r4096-w32768 | 180 | 541 | restore | 97.416 | 27 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| C1-pressure-disc-r4096-w32768 | 0 | 180 | restrict | 19.948 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 1 · stableSeam 12 · source 943 · unpublished 593 |
| C1-pressure-disc-r4096-w32768 | 180 | 541 | restore | 97.416 | 27 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| B1-flat-disc-r4096-w32768 | 0 | 151 | east | 18.070 | 61 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | height 1 · source 835 · stableSeam 14 · coverage 1 · unpublished 814 · moving 135 |
| B1-flat-disc-r4096-w32768 | 151 | 302 | west | 96.864 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 68 · coverage 1 |
| F1-flat-disc-r4096-w32768 | 0 | 151 | east | 20.255 | 56 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | height 1 · source 589 · coverage 1 · stableSeam 8 · unpublished 40 · moving 1113 |
| F1-flat-disc-r4096-w32768 | 151 | 302 | west | 97.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 63 · height 2 |
| C1-flat-disc-r4096-w32768 | 0 | 151 | east | 20.255 | 56 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | height 1 · source 589 · coverage 1 · stableSeam 8 · unpublished 40 · moving 1113 |
| C1-flat-disc-r4096-w32768 | 151 | 302 | west | 97.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 63 · height 2 |
| B1-exposure-disc-r4096-w32768 | 0 | 151 | east | 0.130 | 36 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 2301 |
| B1-exposure-disc-r4096-w32768 | 151 | 302 | west | 95.260 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | height 1 · stableSeam 81 |
| F1-exposure-disc-r4096-w32768 | 0 | 151 | east | 0.130 | 34 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 2301 |
| F1-exposure-disc-r4096-w32768 | 151 | 302 | west | 95.491 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | height 1 · stableSeam 74 · selection 3 |
| C1-exposure-disc-r4096-w32768 | 0 | 151 | east | 0.130 | 34 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 2301 |
| C1-exposure-disc-r4096-w32768 | 151 | 302 | west | 95.491 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | height 1 · stableSeam 74 · selection 3 |
| B1-edge-disc-r4096-w32768 | 0 | 120 | edge | 100.000 | 23 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | — |
| B1-edge-disc-r4096-w32768 | 120 | 221 | corner | 79.593 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 13 · selection 251 · stableSeam 97 · height 10 |
| B1-edge-disc-r4096-w32768 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| B1-edge-disc-r4096-w32768 | 341 | 442 | corner | 93.962 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 64 · selection 75 |
| F1-edge-disc-r4096-w32768 | 0 | 120 | edge | 100.000 | 23 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | — |
| F1-edge-disc-r4096-w32768 | 120 | 221 | corner | 73.927 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 374 · coverage 11 · height 10 · stableSeam 79 |
| F1-edge-disc-r4096-w32768 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| F1-edge-disc-r4096-w32768 | 341 | 442 | corner | 94.396 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 86 · stableSeam 43 |
| C1-edge-disc-r4096-w32768 | 0 | 120 | edge | 100.000 | 21 | 22 | 22 | 22 | 367.033 | 0 | 0 | 22 | — |
| C1-edge-disc-r4096-w32768 | 120 | 221 | corner | 79.593 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 13 · selection 251 · stableSeam 97 · height 10 |
| C1-edge-disc-r4096-w32768 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| C1-edge-disc-r4096-w32768 | 341 | 442 | corner | 93.962 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 64 · selection 75 |
| B1-jitter-disc-r4096-w32768 | 0 | 180 | oscillate | 19.626 | 56 | 4 | 8 | 6 | 100.1 | 1 | 2 | 4 | coverage 2 · height 1 · source 90 · unpublished 1188 · stableSeam 4 · moving 177 |
| B1-jitter-disc-r4096-w32768 | 180 | 421 | settle | 97.471 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · height 1 · stableSeam 43 |
| F1-jitter-disc-r4096-w32768 | 0 | 180 | oscillate | 19.846 | 52 | 4 | 4 | 4 | 66.733 | 0 | 0 | 4 | coverage 3 · height 1 · source 127 · unpublished 1212 · stableSeam 5 · moving 110 |
| F1-jitter-disc-r4096-w32768 | 180 | 421 | settle | 97.746 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · height 1 · stableSeam 37 |
| C1-jitter-disc-r4096-w32768 | 0 | 180 | oscillate | 19.846 | 52 | 4 | 4 | 4 | 66.733 | 0 | 0 | 4 | coverage 3 · height 1 · source 127 · unpublished 1212 · stableSeam 5 · moving 110 |
| C1-jitter-disc-r4096-w32768 | 180 | 421 | settle | 97.746 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · height 1 · stableSeam 37 |
| B1-stress-slow-r4096-w32768 | 0 | 2 | jump | — | — | — | — | 2 | 33.367 | 0 | 0 | 2 | moving 24 · source 2280 |
| B1-stress-slow-r4096-w32768 | 2 | 5 | jump | — | — | — | — | 3 | 50.05 | 0 | 0 | 3 | moving 24 · source 2280 |
| B1-stress-slow-r4096-w32768 | 5 | 110 | jump | 0.000 | — | 8 | 8 | 8 | 133.467 | 0 | 0 | 8 | moving 24 · source 2280 |
| B1-stress-slow-r4096-w32768 | 110 | 470 | jump | 0.047 | 95 | 50 | 50 | 50 | 834.167 | 0 | 0 | 50 | source 2112 · moving 5 |
| B1-stress-slow-r4096-w32768 | 470 | 951 | jump | 16.276 | 38 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 10 · moving 1919 |
| F1-stress-slow-r4096-w32768 | 0 | 2 | jump | — | — | — | — | 2 | 33.367 | 0 | 0 | 2 | moving 24 · source 2280 |
| F1-stress-slow-r4096-w32768 | 2 | 5 | jump | — | — | — | — | 3 | 50.05 | 0 | 0 | 3 | moving 24 · source 2280 |
| F1-stress-slow-r4096-w32768 | 5 | 110 | jump | 0.000 | — | 8 | 8 | 8 | 133.467 | 0 | 0 | 8 | moving 24 · source 2280 |
| F1-stress-slow-r4096-w32768 | 110 | 470 | jump | 0.047 | 98 | 44 | 44 | 44 | 734.067 | 0 | 0 | 44 | source 2112 · moving 5 |
| F1-stress-slow-r4096-w32768 | 470 | 951 | jump | 50.043 | 35 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 14 · moving 1137 |
| C1-stress-slow-r4096-w32768 | 0 | 2 | jump | — | — | — | — | 2 | 33.367 | 0 | 0 | 2 | moving 24 · source 2280 |
| C1-stress-slow-r4096-w32768 | 2 | 5 | jump | — | — | — | — | 3 | 50.05 | 0 | 0 | 3 | moving 24 · source 2280 |
| C1-stress-slow-r4096-w32768 | 5 | 110 | jump | 0.000 | — | 8 | 8 | 8 | 133.467 | 0 | 0 | 8 | moving 24 · source 2280 |
| C1-stress-slow-r4096-w32768 | 110 | 470 | jump | 0.047 | 98 | 44 | 44 | 44 | 734.067 | 0 | 0 | 44 | source 2112 · moving 5 |
| C1-stress-slow-r4096-w32768 | 470 | 951 | jump | 50.043 | 35 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 14 · moving 1137 |
| B1-valley-disc-r4096-w32768 | 0 | 540 | fresh | 100.000 | — | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | — |
| B1-valley-disc-r4096-w32768 | 540 | 601 | valleyReturn | 96.194 | 7 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 52 · selection 2 |
| F1-valley-disc-r4096-w32768 | 0 | 540 | fresh | 100.000 | 489 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | — |
| F1-valley-disc-r4096-w32768 | 540 | 601 | valleyReturn | 95.087 | 13 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 48 · selection 22 |
| C1-valley-disc-r4096-w32768 | 0 | 540 | fresh | 100.000 | 489 | 24 | 24 | 24 | 400.4 | 0 | 0 | 24 | — |
| C1-valley-disc-r4096-w32768 | 540 | 601 | valleyReturn | 95.087 | 13 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 48 · selection 22 |
| B1-exchange-disc-r4096-w32768 | 0 | 4200 | out | 23.372 | 4183 | 3 | 40 | 28 | 467.133 | 1 | 25 | 25 | stableSeam 22 · coverage 3 · moving 85 · source 264 · unpublished 1344 |
| B1-exchange-disc-r4096-w32768 | 4200 | 8401 | reverse | 94.359 | 4192 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 72 · unpublished 3 · moving 20 |
| F1-exchange-disc-r4096-w32768 | 0 | 4200 | out | 23.372 | 3900 | 3 | 40 | 28 | 467.133 | 1 | 25 | 25 | coverage 3 · stableSeam 32 · selection 3 · source 264 · moving 72 · unpublished 1344 |
| F1-exchange-disc-r4096-w32768 | 4200 | 8401 | reverse | 94.121 | 4190 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 24 · unpublished 32 · stableSeam 42 · moving 1 |
| C1-exchange-disc-r4096-w32768 | 0 | 4200 | out | 23.372 | 3900 | 39 | 39 | 39 | 650.65 | 0 | 0 | 39 | coverage 3 · stableSeam 32 · selection 3 · source 264 · moving 72 · unpublished 1344 |
| C1-exchange-disc-r4096-w32768 | 4200 | 8401 | reverse | 94.121 | 4190 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 24 · unpublished 32 · stableSeam 42 · moving 1 |
| B1-arc-disc-r4096-w32768 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 1913 · source 386 · selection 4 |
| B1-arc-disc-r4096-w32768 | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 124 · stableSeam 84 · selection 23 |
| B1-arc-disc-r4096-w32768 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 52 · selection 4 |
| B1-arc-disc-r4096-w32768 | 36 | 120 | sweep | 95.660 | 30 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 60 · unpublished 40 |
| B1-arc-disc-r4096-w32768 | 120 | 480 | moderate | 97.830 | 311 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 5 · moving 45 |
| B1-arc-disc-r4096-w32768 | 480 | 541 | ground | 99.602 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 9 |
| F1-arc-disc-r4096-w32768 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 2244 · source 59 |
| F1-arc-disc-r4096-w32768 | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 305 · stableSeam 19 |
| F1-arc-disc-r4096-w32768 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-arc-disc-r4096-w32768 | 36 | 120 | sweep | 100.000 | 10 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-arc-disc-r4096-w32768 | 120 | 480 | moderate | 99.957 | 281 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 1 |
| F1-arc-disc-r4096-w32768 | 480 | 541 | ground | 99.425 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| C1-arc-disc-r4096-w32768 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 2244 · source 59 |
| C1-arc-disc-r4096-w32768 | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 305 · stableSeam 19 |
| C1-arc-disc-r4096-w32768 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-arc-disc-r4096-w32768 | 36 | 120 | sweep | 100.000 | 10 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-arc-disc-r4096-w32768 | 120 | 480 | moderate | 99.957 | 281 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 1 |
| C1-arc-disc-r4096-w32768 | 480 | 541 | ground | 99.425 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| B1-crossing-disc-r4096-w32768 | 0 | 270 | enter | 88.021 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | stableSeam 87 · moving 174 · unpublished 10 · source 5 |
| B1-crossing-disc-r4096-w32768 | 270 | 347 | lookBack | 88.245 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 83 · moving 119 · unpublished 15 |
| B1-crossing-disc-r4096-w32768 | 347 | 660 | resume | 69.175 | 217 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 467 · coverage 3 · stableSeam 72 · selection 49 · unpublished 7 |
| B1-crossing-disc-r4096-w32768 | 660 | 781 | stop | 99.870 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 3 |
| F1-crossing-disc-r4096-w32768 | 0 | 270 | enter | 87.283 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | selection 7 · stableSeam 96 · moving 181 · source 5 · unpublished 4 |
| F1-crossing-disc-r4096-w32768 | 270 | 347 | lookBack | 92.271 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 71 · moving 57 · selection 9 · unpublished 5 |
| F1-crossing-disc-r4096-w32768 | 347 | 660 | resume | 75.052 | 242 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 6 · moving 357 · height 2 · selection 42 · stableSeam 77 |
| F1-crossing-disc-r4096-w32768 | 660 | 781 | stop | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-crossing-disc-r4096-w32768 | 0 | 270 | enter | 87.283 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | selection 7 · stableSeam 96 · moving 181 · source 5 · unpublished 4 |
| C1-crossing-disc-r4096-w32768 | 270 | 347 | lookBack | 92.271 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 71 · moving 57 · selection 9 · unpublished 5 |
| C1-crossing-disc-r4096-w32768 | 347 | 660 | resume | 75.052 | 242 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 6 · moving 357 · height 2 · selection 42 · stableSeam 77 |
| C1-crossing-disc-r4096-w32768 | 660 | 781 | stop | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| B1-turn-disc-r512-w32768 | 0 | 120 | cold | 10.006 | 87 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | stableSeam 3 · moving 445 · source 540 · unpublished 397 |
| B1-turn-disc-r512-w32768 | 120 | 180 | turn | 99.033 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 22 |
| B1-turn-disc-r512-w32768 | 180 | 240 | return | 98.260 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 27 |
| B1-turn-disc-r512-w32768 | 240 | 300 | restart | 96.605 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · unpublished 12 · stableSeam 9 · moving 30 |
| B1-turn-disc-r512-w32768 | 300 | 361 | stop | 98.595 | 2 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 22 |
| F1-turn-disc-r512-w32768 | 0 | 120 | cold | 11.826 | 63 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | stableSeam 10 · moving 410 · source 540 · unpublished 397 |
| F1-turn-disc-r512-w32768 | 120 | 180 | turn | 99.517 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 11 |
| F1-turn-disc-r512-w32768 | 180 | 240 | return | 98.711 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 20 |
| F1-turn-disc-r512-w32768 | 240 | 300 | restart | 96.348 | 57 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 11 · moving 44 |
| F1-turn-disc-r512-w32768 | 300 | 361 | stop | 98.659 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 |
| C1-turn-disc-r512-w32768 | 0 | 120 | cold | 11.826 | 63 | 17 | 17 | 17 | 283.617 | 0 | 0 | 17 | stableSeam 10 · moving 410 · source 540 · unpublished 397 |
| C1-turn-disc-r512-w32768 | 120 | 180 | turn | 99.517 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 11 |
| C1-turn-disc-r512-w32768 | 180 | 240 | return | 98.711 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 20 |
| C1-turn-disc-r512-w32768 | 240 | 300 | restart | 96.348 | 57 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 11 · moving 44 |
| C1-turn-disc-r512-w32768 | 300 | 361 | stop | 98.659 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 |
| B1-turn-disc-r1024-w32768 | 0 | 120 | cold | 20.985 | 111 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | stableSeam 11 · moving 973 · source 300 |
| B1-turn-disc-r1024-w32768 | 120 | 180 | turn | 99.077 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 |
| B1-turn-disc-r1024-w32768 | 180 | 240 | return | 98.291 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 28 |
| B1-turn-disc-r1024-w32768 | 240 | 300 | restart | 94.951 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 70 · stableSeam 12 · unpublished 1 |
| B1-turn-disc-r1024-w32768 | 300 | 361 | stop | 98.422 | 15 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 26 |
| F1-turn-disc-r1024-w32768 | 0 | 120 | cold | 17.231 | 63 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | stableSeam 15 · moving 393 · source 540 · unpublished 397 |
| F1-turn-disc-r1024-w32768 | 120 | 180 | turn | 99.385 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 14 |
| F1-turn-disc-r1024-w32768 | 180 | 240 | return | 98.474 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 25 |
| F1-turn-disc-r1024-w32768 | 240 | 300 | restart | 94.951 | 32 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 4 · stableSeam 12 · moving 67 |
| F1-turn-disc-r1024-w32768 | 300 | 361 | stop | 98.119 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 31 |
| C1-turn-disc-r1024-w32768 | 0 | 120 | cold | 17.231 | 63 | 17 | 17 | 17 | 283.617 | 0 | 0 | 17 | stableSeam 15 · moving 393 · source 540 · unpublished 397 |
| C1-turn-disc-r1024-w32768 | 120 | 180 | turn | 99.385 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 14 |
| C1-turn-disc-r1024-w32768 | 180 | 240 | return | 98.474 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 25 |
| C1-turn-disc-r1024-w32768 | 240 | 300 | restart | 94.951 | 32 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 4 · stableSeam 12 · moving 67 |
| C1-turn-disc-r1024-w32768 | 300 | 361 | stop | 98.119 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 31 |
| B1-turn-disc-r2048-w32768 | 0 | 120 | cold | 32.186 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | stableSeam 21 · coverage 1 · moving 919 · source 300 |
| B1-turn-disc-r2048-w32768 | 120 | 180 | turn | 99.077 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 |
| B1-turn-disc-r2048-w32768 | 180 | 240 | return | 97.383 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 47 |
| B1-turn-disc-r2048-w32768 | 240 | 300 | restart | 94.662 | 56 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 38 · moving 59 |
| B1-turn-disc-r2048-w32768 | 300 | 361 | stop | 96.189 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 64 · selection 4 |
| F1-turn-disc-r2048-w32768 | 0 | 120 | cold | 32.240 | 111 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | stableSeam 19 · coverage 2 · moving 919 · source 300 |
| F1-turn-disc-r2048-w32768 | 120 | 180 | turn | 99.297 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 16 |
| F1-turn-disc-r2048-w32768 | 180 | 240 | return | 97.710 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 37 · height 1 · selection 3 |
| F1-turn-disc-r2048-w32768 | 240 | 300 | restart | 97.059 | 51 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 26 · selection 1 · height 1 · unpublished 16 · moving 9 |
| F1-turn-disc-r2048-w32768 | 300 | 361 | stop | 97.550 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 42 · height 1 |
| C1-turn-disc-r2048-w32768 | 0 | 120 | cold | 32.240 | 111 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | stableSeam 19 · coverage 2 · moving 919 · source 300 |
| C1-turn-disc-r2048-w32768 | 120 | 180 | turn | 99.297 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 16 |
| C1-turn-disc-r2048-w32768 | 180 | 240 | return | 97.710 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 37 · height 1 · selection 3 |
| C1-turn-disc-r2048-w32768 | 240 | 300 | restart | 97.059 | 51 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 26 · selection 1 · height 1 · unpublished 16 · moving 9 |
| C1-turn-disc-r2048-w32768 | 300 | 361 | stop | 97.550 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 42 · height 1 |
| B1-scale-disc-r512-w1024 | 0 | 151 | east | 29.011 | 41 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | unpublished 15 · moving 815 · stableSeam 4 · source 42 |
| B1-scale-disc-r512-w1024 | 151 | 302 | west | 99.762 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 5 |
| F1-scale-disc-r512-w1024 | 0 | 151 | east | 29.660 | 42 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | unpublished 647 · stableSeam 8 · moving 171 · source 42 |
| F1-scale-disc-r512-w1024 | 151 | 302 | west | 99.762 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 5 |
| C1-scale-disc-r512-w1024 | 0 | 151 | east | 29.660 | 42 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | unpublished 647 · stableSeam 8 · moving 171 · source 42 |
| C1-scale-disc-r512-w1024 | 151 | 302 | west | 99.762 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 5 |
| B1-scale-disc-r512-w4096 | 0 | 151 | east | 18.639 | 43 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 309 · unpublished 647 · stableSeam 6 · source 42 |
| B1-scale-disc-r512-w4096 | 151 | 302 | west | 99.667 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 7 |
| F1-scale-disc-r512-w4096 | 0 | 151 | east | 23.177 | 38 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 938 · stableSeam 10 |
| F1-scale-disc-r512-w4096 | 151 | 302 | west | 99.620 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 8 |
| C1-scale-disc-r512-w4096 | 0 | 151 | east | 23.177 | 38 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 938 · stableSeam 10 |
| C1-scale-disc-r512-w4096 | 151 | 302 | west | 99.620 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 8 |
| B1-scale-disc-r512-w8192 | 0 | 151 | east | 18.639 | 43 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 309 · unpublished 647 · stableSeam 6 · source 42 |
| B1-scale-disc-r512-w8192 | 151 | 302 | west | 99.667 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 7 |
| F1-scale-disc-r512-w8192 | 0 | 151 | east | 23.177 | 38 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 938 · stableSeam 10 |
| F1-scale-disc-r512-w8192 | 151 | 302 | west | 99.620 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 8 |
| C1-scale-disc-r512-w8192 | 0 | 151 | east | 23.177 | 38 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 938 · stableSeam 10 |
| C1-scale-disc-r512-w8192 | 151 | 302 | west | 99.620 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 8 |
| B1-scale-disc-r512-w32768 | 0 | 151 | east | 18.639 | 43 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 309 · unpublished 647 · stableSeam 6 · source 42 |
| B1-scale-disc-r512-w32768 | 151 | 302 | west | 99.667 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 7 |
| F1-scale-disc-r512-w32768 | 0 | 151 | east | 23.177 | 38 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 938 · stableSeam 10 |
| F1-scale-disc-r512-w32768 | 151 | 302 | west | 99.620 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 8 |
| C1-scale-disc-r512-w32768 | 0 | 151 | east | 23.177 | 38 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | moving 938 · stableSeam 10 |
| C1-scale-disc-r512-w32768 | 151 | 302 | west | 99.620 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 8 |
| B1-turn-ideal-r4096-w32768 | 0 | 120 | cold | 96.793 | — | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | coverage 2 · stableSeam 37 · moving 23 |
| B1-turn-ideal-r4096-w32768 | 120 | 180 | turn | 98.915 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 · selection 1 |
| B1-turn-ideal-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 50 |
| B1-turn-ideal-r4096-w32768 | 240 | 300 | restart | 96.907 | 56 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · unpublished 17 |
| B1-turn-ideal-r4096-w32768 | 300 | 361 | stop | 96.294 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 66 · selection 4 |
| F1-turn-ideal-r4096-w32768 | 0 | 120 | cold | 98.086 | — | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | coverage 2 · stableSeam 33 · unpublished 2 |
| F1-turn-ideal-r4096-w32768 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| F1-turn-ideal-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| F1-turn-ideal-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| F1-turn-ideal-r4096-w32768 | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| C1-turn-ideal-r4096-w32768 | 0 | 120 | cold | 98.086 | — | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | coverage 2 · stableSeam 33 · unpublished 2 |
| C1-turn-ideal-r4096-w32768 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| C1-turn-ideal-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| C1-turn-ideal-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| C1-turn-ideal-r4096-w32768 | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| B1-ridge-ideal-r4096-w32768 | 0 | 240 | out | 96.788 | 167 | 15 | 15 | 15 | 250.25 | 0 | 0 | 15 | stableSeam 20 · moving 54 |
| B1-ridge-ideal-r4096-w32768 | 240 | 300 | reverse | 96.993 | 5 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 54 |
| B1-ridge-ideal-r4096-w32768 | 300 | 540 | back | 88.060 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 37 · coverage 2 · moving 177 |
| B1-ridge-ideal-r4096-w32768 | 540 | 631 | home | 98.958 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 |
| F1-ridge-ideal-r4096-w32768 | 0 | 240 | out | 97.092 | 150 | 15 | 15 | 15 | 250.25 | 0 | 0 | 15 | stableSeam 6 · moving 50 · unpublished 6 · selection 5 |
| F1-ridge-ideal-r4096-w32768 | 240 | 300 | reverse | 95.657 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 60 · selection 18 |
| F1-ridge-ideal-r4096-w32768 | 300 | 540 | back | 91.708 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 46 · coverage 2 · selection 10 · moving 91 · unpublished 1 |
| F1-ridge-ideal-r4096-w32768 | 540 | 631 | home | 99.175 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 19 |
| C1-ridge-ideal-r4096-w32768 | 0 | 240 | out | 97.092 | 150 | 16 | 16 | 16 | 266.933 | 0 | 0 | 16 | stableSeam 6 · moving 50 · unpublished 6 · selection 5 |
| C1-ridge-ideal-r4096-w32768 | 240 | 300 | reverse | 95.657 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 60 · selection 18 |
| C1-ridge-ideal-r4096-w32768 | 300 | 540 | back | 91.708 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 46 · coverage 2 · selection 10 · moving 91 · unpublished 1 |
| C1-ridge-ideal-r4096-w32768 | 540 | 631 | home | 99.175 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 19 |
| B1-pressure-ideal-r4096-w32768 | 0 | 180 | restrict | 14.677 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · source 1040 · unpublished 609 · stableSeam 1 |
| B1-pressure-ideal-r4096-w32768 | 180 | 541 | restore | 97.416 | 21 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| F1-pressure-ideal-r4096-w32768 | 0 | 180 | restrict | 14.677 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · source 1040 · unpublished 609 · stableSeam 1 |
| F1-pressure-ideal-r4096-w32768 | 180 | 541 | restore | 97.416 | 21 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| C1-pressure-ideal-r4096-w32768 | 0 | 180 | restrict | 14.677 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · source 1040 · unpublished 609 · stableSeam 1 |
| C1-pressure-ideal-r4096-w32768 | 180 | 541 | restore | 97.416 | 21 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| B1-turn-fast-r4096-w32768 | 0 | 120 | cold | 95.758 | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | coverage 2 · stableSeam 37 · moving 43 |
| B1-turn-fast-r4096-w32768 | 120 | 180 | turn | 98.915 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 · selection 1 |
| B1-turn-fast-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 50 |
| B1-turn-fast-r4096-w32768 | 240 | 300 | restart | 96.907 | 56 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · unpublished 17 |
| B1-turn-fast-r4096-w32768 | 300 | 361 | stop | 96.294 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 66 · selection 4 |
| F1-turn-fast-r4096-w32768 | 0 | 120 | cold | 98.086 | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | coverage 2 · stableSeam 33 · unpublished 2 |
| F1-turn-fast-r4096-w32768 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| F1-turn-fast-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| F1-turn-fast-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| F1-turn-fast-r4096-w32768 | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| C1-turn-fast-r4096-w32768 | 0 | 120 | cold | 98.086 | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | coverage 2 · stableSeam 33 · unpublished 2 |
| C1-turn-fast-r4096-w32768 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| C1-turn-fast-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| C1-turn-fast-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| C1-turn-fast-r4096-w32768 | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| B1-ridge-fast-r4096-w32768 | 0 | 240 | out | 96.788 | 167 | 16 | 16 | 16 | 266.933 | 0 | 0 | 16 | stableSeam 20 · moving 54 |
| B1-ridge-fast-r4096-w32768 | 240 | 300 | reverse | 96.993 | 5 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 54 |
| B1-ridge-fast-r4096-w32768 | 300 | 540 | back | 88.060 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 37 · coverage 2 · moving 177 |
| B1-ridge-fast-r4096-w32768 | 540 | 631 | home | 98.958 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 |
| F1-ridge-fast-r4096-w32768 | 0 | 240 | out | 97.092 | 150 | 16 | 16 | 16 | 266.933 | 0 | 0 | 16 | stableSeam 6 · moving 50 · unpublished 6 · selection 5 |
| F1-ridge-fast-r4096-w32768 | 240 | 300 | reverse | 95.657 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 60 · selection 18 |
| F1-ridge-fast-r4096-w32768 | 300 | 540 | back | 91.708 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 46 · coverage 2 · selection 10 · moving 91 · unpublished 1 |
| F1-ridge-fast-r4096-w32768 | 540 | 631 | home | 99.175 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 19 |
| C1-ridge-fast-r4096-w32768 | 0 | 240 | out | 97.092 | 150 | 17 | 17 | 17 | 283.617 | 0 | 0 | 17 | stableSeam 6 · moving 50 · unpublished 6 · selection 5 |
| C1-ridge-fast-r4096-w32768 | 240 | 300 | reverse | 95.657 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 60 · selection 18 |
| C1-ridge-fast-r4096-w32768 | 300 | 540 | back | 91.708 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 46 · coverage 2 · selection 10 · moving 91 · unpublished 1 |
| C1-ridge-fast-r4096-w32768 | 540 | 631 | home | 99.175 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 19 |
| B1-pressure-fast-r4096-w32768 | 0 | 180 | restrict | 14.677 | — | 1 | 1 | 1 | 16.683 | 0 | 0 | 1 | coverage 1 · source 1040 · unpublished 609 · stableSeam 1 |
| B1-pressure-fast-r4096-w32768 | 180 | 541 | restore | 97.416 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| F1-pressure-fast-r4096-w32768 | 0 | 180 | restrict | 14.677 | — | 1 | 1 | 1 | 16.683 | 0 | 0 | 1 | coverage 1 · source 1040 · unpublished 609 · stableSeam 1 |
| F1-pressure-fast-r4096-w32768 | 180 | 541 | restore | 97.416 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| C1-pressure-fast-r4096-w32768 | 0 | 180 | restrict | 14.677 | — | 1 | 1 | 1 | 16.683 | 0 | 0 | 1 | coverage 1 · source 1040 · unpublished 609 · stableSeam 1 |
| C1-pressure-fast-r4096-w32768 | 180 | 541 | restore | 97.416 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| B1-turn-slow-r4096-w32768 | 0 | 120 | cold | 0.621 | — | 26 | 26 | 26 | 433.767 | 0 | 0 | 26 | moving 347 · source 867 · unpublished 707 |
| B1-turn-slow-r4096-w32768 | 120 | 180 | turn | 98.915 | 28 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 · selection 1 |
| B1-turn-slow-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 50 |
| B1-turn-slow-r4096-w32768 | 240 | 300 | restart | 96.907 | 56 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · unpublished 17 |
| B1-turn-slow-r4096-w32768 | 300 | 361 | stop | 96.294 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 66 · selection 4 |
| F1-turn-slow-r4096-w32768 | 0 | 120 | cold | 1.500 | — | 25 | 25 | 25 | 417.083 | 0 | 0 | 25 | moving 232 · source 964 · coverage 1 · unpublished 707 |
| F1-turn-slow-r4096-w32768 | 120 | 180 | turn | 99.045 | 18 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| F1-turn-slow-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| F1-turn-slow-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| F1-turn-slow-r4096-w32768 | 300 | 361 | stop | 97.324 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| C1-turn-slow-r4096-w32768 | 0 | 120 | cold | 1.500 | — | 48 | 48 | 48 | 800.8 | 0 | 0 | 48 | moving 232 · source 964 · coverage 1 · unpublished 707 |
| C1-turn-slow-r4096-w32768 | 120 | 180 | turn | 99.045 | 18 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| C1-turn-slow-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| C1-turn-slow-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| C1-turn-slow-r4096-w32768 | 300 | 361 | stop | 97.324 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| B1-ridge-slow-r4096-w32768 | 0 | 240 | out | 0.000 | 167 | 38 | 123 | 41 | 684.017 | 1 | 3 | 38 | source 356 · unpublished 1948 |
| B1-ridge-slow-r4096-w32768 | 240 | 300 | reverse | 96.993 | 5 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 54 |
| B1-ridge-slow-r4096-w32768 | 300 | 540 | back | 88.060 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 37 · coverage 2 · moving 177 |
| B1-ridge-slow-r4096-w32768 | 540 | 631 | home | 98.958 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 |
| F1-ridge-slow-r4096-w32768 | 0 | 240 | out | 0.000 | 150 | 37 | 48 | 45 | 750.75 | 1 | 8 | 37 | source 207 · unpublished 2097 |
| F1-ridge-slow-r4096-w32768 | 240 | 300 | reverse | 95.657 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 60 · selection 18 |
| F1-ridge-slow-r4096-w32768 | 300 | 540 | back | 91.708 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 46 · coverage 2 · selection 10 · moving 91 · unpublished 1 |
| F1-ridge-slow-r4096-w32768 | 540 | 631 | home | 99.175 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 19 |
| C1-ridge-slow-r4096-w32768 | 0 | 240 | out | 0.000 | 150 | 48 | 48 | 48 | 800.8 | 0 | 0 | 48 | source 207 · unpublished 2097 |
| C1-ridge-slow-r4096-w32768 | 240 | 300 | reverse | 95.657 | 14 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 60 · selection 18 |
| C1-ridge-slow-r4096-w32768 | 300 | 540 | back | 91.708 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 46 · coverage 2 · selection 10 · moving 91 · unpublished 1 |
| C1-ridge-slow-r4096-w32768 | 540 | 631 | home | 99.175 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 19 |
| B1-pressure-slow-r4096-w32768 | 0 | 180 | restrict | 0.672 | — | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | moving 342 · source 987 · unpublished 593 |
| B1-pressure-slow-r4096-w32768 | 180 | 541 | restore | 32.093 | 67 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 17 · source 696 · unpublished 600 |
| F1-pressure-slow-r4096-w32768 | 0 | 180 | restrict | 0.672 | — | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | moving 342 · source 987 · unpublished 593 |
| F1-pressure-slow-r4096-w32768 | 180 | 541 | restore | 32.093 | 67 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 17 · source 696 · unpublished 600 |
| C1-pressure-slow-r4096-w32768 | 0 | 180 | restrict | 0.672 | — | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | moving 342 · source 987 · unpublished 593 |
| C1-pressure-slow-r4096-w32768 | 180 | 541 | restore | 32.093 | 67 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 17 · source 696 · unpublished 600 |
| B1-turn-disc-r4096-w32768-delay | 0 | 120 | cold | 34.196 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | coverage 2 · stableSeam 16 · moving 954 · source 300 |
| B1-turn-disc-r4096-w32768-delay | 120 | 180 | turn | 98.915 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 · selection 1 |
| B1-turn-disc-r4096-w32768-delay | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 50 |
| B1-turn-disc-r4096-w32768-delay | 240 | 300 | restart | 96.907 | 56 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · unpublished 17 |
| B1-turn-disc-r4096-w32768-delay | 300 | 361 | stop | 96.294 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 66 · selection 4 |
| F1-turn-disc-r4096-w32768-delay | 0 | 120 | cold | 35.799 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | coverage 2 · stableSeam 20 · moving 919 · source 300 |
| F1-turn-disc-r4096-w32768-delay | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| F1-turn-disc-r4096-w32768-delay | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| F1-turn-disc-r4096-w32768-delay | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| F1-turn-disc-r4096-w32768-delay | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| C1-turn-disc-r4096-w32768-delay | 0 | 120 | cold | 35.799 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | coverage 2 · stableSeam 20 · moving 919 · source 300 |
| C1-turn-disc-r4096-w32768-delay | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| C1-turn-disc-r4096-w32768-delay | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| C1-turn-disc-r4096-w32768-delay | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| C1-turn-disc-r4096-w32768-delay | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| B1-arc-disc-r4096-w32768-delay | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 1913 · source 386 · selection 4 |
| B1-arc-disc-r4096-w32768-delay | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 124 · stableSeam 84 · selection 23 |
| B1-arc-disc-r4096-w32768-delay | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 52 · selection 4 |
| B1-arc-disc-r4096-w32768-delay | 36 | 120 | sweep | 95.660 | 30 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 60 · unpublished 40 |
| B1-arc-disc-r4096-w32768-delay | 120 | 480 | moderate | 97.830 | 311 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 5 · moving 45 |
| B1-arc-disc-r4096-w32768-delay | 480 | 541 | ground | 99.602 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 9 |
| F1-arc-disc-r4096-w32768-delay | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 2244 · source 59 |
| F1-arc-disc-r4096-w32768-delay | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 305 · stableSeam 19 |
| F1-arc-disc-r4096-w32768-delay | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-arc-disc-r4096-w32768-delay | 36 | 120 | sweep | 100.000 | 10 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-arc-disc-r4096-w32768-delay | 120 | 480 | moderate | 99.957 | 281 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 1 |
| F1-arc-disc-r4096-w32768-delay | 480 | 541 | ground | 99.425 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| C1-arc-disc-r4096-w32768-delay | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 2244 · source 59 |
| C1-arc-disc-r4096-w32768-delay | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 305 · stableSeam 19 |
| C1-arc-disc-r4096-w32768-delay | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-arc-disc-r4096-w32768-delay | 36 | 120 | sweep | 100.000 | 10 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-arc-disc-r4096-w32768-delay | 120 | 480 | moderate | 99.957 | 281 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 1 |
| C1-arc-disc-r4096-w32768-delay | 480 | 541 | ground | 99.425 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| B1-edge-disc-r4096-w32768-cap3000 | 0 | 120 | edge | 100.000 | 23 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | — |
| B1-edge-disc-r4096-w32768-cap3000 | 120 | 221 | corner | 5.721 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 1449 · selection 251 · coverage 11 · height 3 |
| B1-edge-disc-r4096-w32768-cap3000 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| B1-edge-disc-r4096-w32768-cap3000 | 341 | 442 | corner | 93.962 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 64 · selection 75 |
| F1-edge-disc-r4096-w32768-cap3000 | 0 | 120 | edge | 100.000 | 23 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | — |
| F1-edge-disc-r4096-w32768-cap3000 | 120 | 221 | corner | 5.721 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 374 · coverage 11 · height 3 · unpublished 1326 |
| F1-edge-disc-r4096-w32768-cap3000 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| F1-edge-disc-r4096-w32768-cap3000 | 341 | 442 | corner | 94.396 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 86 · stableSeam 43 |
| C1-edge-disc-r4096-w32768-cap3000 | 0 | 120 | edge | 100.000 | 21 | 22 | 22 | 22 | 367.033 | 0 | 0 | 22 | — |
| C1-edge-disc-r4096-w32768-cap3000 | 120 | 221 | corner | 75.798 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 13 · selection 251 · stableSeam 82 · height 10 · unpublished 69 · unresolved 15 |
| C1-edge-disc-r4096-w32768-cap3000 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| C1-edge-disc-r4096-w32768-cap3000 | 341 | 442 | corner | 93.962 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 64 · selection 75 |
| B1-arc-disc-r4096-w32768-cap3000 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 1913 · source 386 · selection 4 |
| B1-arc-disc-r4096-w32768-cap3000 | 12 | 24 | reverse | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 124 · stableSeam 84 · selection 23 |
| B1-arc-disc-r4096-w32768-cap3000 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 52 · selection 4 |
| B1-arc-disc-r4096-w32768-cap3000 | 36 | 120 | sweep | 95.660 | 30 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 60 · unpublished 40 |
| B1-arc-disc-r4096-w32768-cap3000 | 120 | 480 | moderate | 97.830 | — | 0 | — | 199 | 3319.983 | 1 | 199 | 199 | stableSeam 5 · moving 45 |
| B1-arc-disc-r4096-w32768-cap3000 | 480 | 541 | ground | 0.000 | — | — | — | 61 | 1017.683 | 0 | 0 | 61 | unpublished 2259 |
| F1-arc-disc-r4096-w32768-cap3000 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 2244 · source 59 |
| F1-arc-disc-r4096-w32768-cap3000 | 12 | 24 | reverse | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 305 · stableSeam 19 |
| F1-arc-disc-r4096-w32768-cap3000 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-arc-disc-r4096-w32768-cap3000 | 36 | 120 | sweep | 100.000 | 10 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-arc-disc-r4096-w32768-cap3000 | 120 | 480 | moderate | 99.957 | — | 0 | — | 199 | 3319.983 | 2 | 199 | 198 | stableSeam 1 |
| F1-arc-disc-r4096-w32768-cap3000 | 480 | 541 | ground | 0.000 | — | — | — | 61 | 1017.683 | 0 | 0 | 61 | unpublished 2258 · selection 1 |
| C1-arc-disc-r4096-w32768-cap3000 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 2244 · source 59 |
| C1-arc-disc-r4096-w32768-cap3000 | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 305 · stableSeam 19 |
| C1-arc-disc-r4096-w32768-cap3000 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-arc-disc-r4096-w32768-cap3000 | 36 | 120 | sweep | 100.000 | 10 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-arc-disc-r4096-w32768-cap3000 | 120 | 480 | moderate | 99.957 | 281 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 1 |
| C1-arc-disc-r4096-w32768-cap3000 | 480 | 541 | ground | 99.292 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 6 · unresolved 4 · unpublished 5 · selection 1 |
| B1-turn-disc-r4096-w32768-cap3000 | 0 | 120 | cold | 1.604 | — | 14 | — | 95 | 1584.917 | 2 | 81 | 64 | unpublished 1600 · coverage 2 · source 300 |
| B1-turn-disc-r4096-w32768-cap3000 | 120 | 180 | turn | 0.000 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 2303 · selection 1 |
| B1-turn-disc-r4096-w32768-cap3000 | 180 | 240 | return | 1.857 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 1903 |
| B1-turn-disc-r4096-w32768-cap3000 | 240 | 300 | restart | 1.753 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 1906 |
| B1-turn-disc-r4096-w32768-cap3000 | 300 | 361 | stop | 1.750 | — | — | — | 61 | 1017.683 | 0 | 0 | 61 | unpublished 1904 · coverage 1 · selection 4 |
| F1-turn-disc-r4096-w32768-cap3000 | 0 | 120 | cold | 1.604 | — | 14 | — | 91 | 1518.183 | 2 | 77 | 64 | unpublished 1600 · coverage 2 · source 300 |
| F1-turn-disc-r4096-w32768-cap3000 | 120 | 180 | turn | 0.000 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 2303 · selection 1 |
| F1-turn-disc-r4096-w32768-cap3000 | 180 | 240 | return | 1.857 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 1898 · selection 5 |
| F1-turn-disc-r4096-w32768-cap3000 | 240 | 300 | restart | 1.753 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 1901 · selection 5 |
| F1-turn-disc-r4096-w32768-cap3000 | 300 | 361 | stop | 1.750 | — | — | — | 61 | 1017.683 | 0 | 0 | 61 | unpublished 1906 · selection 2 · coverage 1 |
| C1-turn-disc-r4096-w32768-cap3000 | 0 | 120 | cold | 24.728 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | unpublished 272 · coverage 2 · unresolved 37 · stableSeam 4 · moving 840 · source 300 |
| C1-turn-disc-r4096-w32768-cap3000 | 120 | 180 | turn | 97.960 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · unpublished 14 · unresolved 20 · selection 1 |
| C1-turn-disc-r4096-w32768-cap3000 | 180 | 240 | return | 78.339 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 341 · unresolved 70 · height 1 · selection 5 · stableSeam 3 |
| C1-turn-disc-r4096-w32768-cap3000 | 240 | 300 | restart | 79.639 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 336 · unresolved 53 · selection 5 · height 1 |
| C1-turn-disc-r4096-w32768-cap3000 | 300 | 361 | stop | 78.693 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 334 · unresolved 69 · selection 2 · coverage 1 · height 1 · stableSeam 7 |
| B1-descent-disc-r4096-w32768-cap3000 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| B1-descent-disc-r4096-w32768-cap3000 | 120 | 240 | nadir | 0.000 | — | — | — | 120 | 2002.0 | 0 | 0 | 120 | unpublished 1525 · selection 670 · source 109 |
| B1-descent-disc-r4096-w32768-cap3000 | 240 | 360 | oblique | 0.000 | — | — | — | 120 | 2002.0 | 0 | 0 | 120 | unpublished 1729 · selection 495 · source 80 |
| B1-descent-disc-r4096-w32768-cap3000 | 360 | 2860 | descend | 0.000 | — | 150 | — | 2461 | 41057.683 | 4 | 2311 | 1455 | unpublished 1745 · selection 475 · source 84 |
| B1-descent-disc-r4096-w32768-cap3000 | 2860 | 3001 | land | 5.187 | — | — | — | 141 | 2352.35 | 0 | 0 | 141 | coverage 2 · height 1 · unpublished 1898 |
| F1-descent-disc-r4096-w32768-cap3000 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| F1-descent-disc-r4096-w32768-cap3000 | 120 | 240 | nadir | 0.000 | — | — | — | 120 | 2002.0 | 0 | 0 | 120 | unpublished 1801 · selection 489 · source 14 |
| F1-descent-disc-r4096-w32768-cap3000 | 240 | 360 | oblique | 0.000 | — | — | — | 120 | 2002.0 | 0 | 0 | 120 | unpublished 1975 · selection 314 · source 15 |
| F1-descent-disc-r4096-w32768-cap3000 | 360 | 2860 | descend | 0.000 | — | 150 | — | 2461 | 41057.683 | 4 | 2311 | 1455 | unpublished 2007 · selection 271 · source 26 |
| F1-descent-disc-r4096-w32768-cap3000 | 2860 | 3001 | land | 5.187 | — | — | — | 141 | 2352.35 | 0 | 0 | 141 | coverage 2 · height 1 · unpublished 1896 · selection 2 |
| C1-descent-disc-r4096-w32768-cap3000 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| C1-descent-disc-r4096-w32768-cap3000 | 120 | 240 | nadir | 26.302 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 1067 · selection 489 · unresolved 128 · source 14 |
| C1-descent-disc-r4096-w32768-cap3000 | 240 | 360 | oblique | 51.215 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 668 · unresolved 121 · selection 314 · stableSeam 5 · height 1 · source 15 |
| C1-descent-disc-r4096-w32768-cap3000 | 360 | 2860 | descend | 54.514 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 619 · unresolved 110 · stableSeam 18 · selection 271 · height 2 · moving 2 · source 26 |
| C1-descent-disc-r4096-w32768-cap3000 | 2860 | 3001 | land | 94.065 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · height 1 · unpublished 79 · selection 2 · unresolved 35 |
| B1-walk-disc-r4096-w32768-cap3000 | 0 | 300 | walk | 3.170 | — | — | — | 300 | 5005.0 | 0 | 0 | 300 | unpublished 1556 · coverage 2 |
| B1-walk-disc-r4096-w32768-cap3000 | 300 | 421 | stop | 3.162 | — | — | — | 121 | 2018.683 | 0 | 0 | 121 | coverage 2 · unpublished 1560 |
| F1-walk-disc-r4096-w32768-cap3000 | 0 | 300 | walk | 3.170 | — | — | — | 300 | 5005.0 | 0 | 0 | 300 | unpublished 1552 · coverage 2 · selection 4 |
| F1-walk-disc-r4096-w32768-cap3000 | 300 | 421 | stop | 3.162 | — | — | — | 121 | 2018.683 | 0 | 0 | 121 | coverage 2 · unpublished 1560 |
| C1-walk-disc-r4096-w32768-cap3000 | 0 | 300 | walk | 37.042 | — | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | unpublished 560 · coverage 2 · unresolved 95 · height 1 · moving 351 · selection 4 |
| C1-walk-disc-r4096-w32768-cap3000 | 300 | 421 | stop | 62.430 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · unpublished 487 · unresolved 114 · stableSeam 2 · height 1 |
| B1-swivel-disc-r4096-w32768 | 0 | 180 | restrict | 19.948 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 1 · stableSeam 12 · source 943 · unpublished 593 |
| B1-swivel-disc-r4096-w32768 | 180 | 220 | restore | 97.416 | 27 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| B1-swivel-disc-r4096-w32768 | 220 | 295 | yaw | 74.381 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 457 · coverage 2 · stableSeam 75 · selection 21 · height 4 |
| B1-swivel-disc-r4096-w32768 | 295 | 376 | tilt | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| B1-swivel-disc-r4096-w32768 | 376 | 480 | return | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| B1-swivel-disc-r4096-w32768 | 480 | 541 | hold | 97.179 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 65 |
| F1-swivel-disc-r4096-w32768 | 0 | 180 | restrict | 19.948 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 1 · stableSeam 12 · source 943 · unpublished 593 |
| F1-swivel-disc-r4096-w32768 | 180 | 220 | restore | 97.416 | 27 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| F1-swivel-disc-r4096-w32768 | 220 | 295 | yaw | 74.381 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 457 · coverage 2 · stableSeam 75 · selection 21 · height 4 |
| F1-swivel-disc-r4096-w32768 | 295 | 376 | tilt | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-swivel-disc-r4096-w32768 | 376 | 480 | return | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-swivel-disc-r4096-w32768 | 480 | 541 | hold | 97.179 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 65 |
| C1-swivel-disc-r4096-w32768 | 0 | 180 | restrict | 19.948 | — | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | coverage 1 · stableSeam 12 · source 943 · unpublished 593 |
| C1-swivel-disc-r4096-w32768 | 180 | 220 | restore | 97.416 | 27 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 49 |
| C1-swivel-disc-r4096-w32768 | 220 | 295 | yaw | 81.118 | 74 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 326 · coverage 2 · height 6 · selection 22 · stableSeam 56 |
| C1-swivel-disc-r4096-w32768 | 295 | 376 | tilt | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-swivel-disc-r4096-w32768 | 376 | 480 | return | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-swivel-disc-r4096-w32768 | 480 | 541 | hold | 97.830 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 49 · selection 1 |
| B1-breakwater-disc-r4096-w32768 | 0 | 105 | move | 100.000 | 27 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | — |
| B1-breakwater-disc-r4096-w32768 | 105 | 173 | look | 100.000 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| B1-breakwater-disc-r4096-w32768 | 173 | 300 | back | 88.151 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 164 · unpublished 9 · stableSeam 77 · selection 23 |
| B1-breakwater-disc-r4096-w32768 | 300 | 373 | pause | 77.496 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 86 · moving 329 · selection 27 |
| B1-breakwater-disc-r4096-w32768 | 373 | 530 | go | 86.675 | 107 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 59 · moving 122 · unpublished 120 · selection 6 |
| B1-breakwater-disc-r4096-w32768 | 530 | 601 | brake | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-breakwater-disc-r4096-w32768 | 0 | 105 | move | 100.000 | 27 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | — |
| F1-breakwater-disc-r4096-w32768 | 105 | 173 | look | 100.000 | 60 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-breakwater-disc-r4096-w32768 | 173 | 300 | back | 86.328 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 56 · moving 212 · selection 13 · unpublished 34 |
| F1-breakwater-disc-r4096-w32768 | 300 | 373 | pause | 76.381 | 68 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 7 · height 2 · stableSeam 95 · moving 348 · selection 14 |
| F1-breakwater-disc-r4096-w32768 | 373 | 530 | go | 91.710 | 68 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 86 · selection 10 · moving 91 · unpublished 4 |
| F1-breakwater-disc-r4096-w32768 | 530 | 601 | brake | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-breakwater-disc-r4096-w32768 | 0 | 105 | move | 100.000 | 27 | 12 | 12 | 12 | 200.2 | 0 | 0 | 12 | — |
| C1-breakwater-disc-r4096-w32768 | 105 | 173 | look | 100.000 | 60 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-breakwater-disc-r4096-w32768 | 173 | 300 | back | 86.328 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 56 · moving 212 · selection 13 · unpublished 34 |
| C1-breakwater-disc-r4096-w32768 | 300 | 373 | pause | 76.381 | 68 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 7 · height 2 · stableSeam 95 · moving 348 · selection 14 |
| C1-breakwater-disc-r4096-w32768 | 373 | 530 | go | 91.710 | 68 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 86 · selection 10 · moving 91 · unpublished 4 |
| C1-breakwater-disc-r4096-w32768 | 530 | 601 | brake | 100.000 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| B1-relief-disc-r4096-w32768 | 0 | 120 | cold | 34.196 | — | 14 | — | 78 | 1301.3 | 1 | 64 | 64 | coverage 2 · stableSeam 16 · moving 954 · source 300 |
| B1-relief-disc-r4096-w32768 | 120 | 180 | turn | 98.915 | 26 | 26 | 26 | 26 | 433.767 | 0 | 0 | 26 | stableSeam 24 · selection 1 |
| B1-relief-disc-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 50 |
| B1-relief-disc-r4096-w32768 | 240 | 300 | restart | 96.907 | 56 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · unpublished 17 |
| B1-relief-disc-r4096-w32768 | 300 | 361 | stop | 96.294 | 22 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · stableSeam 66 · selection 4 |
| F1-relief-disc-r4096-w32768 | 0 | 120 | cold | 35.799 | — | 14 | — | 78 | 1301.3 | 1 | 64 | 64 | coverage 2 · stableSeam 20 · moving 919 · source 300 |
| F1-relief-disc-r4096-w32768 | 120 | 180 | turn | 99.045 | 26 | 26 | 26 | 26 | 433.767 | 0 | 0 | 26 | stableSeam 21 · selection 1 |
| F1-relief-disc-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| F1-relief-disc-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| F1-relief-disc-r4096-w32768 | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| C1-relief-disc-r4096-w32768 | 0 | 120 | cold | 35.799 | — | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | coverage 2 · stableSeam 20 · moving 919 · source 300 |
| C1-relief-disc-r4096-w32768 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| C1-relief-disc-r4096-w32768 | 180 | 240 | return | 97.370 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 44 · height 1 · selection 5 |
| C1-relief-disc-r4096-w32768 | 240 | 300 | restart | 95.464 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 42 · selection 5 · unpublished 25 · moving 14 · height 1 |
| C1-relief-disc-r4096-w32768 | 300 | 361 | stop | 97.324 | 12 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 46 · selection 2 · height 1 |
| B1-turn-disc-r4096-w32768-cap4500 | 0 | 120 | cold | 1.604 | — | 14 | — | 83 | 1384.717 | 2 | 69 | 64 | unpublished 1600 · coverage 2 · source 300 |
| B1-turn-disc-r4096-w32768-cap4500 | 120 | 180 | turn | 98.915 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 24 · selection 1 |
| B1-turn-disc-r4096-w32768-cap4500 | 180 | 240 | return | 1.857 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 1903 |
| B1-turn-disc-r4096-w32768-cap4500 | 240 | 300 | restart | 1.753 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 1906 |
| B1-turn-disc-r4096-w32768-cap4500 | 300 | 361 | stop | 1.750 | — | — | — | 61 | 1017.683 | 0 | 0 | 61 | unpublished 1904 · coverage 1 · selection 4 |
| F1-turn-disc-r4096-w32768-cap4500 | 0 | 120 | cold | 35.799 | — | 14 | — | 79 | 1317.983 | 2 | 65 | 64 | coverage 2 · stableSeam 20 · moving 919 · source 300 |
| F1-turn-disc-r4096-w32768-cap4500 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| F1-turn-disc-r4096-w32768-cap4500 | 180 | 240 | return | 1.857 | — | — | — | 60 | 1001.0 | 0 | 0 | 60 | unpublished 1898 · selection 5 |
| F1-turn-disc-r4096-w32768-cap4500 | 240 | 300 | restart | 1.753 | — | 14 | — | 56 | 934.267 | 1 | 42 | 42 | unpublished 1901 · selection 5 |
| F1-turn-disc-r4096-w32768-cap4500 | 300 | 361 | stop | 1.750 | — | — | — | 61 | 1017.683 | 0 | 0 | 61 | unpublished 1906 · selection 2 · coverage 1 |
| C1-turn-disc-r4096-w32768-cap4500 | 0 | 120 | cold | 35.799 | 48 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | coverage 2 · stableSeam 20 · moving 919 · source 300 |
| C1-turn-disc-r4096-w32768-cap4500 | 120 | 180 | turn | 99.045 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 21 · selection 1 |
| C1-turn-disc-r4096-w32768-cap4500 | 180 | 240 | return | 96.184 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 35 · height 1 · selection 5 · unresolved 14 · unpublished 18 |
| C1-turn-disc-r4096-w32768-cap4500 | 240 | 300 | restart | 94.588 | 53 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 1 · stableSeam 33 · selection 5 · unpublished 53 · height 1 · unresolved 8 · moving 4 |
| C1-turn-disc-r4096-w32768-cap4500 | 300 | 361 | stop | 96.963 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 3 · stableSeam 38 · selection 2 · height 1 · unresolved 9 · unpublished 6 |
| B1-walk-disc-r4096-w32768-cap4500 | 0 | 300 | walk | 3.170 | — | 21 | — | 295 | 4921.583 | 1 | 274 | 274 | unpublished 1556 · coverage 2 |
| B1-walk-disc-r4096-w32768-cap4500 | 300 | 421 | stop | 3.162 | — | — | — | 121 | 2018.683 | 0 | 0 | 121 | coverage 2 · unpublished 1560 |
| F1-walk-disc-r4096-w32768-cap4500 | 0 | 300 | walk | 3.170 | — | 21 | — | 295 | 4921.583 | 1 | 274 | 274 | unpublished 1552 · coverage 2 · selection 4 |
| F1-walk-disc-r4096-w32768-cap4500 | 300 | 421 | stop | 3.162 | — | — | — | 121 | 2018.683 | 0 | 0 | 121 | coverage 2 · unpublished 1560 |
| C1-walk-disc-r4096-w32768-cap4500 | 0 | 300 | walk | 69.173 | — | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | stableSeam 26 · unpublished 64 · unresolved 32 · coverage 2 · height 1 · moving 367 · selection 4 |
| C1-walk-disc-r4096-w32768-cap4500 | 300 | 421 | stop | 92.808 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 33 · unresolved 34 · unpublished 47 · coverage 1 · height 1 |
| B1-descent-disc-r4096-w32768-cap4500 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| B1-descent-disc-r4096-w32768-cap4500 | 120 | 240 | nadir | 61.589 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 106 · selection 670 · source 109 |
| B1-descent-disc-r4096-w32768-cap4500 | 240 | 360 | oblique | 70.530 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 103 · selection 495 · height 1 · source 80 |
| B1-descent-disc-r4096-w32768-cap4500 | 360 | 2860 | descend | 69.575 | — | 0 | — | 775 | 12929.583 | 18 | 775 | 308 | stableSeam 92 · unpublished 21 · selection 455 · moving 48 · height 1 · source 84 |
| B1-descent-disc-r4096-w32768-cap4500 | 2860 | 3001 | land | 5.187 | — | — | — | 141 | 2352.35 | 0 | 0 | 141 | coverage 2 · height 1 · unpublished 1898 |
| F1-descent-disc-r4096-w32768-cap4500 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| F1-descent-disc-r4096-w32768-cap4500 | 120 | 240 | nadir | 0.000 | — | 0 | — | 113 | 1885.217 | 1 | 113 | 113 | unpublished 1801 · selection 489 · source 14 |
| F1-descent-disc-r4096-w32768-cap4500 | 240 | 360 | oblique | 81.467 | — | 7 | 7 | 7 | 116.783 | 0 | 0 | 7 | stableSeam 97 · selection 314 · height 1 · source 15 |
| F1-descent-disc-r4096-w32768-cap4500 | 360 | 2860 | descend | 80.382 | — | 0 | — | 326 | 5438.767 | 5 | 326 | 263 | stableSeam 105 · selection 271 · moving 49 · height 1 · source 26 |
| F1-descent-disc-r4096-w32768-cap4500 | 2860 | 3001 | land | 5.187 | — | — | — | 141 | 2352.35 | 0 | 0 | 141 | coverage 2 · height 1 · unpublished 1896 · selection 2 |
| C1-descent-disc-r4096-w32768-cap4500 | 0 | 120 | horizon | 88.586 | 33 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | coverage 1 · stableSeam 28 · moving 80 |
| C1-descent-disc-r4096-w32768-cap4500 | 120 | 240 | nadir | 52.734 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | unpublished 465 · unresolved 75 · stableSeam 46 · selection 489 · source 14 |
| C1-descent-disc-r4096-w32768-cap4500 | 240 | 360 | oblique | 81.467 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 97 · selection 314 · height 1 · source 15 |
| C1-descent-disc-r4096-w32768-cap4500 | 360 | 2860 | descend | 80.382 | 2467 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 105 · selection 271 · moving 49 · height 1 · source 26 |
| C1-descent-disc-r4096-w32768-cap4500 | 2860 | 3001 | land | 99.052 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 2 · height 1 · stableSeam 14 · selection 2 |
| B1-arc-disc-r4096-w32768-cap4500 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 1913 · source 386 · selection 4 |
| B1-arc-disc-r4096-w32768-cap4500 | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 124 · stableSeam 84 · selection 23 |
| B1-arc-disc-r4096-w32768-cap4500 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 52 · selection 4 |
| B1-arc-disc-r4096-w32768-cap4500 | 36 | 120 | sweep | 95.660 | 30 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | moving 60 · unpublished 40 |
| B1-arc-disc-r4096-w32768-cap4500 | 120 | 480 | moderate | 97.830 | 311 | 0 | 197 | 1 | 16.683 | 1 | 1 | 1 | stableSeam 5 · moving 45 |
| B1-arc-disc-r4096-w32768-cap4500 | 480 | 541 | ground | 99.602 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 9 |
| F1-arc-disc-r4096-w32768-cap4500 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 2244 · source 59 |
| F1-arc-disc-r4096-w32768-cap4500 | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 305 · stableSeam 19 |
| F1-arc-disc-r4096-w32768-cap4500 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-arc-disc-r4096-w32768-cap4500 | 36 | 120 | sweep | 100.000 | 10 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| F1-arc-disc-r4096-w32768-cap4500 | 120 | 480 | moderate | 99.957 | 281 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 1 |
| F1-arc-disc-r4096-w32768-cap4500 | 480 | 541 | ground | 99.425 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| C1-arc-disc-r4096-w32768-cap4500 | 0 | 12 | riseView | — | — | — | — | 12 | 200.2 | 0 | 0 | 12 | moving 2244 · source 59 |
| C1-arc-disc-r4096-w32768-cap4500 | 12 | 24 | reverse | — | — | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | moving 305 · stableSeam 19 |
| C1-arc-disc-r4096-w32768-cap4500 | 24 | 36 | retract | — | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-arc-disc-r4096-w32768-cap4500 | 36 | 120 | sweep | 100.000 | 10 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | — |
| C1-arc-disc-r4096-w32768-cap4500 | 120 | 480 | moderate | 99.957 | 281 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 1 |
| C1-arc-disc-r4096-w32768-cap4500 | 480 | 541 | ground | 99.425 | 0 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 12 · selection 1 |
| B1-edge-disc-r4096-w32768-cap4500 | 0 | 120 | edge | 100.000 | 23 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | — |
| B1-edge-disc-r4096-w32768-cap4500 | 120 | 221 | corner | 79.593 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 13 · selection 251 · stableSeam 97 · height 10 |
| B1-edge-disc-r4096-w32768-cap4500 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| B1-edge-disc-r4096-w32768-cap4500 | 341 | 442 | corner | 93.962 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 64 · selection 75 |
| F1-edge-disc-r4096-w32768-cap4500 | 0 | 120 | edge | 100.000 | 23 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | — |
| F1-edge-disc-r4096-w32768-cap4500 | 120 | 221 | corner | 73.927 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 374 · coverage 11 · height 10 · stableSeam 79 |
| F1-edge-disc-r4096-w32768-cap4500 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| F1-edge-disc-r4096-w32768-cap4500 | 341 | 442 | corner | 94.396 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | selection 86 · stableSeam 43 |
| C1-edge-disc-r4096-w32768-cap4500 | 0 | 120 | edge | 100.000 | 21 | 22 | 22 | 22 | 367.033 | 0 | 0 | 22 | — |
| C1-edge-disc-r4096-w32768-cap4500 | 120 | 221 | corner | 79.593 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | coverage 13 · selection 251 · stableSeam 97 · height 10 |
| C1-edge-disc-r4096-w32768-cap4500 | 221 | 341 | jump | 100.000 | 24 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | — |
| C1-edge-disc-r4096-w32768-cap4500 | 341 | 442 | corner | 93.962 | — | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | stableSeam 64 · selection 75 |
