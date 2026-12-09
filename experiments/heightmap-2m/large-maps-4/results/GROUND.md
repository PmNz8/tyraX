# Continuous safety

The original start is tick zero. Stable means the first admission held through the last tick. Times include every locked tick. Count means returns to locked after admission. After counts all such ticks. Longest includes startup. Reasons are exclusive in runtime priority order. A dash means unreachable or no valid hit.

## Movement with actual refusals

The distance integrates accepted stick travel only. Quality comes from the resulting camera at tick 30. Each trial has its own wall-independent simulation clock.

| Trial | First | Stable | Locked | Wait-ms | Count | After | Longest | Metres | At30% | Total-ms |
|---|---|---|---|---|---|---|---|---|---|---|
| B1-lap | 14 | 24 | 21 | 350.35 | 1 | 7 | 14 | 86.086 | 56.807 | 2502.5 |
| F1-lap | 14 | 24 | 21 | 350.35 | 1 | 7 | 14 | 86.086 | 52.449 | 2502.5 |
| C1-lap | 26 | 26 | 26 | 433.767 | 0 | 0 | 26 | 82.749 | 53.310 | 2502.5 |
| B1-exchange | 3 | 30 | 17 | 283.617 | 1 | 14 | 14 | 88.755 | 22.634 | 2502.5 |
| F1-exchange | 3 | 36 | 23 | 383.717 | 1 | 20 | 20 | 84.751 | 22.991 | 2502.5 |
| C1-exchange | 33 | 33 | 33 | 550.55 | 0 | 0 | 33 | 78.078 | 23.080 | 2502.5 |
| B1-walk | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 3.443 | 73.710 | 2502.5 |
| F1-walk | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 3.443 | 73.275 | 2502.5 |
| C1-walk | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 3.443 | 73.275 | 2502.5 |
| B1-walk3000 | — | — | 150 | 2502.5 | 0 | 0 | 150 | 0.0 | 3.232 | 2502.5 |
| F1-walk3000 | — | — | 150 | 2502.5 | 0 | 0 | 150 | 0.0 | 3.232 | 2502.5 |
| C1-walk3000 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 3.443 | 37.477 | 2502.5 |
| B1-relief | 16 | 120 | 65 | 1084.417 | 1 | 49 | 49 | 18.352 | 35.334 | 3503.5 |
| F1-relief | 16 | 120 | 65 | 1084.417 | 1 | 49 | 49 | 18.352 | 35.489 | 3503.5 |
| C1-relief | 16 | 16 | 16 | 266.933 | 0 | 0 | 16 | 34.701 | 35.489 | 3503.5 |

## Unchanged trajectories

