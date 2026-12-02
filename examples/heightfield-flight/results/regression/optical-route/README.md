# Generated DS4 game on the two-lap route

These six discs run the normal generated DS4 loop, its input logic, both HUDs and the production renderer on the earlier 36-second flight path. Each disc boots independently. A test-only camera override before `beginFrame` sets the pose from the simulation step. A compact guest table records every completed loop-entry interval and its previous submission. The original standalone historical harness runs the same trajectory and has a different timing boundary and workload. [Historical harness results](../routes/ROUTE_CAPACITY_REPORT.md)

All three configurations matched eye/look-at hashes, per-level draw-count hashes, patch totals and triangles on every one of the 2,280 / 4,560 frames. Every second gameplay pose at 60 Hz matched its 30 Hz counterpart. The tests use four seconds of stationary prewarm and two 36-second laps at the specified simulation rate. The game loop runs without frame pacing and the caches persist between laps. [All completed frames](completed.csv.gz)

| Second lap | Mean | P95 | P99 | Max |
|---|---:|---:|---:|---:|
| 128, 30 Hz | 5.140 | 8.939 | 11.511 | 14.134 |
| 256, 30 Hz | 5.071 | 8.557 | 10.557 | 13.328 |
| Final 320, 30 Hz | 5.068 | 8.504 | 10.616 | 12.732 |
| 128, 60 Hz | 4.925 | 8.340 | 10.404 | 12.734 |
| 256, 60 Hz | 4.867 | 7.979 | 9.751 | 11.022 |
| Final 320, 60 Hz | 4.864 | 8.085 | 9.893 | 11.171 |

Times are EE milliseconds. Neither lap in the final build exceeded the full period or the budget with 3 ms reserved at either rate. The first map-render frame took 20.60 / 20.72 ms at 30 / 60 Hz. That first 60 Hz frame exceeds both of its budgets. The per-phase CSV separates map entry, the rest of the prewarm and both laps for all arms, with exact budget counts and mean rebuild, morph, recycle and wait activity. Quantiles use linear interpolation. [Periods, budgets and operation counts](periods.csv)

Apply the test patch to the corresponding camera project. For 30 Hz change the `targetHz` constant to 30 and the row count from 4560 to 2280. Build and cold-boot the ISO as for the stationary fixture. The 320 arm includes the final parked replay policy. At completion `flightDone` is the row count and `flightTable` contains 13 words per row in the raw CSV column order after capacity/rate. The pose hash uses the six EE FP32 words, the LOD hash the seven draw counts, both in order with the same multiply/XOR recurrence as the stationary fixture. [Test patch](route-60.patch) · [Disc hashes](builds.json)
