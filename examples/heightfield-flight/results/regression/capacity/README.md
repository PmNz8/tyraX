# Draw-bank capacity on the flight map

The renderer submitted up to **271 patches** across 13,696 sampled views at 1× range, normal projection, seven levels and smooth morphing. The cap of 256 overflowed in ordinary views. The example uses **384 logical slots and up to 320 draw banks**. This gives the largest sampled view 49 more banks for nearby geometry and movement. A bank allocates on first use and retains its storage across frames. The bounded round-robin replacement, generation checks and pending-reader fences are the same in all three arms.

The first sweep sampled 64 locations on an 8 × 8 grid, four heights above the actual ground, four pitches and four headings. A second sweep sampled 75 locations around three demanding regions, four heights, four pitches and eight headings. The camera, frustum, terrain selection and draw ran on the emulated EE in every view. Row zero of each file repeats the 211-patch regression as a calibration. The sweeps sample part of the continuous camera space. [4,096 grid views](wide-scan.csv.gz) · [9,600 refinement views](refine-scan.csv.gz)

### Fixed working sets

Each capacity got the same ordered poses and 96 full game frames per pose. The last 24 are consecutive loop-entry intervals after 72 settling frames. The following times are EE milliseconds per frame, with parked whole-packet replay disabled in all three arms to isolate capacity. Each default view in this table had zero native preparations or morph updates when sampled.

| Drawn patches at 1× | 128 banks | 256 banks | 320 banks | Mean packs/frame at 256 → 320 |
|---:|---:|---:|---:|---:|
| 211 | 21.25 | 5.81 | 5.82 | 0 → 0 |
| 254 | 26.24 | 7.11 | 7.12 | 0 → 0 |
| 256 | 22.76 | 6.64 | 6.65 | 0 → 0 |
| 257 | 24.05 | 11.51 | 6.20 | 64.25 → 0 |
| 260 | 25.31 | 16.66 | 6.28 | 130 → 0 |
| 269 | 27.81 | 18.68 | 7.44 | 134.5 → 0 |
| 271 | 26.22 | 17.46 | 6.51 | 135.5 → 0 |

Different poses have different draw costs even with the same cap. Fractional pack counts are averages over a replacement cycle. Depending on the starting pool contents and traversal, overflowing a cap by one can evict many useful banks. The sweep's largest view used eye (885, 518.81915, 595) and look-at (884.27527, 519.25409, 594.46558). [Exact poses](fixed-views.json) · [Frame-by-frame counters](fixed-frames.csv) · [Summary](fixed-summary.csv)

### Cost at the bound

The same pose drew 327 patches at **1.25×** in a user-selectable range stress. At 320 banks it took 58.50 ms, with 327 pack writes, about 98 bank reassignments and 415 logical cache misses and native preparations per frame. The 384 logical slots also store parents for morphing. At 1.5× and 2×, 420 and 602 visible patches took 75.20 and 109.82 ms. The pool remains bounded in all cases. These expanded-range stress timings have a different workload from the default-quality results above.

The EE ABI uses 6,160 bytes per draw bank and four bytes per reserved pointer. At 211 resident banks, the 256-cap pool uses 1,300,784 bytes and the 320-cap pool uses 1,301,040 bytes. Fully occupied, the 128/256/320 pools use 788,992 / 1,577,984 / 1,972,480 bytes. The pointer table and this counter exclude logical tile bodies, allocator bookkeeping and renderer command caches. The whole-game experiment measures those effects separately. [RAM measurements](../ram/README.md)

### Reproduction

Prepare the ordinary C game with the camera fixture and target capacity. Apply the relevant test patch in that generated project. The grid and refinement patches change only the camera and record the full-frame submitted patch and triangle counts. The limits patch also steps the public range setting and records completed-frame activity after settling. The only differences between fixed-view capacities were the argument to `heightflight::load` and the resulting binary. Boot each rebuilt disc normally. The patches expose `scanData`/`scanDone` and `testTable`/`testDone` as ELF symbols. Read their fixed-size arrays through PINE when complete. The raw grid files store camera eye/look-at in game units. The fixed-frame CSV stores guest ticks (294,912 per millisecond), calls per frame and resident entries. [Grid patch](grid.patch) · [Refinement patch](refine.patch) · [Fixed-view patch](limits.patch) · [ELF, ISO and archive hashes](builds.json)
