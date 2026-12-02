# Heightfield draw-pool and frame-time regression

The flight example now keeps **384 logical tiles and up to 320 on-demand draw banks**. During movement it uses package caching. After eight consecutive draws with unchanged eye and LOD selection and no recent stream rewrite, it allows the existing renderer to replay complete terrain VIF packets. The change is confined to the terrain example. The shared renderer's executable implementation, packet-version checks and VIF/GS synchronization are unchanged.

### 1. Captured DS4 camera

| Ordinary disc, three independent cold boots each | EE ms/frame | Generated frames/s |
|---|---:|---:|
| Historical first revision H | 3.5410 | 282.40 |
| Reproduced local DS4, 128 banks | 21.2816 | 46.99 |
| Same DS4, 256 banks | 5.8144 | 171.99 |
| Same DS4, 320 banks, package-only | 5.8133 | 172.02 |
| Final DS4, 320 banks and stable replay | **3.6161** | **276.54** |

The final camera matched all six eye/look-at float words, every RGB pixel at 640 × 480, all 24,832 triangles, the seven per-level counts and the topology signature. All 64 completed diagnostic frames reported zero native preparations, morph updates, pack writes, bank recycles and pool fences, with 211 banks resident. C128 repacked all 211 patches and fenced twice per frame. The timing discs have the normal HUD and no measurement hooks. The camera report separates guest and host time and documents exact revisions, local DS4 changes, toolchain and resource hashes. [Camera fixture and raw results](camera/README.md) · [Final completed frames](camera/C320-fix-completed.csv)

### 2. Capacity and continuous motion

The 13,696 default-quality views sampled on the actual map reached 271 patches. At that pose, the 256 cap averaged 135.5 reassignments per frame and 17.46 ms. The 320 cap needed zero reassignments, taking 6.51 ms with package-only caching and 4.41 ms with the final replay policy. At a manually increased 1.25× range, 327 drawn patches and their parents overflowed both caches and the package-only 320 arm took 58.50 ms. This defines a measured limit, not a whole-map guarantee. [Coverage, fixed views and capacity stress](capacity/README.md)

The complete generated DS4 game matched the same camera and geometry at each step of both historical laps. In the final build, second-lap P95/P99/max were 8.50/10.62/12.73 ms at 30 Hz and 8.09/9.89/11.17 ms at 60 Hz. Both laps preserved the 3 ms reserve at both rates. The first map-render frame at 60 Hz took 20.72 ms and missed the nominal budget. The old route harness remains a separate comparison against its original timing definition. [Ordinary optical gameplay](optical-route/README.md) · [Historical route harness](routes/ROUTE_CAPACITY_REPORT.md) · [Historical per-lap budgets](routes/period-budgets.csv)

### 3. RAM of the generated game

The separate RAM run on the generated public flight example, with the same HUD configuration across capacities, measured a **25.565 MiB** peak on the 30 Hz route with on-demand allocation and **25.371 MiB** at 60 Hz, reaching 313 and 306 allocated banks. Materializing all 320 in a separate capacity stress yielded **25.606 / 25.453 MiB**. The baseline 128 build reached 23.195 / 23.211 MiB. The figures include the executable and live allocator use sampled by the census. Stack high-water, IOP, GS and the host are outside this metric. Newlib arena high-water and individual cache counters are reported separately. At 30 Hz the final on-demand route cost about **2.37 MiB** more whole-game RAM than C128. [Definitions, instrumentation size and raw phase records](ram/README.md)

### 4. Cost remaining after repacking stops

The 2.2734 ms difference between H and C256 was reproducible. Complete VIF packet reuse on the same C256 recovered 2.2012 ms in the ordinary A/B. The end-of-frame HUD-chain submission is where the renderer flushes pending terrain commands. This stage fell from 3.705 to 1.505 ms. The preceding job's VIF wait, GS completion and flip totaled 0.0083 ms either way, with exactly one sealed and one presented job per frame. The final eight-frame policy recovered 2.1983 ms, **96.7% of the post-pool gap**. [Disjoint phases, single-variable controls and job sequences](attribution/README.md)

The remaining **0.0751 ms** separates experimentally into 0.0034 ms for the engine revision, 0.0568 ms for the current public terrain on the same game shell, 0.0100 ms for the local DS4 terrain additions and 0.0049 ms for the DS4 shell. Steady low-flight preparation and morphing stayed at 0.165 / 1.172 ms per frame in the final build. One measured trade-off is a sudden relocation out of a warm parked view, which took 17.07 ms versus 12.98 ms with package-only C320. Continuous low flight took 11.56 ms in either configuration. The forced-reuse image at 192/16 and the 51- and 49-pixel edge checks passed. The mixed-scene test showed the ordinary box with unchanged terrain geometry, and the frozen PR #3 control drew its original 4,572 triangles. [Forced reuse](attribution/forced-192-16.csv) · [Right-edge coverage](coverage/README.md)

The clean public example and the playable local DS4 project were also built and booted as ordinary optical discs with the final source and no test recorder. The original DS4 source, manifest, ELF and ISO matched their pre-test hashes after validation. All timing, image and memory measurements here are from PCSX2 2.8.2 Software. Physical PS2 timing remains unmeasured. [Ordinary disc SHA-256 and boot counts](production-boots.json)
