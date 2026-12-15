# Lark 23b · Full-game results

**Keep A as the development default.** H remains playable and selectable with `--variant H`. The estimated gain was 6.08 µs per step (0.063%). Average headroom grew from 7.0315 to 7.0376 ms. H had the better maximum and avoided a missed period on the descent, but the sign of the mean changed across routes and across repeats of the same prefix. There is no reliable extra budget to spend. No physical PS2 was tested.

## Full frame, same game

PCSX2 2.8.2, nominal EE, no cycle skip, normal CDVD, Vulkan at 448 × 448, profile flags `vuThread=true` and `vu1Instant=true`, unrestricted host pacing, one shared 23a disc. [Settings](results/settings.json) · [Code](campaign23b.py)

Count ticks at 294,912/ms cover the control update through return from `endFrame()`. The timed service subtracts only `graph_wait_vsync`. Each active sample has one such call. After-flip logging is outside service but still affects the measured flip interval. Late means service over 1001/60 ms. Lost is the sum of excess rounded presentation periods per flip. Startup, panel, image readbacks, ground controls, corner regression and repeat are excluded. Both links share an instrumented game object. The regular DVD has no wrappers.

Each cell gives A → H (H − A), in ms. Totals pool the active steps. Differences use values before display rounding.

| Route | n | Mean | P95 | P99 | Peak | Late / lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| town | 1291 | 8.929→8.910 (-0.019) | 10.527→10.516 (-0.011) | 11.131→11.110 (-0.021) | 11.732→11.907 (+0.175) | 0/0→0/0 |
| low-bend | 3964 | 9.410→9.400 (-0.010) | 10.749→10.756 (+0.007) | 11.239→11.287 (+0.048) | 14.428→14.423 (-0.005) | 0/0→0/0 |
| sweep | 1248 | 8.429→8.407 (-0.022) | 10.326→10.355 (+0.029) | 10.699→10.727 (+0.028) | 13.735→14.035 (+0.300) | 0/0→0/0 |
| wallwood | 785 | 11.889→11.912 (+0.023) | 14.184→14.218 (+0.034) | 14.626→14.739 (+0.113) | 15.151→15.357 (+0.207) | 0/0→0/0 |
| spokes | 799 | 11.594→11.596 (+0.003) | 13.918→13.881 (-0.036) | 14.342→14.318 (-0.025) | 15.335→15.293 (-0.042) | 0/0→0/0 |
| ridge | 1537 | 9.723→9.731 (+0.008) | 12.366→12.349 (-0.017) | 12.953→12.974 (+0.021) | 16.899→16.441 (-0.459) | 1/1→0/0 |
| **All** | 9624 | 9.652→9.646 (-0.006) | 13.203→13.188 (-0.014) | 14.015→14.066 (+0.051) | 16.899→16.441 (-0.459) | 1/1→0/0 |

[Full precision](results/frames.csv) · [Individual maxima and missed periods](results/events.csv) · [Contiguous windows](results/windows.csv)

`town` includes two successful hunts. `low-bend` covers 2.62 km through vegetation and houses at 5–7 m. `sweep` orbits to 135° and exercises both clipping paths. `wallwood` and `spokes` are the earlier heavy rotations and recorded no clip requests. `ridge` descends from 256 m to 2 m. H was faster on 4,836 steps, slower on 4,522 and tied on 266. Only 40 of 77 complete 120-step windows favored H. Adjacent steps are correlated.

## Where the time went

Mean times in ms. VSync is already inside `endFrame()`. Drain and alignment here are the final VIF1 drain and 3D fence. The earlier vegetation and rock submission includes drawing, deferred flush, an internal drain and its own alignment. The trace cannot separate those internal costs or measure VU1 execution alone.

| Route | endFrame | VSync | endFrame less VSync | VIF1 drain | align3D | Flora submission |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| town | 7.6766→7.6960 | 7.6643→7.6837 | 0.0123→0.0123 | 0.0129→0.0129 | 0.1326→0.1208 | 0.1182→0.1104 |
| low-bend | 7.1962→7.2061 | 7.1845→7.1944 | 0.0116→0.0116 | 0.0091→0.0091 | 0.1244→0.1207 | 0.2748→0.2685 |
| sweep | 8.1813→8.2030 | 8.1689→8.1906 | 0.0124→0.0124 | 0.0134→0.0134 | 0.1346→0.1193 | 0.1165→0.1100 |
| wallwood | 4.6825→4.6599 | 4.6712→4.6486 | 0.0114→0.0113 | 0.0086→0.0086 | 0.1288→0.1514 | 0.0509→0.0509 |
| spokes | 4.9777→4.9748 | 4.9659→4.9630 | 0.0118→0.0118 | 0.0085→0.0085 | 0.1470→0.1497 | 0.0429→0.0429 |
| ridge | 6.8936→6.8744 | 6.8816→6.8625 | 0.0120→0.0120 | 0.0086→0.0086 | 0.1260→0.1343 | 0.0714→0.0714 |
| **All** | 6.9508→6.9552 | 6.9390→6.9433 | 0.0119→0.0119 | 0.0100→0.0100 | 0.1293→0.1276 | 0.1632→0.1588 |