| Trial | First | Stable | Locked | Wait-ms | Count | After | Longest | At30% | Total-ms | Causes |
|---|---|---|---|---|---|---|---|---|---|---|
| B1-turn-disc-r4096-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 34.196 | 6022.683 | source 3 · resolution 2 · morph 9 |
| F1-turn-disc-r4096-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 35.799 | 6022.683 | source 3 · resolution 2 · morph 9 |
| C1-turn-disc-r4096-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 35.799 | 6022.683 | source 3 · resolution 2 · morph 9 |
| B1-ridge-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 1.649 | 10527.183 | source 3 · resolution 2 · morph 18 |
| F1-ridge-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 2.908 | 10527.183 | source 3 · resolution 2 · morph 18 |
| C1-ridge-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 2.908 | 10527.183 | source 3 · resolution 2 · morph 18 |
| B1-lap-disc-r4096-w32768 | 18 | 22 | 20 | 333.667 | 1 | 2 | 18 | 44.770 | 31581.55 | source 3 · resolution 2 · morph 15 |
| F1-lap-disc-r4096-w32768 | 18 | 22 | 20 | 333.667 | 1 | 2 | 18 | 44.477 | 31581.55 | source 3 · resolution 2 · morph 15 |
| C1-lap-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 44.477 | 31581.55 | source 3 · resolution 2 · morph 15 · forecast 3 |
| B1-long-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 31.731 | 102118.683 | source 3 |
| F1-long-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 31.370 | 102118.683 | source 3 |
| C1-long-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 31.370 | 102118.683 | source 3 |
| B1-walk-disc-r4096-w32768 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 73.586 | 7023.683 | source 3 · resolution 2 · morph 16 |
| F1-walk-disc-r4096-w32768 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 73.213 | 7023.683 | source 3 · resolution 2 · morph 16 |
| C1-walk-disc-r4096-w32768 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 73.213 | 7023.683 | source 3 · resolution 2 · morph 16 |
| B1-high-disc-r4096-w32768 | 21 | 435 | 27 | 450.45 | 2 | 6 | 21 | 77.098 | 15031.683 | source 9 · resolution 2 · morph 16 |
| F1-high-disc-r4096-w32768 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 55.333 | 15031.683 | source 3 · resolution 2 · morph 16 |
| C1-high-disc-r4096-w32768 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 77.098 | 15031.683 | source 3 · resolution 2 · morph 16 |
| B1-start-disc-r4096-w32768 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 94.910 | 2519.183 | source 3 · clearance 11 · morph 7 |
| F1-start-disc-r4096-w32768 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 93.049 | 2519.183 | source 3 · clearance 11 · morph 7 |
| C1-start-disc-r4096-w32768 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 93.049 | 2519.183 | source 3 · clearance 11 · morph 7 |
| B1-orient-disc-r4096-w32768 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | 9.806 | 10143.467 | source 3 · resolution 2 · morph 15 |
| F1-orient-disc-r4096-w32768 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | 12.167 | 10143.467 | source 3 · resolution 2 · morph 15 |
| C1-orient-disc-r4096-w32768 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | 12.167 | 10143.467 | source 3 · resolution 2 · morph 15 |
| B1-descent-disc-r4096-w32768 | 20 | 2138 | 31 | 517.183 | 5 | 11 | 20 | 88.586 | 50066.683 | source 14 · resolution 2 · morph 15 |
| F1-descent-disc-r4096-w32768 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | 88.586 | 50066.683 | source 3 · resolution 2 · morph 15 |
| C1-descent-disc-r4096-w32768 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | 88.586 | 50066.683 | source 3 · resolution 2 · morph 15 |
| B1-pressure-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 19.948 | 9025.683 | source 3 |
| F1-pressure-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 19.948 | 9025.683 | source 3 |
| C1-pressure-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 19.948 | 9025.683 | source 3 |
| B1-flat-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 18.070 | 5038.367 | source 3 |
| F1-flat-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 20.255 | 5038.367 | source 3 |
| C1-flat-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 20.255 | 5038.367 | source 3 |
| B1-exposure-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 0.130 | 5038.367 | source 3 |
| F1-exposure-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 0.130 | 5038.367 | source 3 |
| C1-exposure-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 0.130 | 5038.367 | source 3 |
| B1-edge-disc-r4096-w32768 | 21 | 241 | 41 | 684.017 | 1 | 20 | 21 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 |
| F1-edge-disc-r4096-w32768 | 21 | 241 | 41 | 684.017 | 1 | 20 | 21 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 |
| C1-edge-disc-r4096-w32768 | 22 | 241 | 42 | 700.7 | 1 | 20 | 22 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 · forecast 1 |
| B1-jitter-disc-r4096-w32768 | 4 | 8 | 6 | 100.1 | 1 | 2 | 4 | 19.626 | 7023.683 | source 6 |
| F1-jitter-disc-r4096-w32768 | 4 | 4 | 4 | 66.733 | 0 | 0 | 4 | 19.846 | 7023.683 | source 4 |
| C1-jitter-disc-r4096-w32768 | 4 | 4 | 4 | 66.733 | 0 | 0 | 4 | 19.846 | 7023.683 | source 4 |
| B1-stress-slow-r4096-w32768 | 13 | 160 | 63 | 1051.05 | 1 | 50 | 50 | 0.000 | 15865.85 | source 33 · resolution 8 · morph 22 |
| F1-stress-slow-r4096-w32768 | 13 | 154 | 57 | 950.95 | 1 | 44 | 44 | 0.000 | 15865.85 | source 28 · resolution 7 · morph 22 |
| C1-stress-slow-r4096-w32768 | 13 | 154 | 57 | 950.95 | 1 | 44 | 44 | 0.000 | 15865.85 | source 28 · resolution 7 · morph 22 |
| B1-valley-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 100.000 | 10026.683 | source 3 · clearance 6 · morph 14 |
| F1-valley-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 100.000 | 10026.683 | source 3 · clearance 6 · morph 14 |
| C1-valley-disc-r4096-w32768 | 24 | 24 | 24 | 400.4 | 0 | 0 | 24 | 100.000 | 10026.683 | source 3 · clearance 6 · morph 14 · forecast 1 |
| B1-exchange-disc-r4096-w32768 | 3 | 40 | 28 | 467.133 | 1 | 25 | 25 | 23.372 | 140156.683 | source 3 · morph 24 · resolution 1 |
| F1-exchange-disc-r4096-w32768 | 3 | 40 | 28 | 467.133 | 1 | 25 | 25 | 23.372 | 140156.683 | source 3 · morph 24 · resolution 1 |
| C1-exchange-disc-r4096-w32768 | 39 | 39 | 39 | 650.65 | 0 | 0 | 39 | 23.372 | 140156.683 | source 3 · forecast 12 · morph 20 · resolution 4 |
| B1-arc-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| F1-arc-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| C1-arc-disc-r4096-w32768 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| B1-crossing-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 88.021 | 13029.683 | source 3 |
| F1-crossing-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 87.283 | 13029.683 | source 3 |
| C1-crossing-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 87.283 | 13029.683 | source 3 |
| B1-turn-disc-r512-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 10.006 | 6022.683 | source 3 · resolution 2 · morph 9 |
| F1-turn-disc-r512-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 11.826 | 6022.683 | source 3 · resolution 2 · morph 9 |
| C1-turn-disc-r512-w32768 | 17 | 17 | 17 | 283.617 | 0 | 0 | 17 | 11.826 | 6022.683 | source 3 · resolution 2 · morph 9 · forecast 3 |
| B1-turn-disc-r1024-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 20.985 | 6022.683 | source 3 · resolution 2 · morph 9 |
| F1-turn-disc-r1024-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 17.231 | 6022.683 | source 3 · resolution 2 · morph 9 |
| C1-turn-disc-r1024-w32768 | 17 | 17 | 17 | 283.617 | 0 | 0 | 17 | 17.231 | 6022.683 | source 3 · resolution 2 · morph 9 · forecast 3 |
| B1-turn-disc-r2048-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 32.186 | 6022.683 | source 3 · resolution 2 · morph 9 |
| F1-turn-disc-r2048-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 32.240 | 6022.683 | source 3 · resolution 2 · morph 9 |
| C1-turn-disc-r2048-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 32.240 | 6022.683 | source 3 · resolution 2 · morph 9 |
| B1-scale-disc-r512-w1024 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 29.011 | 5038.367 | source 3 |
| F1-scale-disc-r512-w1024 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 29.660 | 5038.367 | source 3 |
| C1-scale-disc-r512-w1024 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 29.660 | 5038.367 | source 3 |
| B1-scale-disc-r512-w4096 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 18.639 | 5038.367 | source 3 |
| F1-scale-disc-r512-w4096 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 23.177 | 5038.367 | source 3 |
| C1-scale-disc-r512-w4096 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 23.177 | 5038.367 | source 3 |
| B1-scale-disc-r512-w8192 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 18.639 | 5038.367 | source 3 |
| F1-scale-disc-r512-w8192 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 23.177 | 5038.367 | source 3 |
| C1-scale-disc-r512-w8192 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 23.177 | 5038.367 | source 3 |
| B1-scale-disc-r512-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 18.639 | 5038.367 | source 3 |
| F1-scale-disc-r512-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 23.177 | 5038.367 | source 3 |
| C1-scale-disc-r512-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 23.177 | 5038.367 | source 3 |
| B1-turn-ideal-r4096-w32768 | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | 96.793 | 6022.683 | morph 10 |
| F1-turn-ideal-r4096-w32768 | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | 98.086 | 6022.683 | morph 10 |
| C1-turn-ideal-r4096-w32768 | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | 98.086 | 6022.683 | morph 10 |
| B1-ridge-ideal-r4096-w32768 | 15 | 15 | 15 | 250.25 | 0 | 0 | 15 | 96.788 | 10527.183 | morph 15 |
| F1-ridge-ideal-r4096-w32768 | 15 | 15 | 15 | 250.25 | 0 | 0 | 15 | 97.092 | 10527.183 | morph 15 |
| C1-ridge-ideal-r4096-w32768 | 16 | 16 | 16 | 266.933 | 0 | 0 | 16 | 97.092 | 10527.183 | morph 15 · forecast 1 |
| B1-pressure-ideal-r4096-w32768 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | 14.677 | 9025.683 | — |
| F1-pressure-ideal-r4096-w32768 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | 14.677 | 9025.683 | — |
| C1-pressure-ideal-r4096-w32768 | 0 | 0 | 0 | 0.0 | 0 | 0 | 0 | 14.677 | 9025.683 | — |
| B1-turn-fast-r4096-w32768 | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | 95.758 | 6022.683 | source 1 · morph 10 |
| F1-turn-fast-r4096-w32768 | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | 98.086 | 6022.683 | source 1 · morph 10 |
| C1-turn-fast-r4096-w32768 | 11 | 11 | 11 | 183.517 | 0 | 0 | 11 | 98.086 | 6022.683 | source 1 · morph 10 |
| B1-ridge-fast-r4096-w32768 | 16 | 16 | 16 | 266.933 | 0 | 0 | 16 | 96.788 | 10527.183 | source 1 · morph 15 |
| F1-ridge-fast-r4096-w32768 | 16 | 16 | 16 | 266.933 | 0 | 0 | 16 | 97.092 | 10527.183 | source 1 · morph 15 |
| C1-ridge-fast-r4096-w32768 | 17 | 17 | 17 | 283.617 | 0 | 0 | 17 | 97.092 | 10527.183 | source 1 · morph 15 · forecast 1 |
| B1-pressure-fast-r4096-w32768 | 1 | 1 | 1 | 16.683 | 0 | 0 | 1 | 14.677 | 9025.683 | source 1 |
| F1-pressure-fast-r4096-w32768 | 1 | 1 | 1 | 16.683 | 0 | 0 | 1 | 14.677 | 9025.683 | source 1 |
| C1-pressure-fast-r4096-w32768 | 1 | 1 | 1 | 16.683 | 0 | 0 | 1 | 14.677 | 9025.683 | source 1 |
| B1-turn-slow-r4096-w32768 | 26 | 26 | 26 | 433.767 | 0 | 0 | 26 | 0.621 | 6022.683 | source 10 · resolution 9 · morph 7 |
| F1-turn-slow-r4096-w32768 | 25 | 25 | 25 | 417.083 | 0 | 0 | 25 | 1.500 | 6022.683 | source 10 · resolution 8 · morph 7 |
| C1-turn-slow-r4096-w32768 | 48 | 48 | 48 | 800.8 | 0 | 0 | 48 | 1.500 | 6022.683 | source 10 · resolution 8 · morph 7 · forecast 23 |
| B1-ridge-slow-r4096-w32768 | 38 | 123 | 41 | 684.017 | 1 | 3 | 38 | 0.000 | 10527.183 | source 11 · resolution 8 · morph 22 |
| F1-ridge-slow-r4096-w32768 | 37 | 48 | 45 | 750.75 | 1 | 8 | 37 | 0.000 | 10527.183 | source 10 · resolution 10 · morph 25 |
| C1-ridge-slow-r4096-w32768 | 48 | 48 | 48 | 800.8 | 0 | 0 | 48 | 0.000 | 10527.183 | source 10 · resolution 11 · morph 22 · forecast 5 |
| B1-pressure-slow-r4096-w32768 | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | 0.672 | 9025.683 | source 10 |
| F1-pressure-slow-r4096-w32768 | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | 0.672 | 9025.683 | source 10 |
| C1-pressure-slow-r4096-w32768 | 10 | 10 | 10 | 166.833 | 0 | 0 | 10 | 0.672 | 9025.683 | source 10 |
| B1-turn-disc-r4096-w32768-delay | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 34.196 | 6022.683 | source 3 · resolution 2 · morph 9 |
| F1-turn-disc-r4096-w32768-delay | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 35.799 | 6022.683 | source 3 · resolution 2 · morph 9 |
| C1-turn-disc-r4096-w32768-delay | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 35.799 | 6022.683 | source 3 · resolution 2 · morph 9 |
| B1-arc-disc-r4096-w32768-delay | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| F1-arc-disc-r4096-w32768-delay | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| C1-arc-disc-r4096-w32768-delay | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| B1-edge-disc-r4096-w32768-cap3000 | 21 | 241 | 41 | 684.017 | 1 | 20 | 21 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 |
| F1-edge-disc-r4096-w32768-cap3000 | 21 | 241 | 41 | 684.017 | 1 | 20 | 21 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 |
| C1-edge-disc-r4096-w32768-cap3000 | 22 | 241 | 42 | 700.7 | 1 | 20 | 22 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 · forecast 1 |
| B1-arc-disc-r4096-w32768-cap3000 | 24 | — | 284 | 4738.067 | 1 | 260 | 260 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 14 · budget 265 |
| F1-arc-disc-r4096-w32768-cap3000 | 24 | — | 284 | 4738.067 | 2 | 260 | 259 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 16 · budget 263 |
| C1-arc-disc-r4096-w32768-cap3000 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| B1-turn-disc-r4096-w32768-cap3000 | 14 | — | 336 | 5605.6 | 2 | 322 | 305 | 1.604 | 6022.683 | source 3 · resolution 2 · morph 9 · budget 322 |
| F1-turn-disc-r4096-w32768-cap3000 | 14 | — | 332 | 5538.867 | 2 | 318 | 305 | 1.604 | 6022.683 | source 3 · resolution 2 · morph 9 · budget 318 |
| C1-turn-disc-r4096-w32768-cap3000 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 24.728 | 6022.683 | source 3 · resolution 2 · morph 9 |
| B1-descent-disc-r4096-w32768-cap3000 | 20 | — | 2862 | 47747.7 | 5 | 2842 | 1596 | 88.586 | 50066.683 | source 14 · resolution 2 · morph 15 · budget 2831 |
| F1-descent-disc-r4096-w32768-cap3000 | 20 | — | 2862 | 47747.7 | 5 | 2842 | 1596 | 88.586 | 50066.683 | source 3 · resolution 2 · morph 15 · budget 2842 |
| C1-descent-disc-r4096-w32768-cap3000 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | 88.586 | 50066.683 | source 3 · resolution 2 · morph 15 |
| B1-walk-disc-r4096-w32768-cap3000 | — | — | 421 | 7023.683 | 0 | 0 | 421 | 3.170 | 7023.683 | source 3 · resolution 2 · morph 14 · budget 402 |
| F1-walk-disc-r4096-w32768-cap3000 | — | — | 421 | 7023.683 | 0 | 0 | 421 | 3.170 | 7023.683 | source 3 · resolution 2 · morph 14 · budget 402 |
| C1-walk-disc-r4096-w32768-cap3000 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 37.042 | 7023.683 | source 3 · resolution 2 · morph 16 |
| B1-swivel-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 19.948 | 9025.683 | source 3 |
| F1-swivel-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 19.948 | 9025.683 | source 3 |
| C1-swivel-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 19.948 | 9025.683 | source 3 |
| B1-breakwater-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 100.000 | 10026.683 | source 3 |
| F1-breakwater-disc-r4096-w32768 | 3 | 3 | 3 | 50.05 | 0 | 0 | 3 | 100.000 | 10026.683 | source 3 |
| C1-breakwater-disc-r4096-w32768 | 12 | 12 | 12 | 200.2 | 0 | 0 | 12 | 100.000 | 10026.683 | source 3 · forecast 9 |
| B1-relief-disc-r4096-w32768 | 14 | 146 | 104 | 1735.067 | 1 | 90 | 90 | 34.196 | 6022.683 | source 3 · resolution 2 · morph 9 · budget 90 |
| F1-relief-disc-r4096-w32768 | 14 | 146 | 104 | 1735.067 | 1 | 90 | 90 | 35.799 | 6022.683 | source 3 · resolution 2 · morph 9 · budget 90 |
| C1-relief-disc-r4096-w32768 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 35.799 | 6022.683 | source 3 · resolution 2 · morph 9 |
| B1-turn-disc-r4096-w32768-cap4500 | 14 | — | 264 | 4404.4 | 3 | 250 | 181 | 1.604 | 6022.683 | source 3 · resolution 2 · morph 9 · budget 250 |
| F1-turn-disc-r4096-w32768-cap4500 | 14 | — | 256 | 4270.933 | 4 | 242 | 103 | 35.799 | 6022.683 | source 3 · resolution 2 · morph 9 · budget 242 |
| C1-turn-disc-r4096-w32768-cap4500 | 14 | 14 | 14 | 233.567 | 0 | 0 | 14 | 35.799 | 6022.683 | source 3 · resolution 2 · morph 9 |
| B1-walk-disc-r4096-w32768-cap4500 | 21 | — | 416 | 6940.267 | 1 | 395 | 395 | 3.170 | 7023.683 | source 3 · resolution 2 · morph 16 · budget 395 |
| F1-walk-disc-r4096-w32768-cap4500 | 21 | — | 416 | 6940.267 | 1 | 395 | 395 | 3.170 | 7023.683 | source 3 · resolution 2 · morph 16 · budget 395 |
| C1-walk-disc-r4096-w32768-cap4500 | 21 | 21 | 21 | 350.35 | 0 | 0 | 21 | 69.173 | 7023.683 | source 3 · resolution 2 · morph 16 |
| B1-descent-disc-r4096-w32768-cap4500 | 20 | — | 936 | 15615.6 | 18 | 916 | 449 | 88.586 | 50066.683 | source 14 · resolution 2 · morph 15 · budget 905 |
| F1-descent-disc-r4096-w32768-cap4500 | 20 | — | 607 | 10126.783 | 6 | 587 | 404 | 88.586 | 50066.683 | source 3 · resolution 2 · morph 15 · budget 587 |
| C1-descent-disc-r4096-w32768-cap4500 | 20 | 20 | 20 | 333.667 | 0 | 0 | 20 | 88.586 | 50066.683 | source 3 · resolution 2 · morph 15 |
| B1-arc-disc-r4096-w32768-cap4500 | 23 | 317 | 24 | 400.4 | 1 | 1 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 · budget 1 |
| F1-arc-disc-r4096-w32768-cap4500 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| C1-arc-disc-r4096-w32768-cap4500 | 23 | 23 | 23 | 383.717 | 0 | 0 | 23 | 0.043 | 9025.683 | source 3 · resolution 2 · morph 18 |
| B1-edge-disc-r4096-w32768-cap4500 | 21 | 241 | 41 | 684.017 | 1 | 20 | 21 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 |
| F1-edge-disc-r4096-w32768-cap4500 | 21 | 241 | 41 | 684.017 | 1 | 20 | 21 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 |
| C1-edge-disc-r4096-w32768-cap4500 | 22 | 241 | 42 | 700.7 | 1 | 20 | 22 | 100.000 | 7374.033 | source 4 · resolution 4 · morph 33 · forecast 1 |