The final graphics waits fell from 0.13934 to 0.13764 ms. In 4,431 of the 5,157 paired steps with shorter waits, the complete frame also got faster. The vegetation path saved 0.00444 ms on average. In `wallwood` the final fence grew by 0.02256 ms, nearly the entire route slowdown. The 4,921 steps with clip requests gained 0.00761 ms on average. Only 27 steps included untextured clips. That small subset slowed by 0.10241 ms and does not isolate a program's cost.

[Phase means, P95, P99 and peaks](results/phases.csv) · [Paired subsets](results/effects.csv)

At command 1257 on `ridge`, A took 16.899 ms and lost a period. H finished in 16.441 ms. Both submitted 6,113 terrain triangles, 277 cull and two clip requests, with no DVD read or install. The vegetation and rock path fell from 7.715 to 7.228 ms even as the final fence rose from 0.119 to 0.147 ms. In the **single** short repeat it was 16.727 against 16.389 ms, again with a loss on A only. Both runs were ordered A then H. Over the same 1,296-command prefix the mean delta switched from +0.00759 to −0.00952 ms. The local win repeated, the overall gain did not. [Prefix](results/prefix.csv)

## Budgets and regression

- The separate ground controls exceeded the 10 ms target on 946/4,369 steps for A and 937/4,369 for H. P99 was 12.120 → 12.102 ms. A peaked at 15.112 ms. H reached 25.409 ms at `sweep-ground` command 197 and lost one period. The final fence alone took 20.080 ms. There was no clip request, read or install. The cause remains unresolved. The spike stays in the ground results.
- Every compared step matched for terrain, request counts, vertex totals and the order signature, VIF sequence deltas, LODs, camera, flight, gameplay, page activity and sound event counters. The six full flights covered 60,077,769 terrain triangles and 285,030 VIF submissions per arm. The QBuffer hook groups cull and clip requests by texture presence. Individual VU dispatches are outside the scope of these CPU request counters. There were 152 page reads, 132 installs, 28 evictions and zero invalid or blocked steps. The fixed corner advanced 78.66 m in 160 steps without a hold. [Checks](results/checks.csv) · [Scene totals](results/scene.csv)
- All 48 paired 448 × 448 RGBA readbacks matched byte for byte, including the 24-pixel rim. 29 sampled commands flagged the near plane. Forest command 377 recorded both clip types. The sampled village, forest and descent views showed matching fog, texture detail, triangle coverage and material transitions. No claim is made for unsampled frames. [Readbacks](results/images.csv)
- Both arms kept the 7,168-triangle terrain limit, 51 page slots and the same LOD, visibility, morphing and resident classes. The retail `game.o` matched 23a byte for byte. EE load grew from 9,051,084 to 9,051,340 B (+256 B after section alignment), with identical BSS of 4,765,244 B. Including the established heap allowance of 782,324 B and 131,072 B stack gives 9,964,480 → 9,964,736 B. Measured full-flight heap peaks were 742,388 → 742,132 B. Peak GS allocation stayed at 3,281,920 B.
- The four aligned VU1 lengths changed from 226/306/374/406 to 232/304/404/412 pairs for cullC/cullTC/clipC/clipTC. All other 11 program images matched. The resident total including both billboards (96 + 110) rose from 1,918 to 1,958 (+320 B). DrawFinish occupies [2042, 2048), leaving 84 free pairs. The runtime confirmed all 12 destinations including aliases. Full C would exceed this layout. [A layout](results/test-A-vu1.csv) · [H layout](results/test-H-vu1.csv) · [Retail ELF offsets](results/dvd-H-vu1.csv) · [Retail footprint](results/dvd-H-elf.json)

## Direct H DVD check

One fresh retail build booted `cdrom0:\TYRAX.ELF;1` with [HostFS off](results/dvd-settings.json), no ELF override and normal pacing. The 3,019 steps in complete retail log windows showed zero late or lost periods, 27 reads, 25 installs, two stale cancellations and zero invalid pages. The retail timer ends **before** `endFrame()` and peaked at 16.603 ms. The flight reached nine modes, 256 m, 39.99 m/s and two landings. The last audio report at step 3000 had 1,978 RPC submissions and zero busy replies, errors or drops. The internal stereo recording lasted 51.168 s at 48 kHz and measured −21.9 LUFS integrated. The output backend was silent. Physical audio output and console timing remain unverified. [Disc telemetry](results/disc.csv)
