# Stage 13 boundary qualification

**Outcome B. Keep the stage 12 DVD as the recommended playable release.** B13 restores geometric G95 on the original regression and all eight new boundary routes. The northwest corner repeatedly exceeds the 10 ms terrain budget at both travel speeds. The measured candidate and its reproducible DVD are available for comparison. [Decision](results/decision13.json) · [Stage 12 reference](../large-maps-12/RESULTS.md)

## What changed

The historical split allowance estimated 32 triangles for each of 81 potential roots and 112 per split. That leaves 40 splits in the near-edge zone of the 7,168-triangle budget, even for an unobstructed inward view. The allowance ramped to 192 near 480 m. This protected a real worst case in stage 2, which recorded 13,094 triangles at a corner with 144 uncapped splits. In A12 the guard still operated before the actual projected-triangle cap. It could leave the submission budget idle, omit the necessary child splits and remove their sources from optical demand. The entry gate considered this sparse plan ready. [Stage 2 measurements](../large-maps-2/README.md) · [Matched missing rays](results/ray-sources/A12/border-q_10_1_3.json)

B13 budgets projected triangles for the current cut. Below 64 m it scales the split allowance by the part of a 512 m local neighbourhood inside the finite world, with an 80-split floor. For steep views at 72 m or higher within 1,024 m of a boundary, it shifts the detail priority 40% toward the projected centre ray. An overflowing submission uses the exact prefix-cost index immediately. The world spans 32,768 m per side, LOD0 spacing is 2 m, the view radius is 4,096 m and M1 updates on every step. The game retains the stage 12 neighbour links, DMA drain and GS FINISH. [Production diff](results/runtime.diff)

| Offline strategy | Open poses at G95 | Optical selection evidence |
| --- | ---: | --- |
| A12 allowance | 301/600 | Persistent east-border failure |
| Remove allowance | 584/600 | Original border recovered. West first-dwell packing averaged 12.89 ms |
| Also remove the edge view-model fallback | 582/600 | Additional optical work without a screening advantage |
| Full centre-ray displacement on high views | 593/600 | Seven open poses still missed |
| Partial displacement and projected index | 600/600 | West full-run service averaged 8.04 ms |
| Finite footprint with floors 80, 112 and 136 | 600/600 each | West mean 7.09 ms at 80 and 7.61 ms at 112 |
| B13 with the 80 floor and index on first overflow | Same geometry | West mean 7.02 ms. Both held-out locations passed all 200 offline cases, minimum 99.439% |

The six open sites and two held-out sites were fixed before selection. North and northeast received no tuning. The host checks a fully supplied cut. The table below uses actually published cuts, actual DVD residency and an independent 48 × 48 ray lattice against the master. A scored update must have at least one reference hit and at least 95% correct hits. [Routes](routes.json) · [Holdouts](results/screen-holdout-11.json)

## DVD quality and work

| Route | Speed m/s | A12 passed/scored | B13 passed/scored | B13 empty | B13 worst hits | Full-scene mean A12 → B13 ms | B13 P95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Historical east | 20/40 | 462/951 | 943/943 | 0 | 1902/1912 | 4.992 → 7.309 | 9.514 |
| West | 40 | 2027/3301 | 3301/3301 | 0 | 1900/1916 | 5.245 → 7.021 | 9.257 |
| East | 40 | 2792/3304 | 3304/3304 | 0 | 2194/2202 | 4.973 → 6.572 | 8.895 |
| South | 40 | 1510/3194 | 3194/3194 | 111 | 2110/2119 | 4.577 → 6.286 | 8.439 |
| North (held out) | 20 | 3726/5530 | 5530/5530 | 0 | 1944/1950 | 5.245 → 6.835 | 9.411 |
| Southwest | 40 | 3114/3936 | 3936/3936 | 0 | 1902/1916 | 4.854 → 6.025 | 7.956 |
| Southeast | 40 | 2830/3913 | 3913/3913 | 24 | 1387/1393 | 5.166 → 6.552 | 8.693 |
| Northwest | 40 | 2929/3937 | 3937/3937 | 0 | 1726/1745 | 5.253 → 6.869 | 11.522 |
| Northeast (held out) | 40 | 3043/3937 | 3937/3937 | 0 | 1596/1604 | 4.674 → 5.863 | 8.063 |

The eight new B13 routes passed **31,052/31,052** scored updates, against 21,971/31,052 for the extended A12 control. There were 135 empty views. The final 256 visible updates on each route contained zero failures. The full-M1 criterion passed in 26,211 of the 31,052 scored updates on the eight routes. The geometric and full-phase series, raw numerators, denominators, panel windows and failure causes are recorded separately. The complete CSV includes peaks, optical transfers, VIF submissions, terrain bags, movement and missed presentations. [Per-route CSV](results/edges.csv) · [Per-update summaries](results/quality13)

At the exact last historical camera, A12 supplied 1,111/1,235 correct hits with 68 active nodes, 13 slots and 2,140 triangles. B13 supplied 1,234/1,235 with 172 nodes, 18 slots and 4,530 triangles. All eight original cameras passed with B13. Of the 124 missing final A12 hits, 92 had a suitable resident source and lacked the necessary published split, 31 were outside demand and one had a geometry/spacing mismatch. Across the original visible trace, independently missing source hits were split between never requested (9,305), previously requested but outside current demand (8,413), and reading (442). The oldest continuous need lasted 287 updates. Candidate optical requests on the original route rose from 15 to 18, issued bytes from 280,576 to 335,872 and mean VIF1 submissions from 10.20 to 15.65. B13 ended with an empty queue and no visible source misses there. [Same-camera cuts](results/matched13/B13/border-qf_10_1_3.json) · [A12 media](results/stream13/A12/border-q_10_1_3.json) · [B13 media](results/stream13/B13/border-qf_10_1_3.json)

The original cold view first presented the panel about 671 ms from main on both builds. A12/B13 first reported readiness on steps 29/28, first reached independent G95 on 238/43, revealed on 49/57 (1,489/1,622 ms) and accepted motion on 50/58. Service spent behind that panel totalled 213/442 ms. At the 500.5 ms deadline the first presentation was still pending. On the eight new routes B13 accepted every post-reveal movement command and the queue drained. A superseded optical request was discarded in the relocation test. [Entry work](results/entry-costs13.json) · [Relocation](results/stream13/B13/relocate_10_1_3.json)

Two 6,464 m round trips per speed and arm each caused 131 evictions. For B13 at 40 m/s, 65 distinct pages evicted before reversal were later read again. A supplementary normal-speed circuit from the historical east border evicted 51 pages and reinstalled eight local pages on the returning approach. Page `0xff03a` was evicted at step 3275, issued at 9444 and installed at 9445. This run scored 775/775 recorded visible cuts. Its entire final stationary window scored 256/256 after the rereads. There was one 16.68 ms contact-history hold on the first commanded step following preparation. The deliberately reduced-cap pressure test had the same 115 visible misses in each arm. The long driver records all scalars and samples travelling cuts. The eight principal boundary routes record every cut. [Local return](results/east-return13.json) · [Interior return](results/stream13/B13/long40-q1_10_1_3.json)

Across the eight routes, geometry passed 145/553 updates behind the panel (26.22%), 21,785/21,785 scored moving views and 9,267/9,267 scored stationary views after reveal. Their peaks were 192 active nodes, 7,168 triangles and 33 resident pages. The long journey reached the 51-slot limit. The schedule records 142 serial emulator launches including the first DVD input diagnostic.

## Time, memory and the scene

| Interior full scene | A12 mean per repetition, ms | B13 mean per repetition, ms | P95 A12 → B13, ms | Lost periods A12/B13 |
| --- | --- | --- | ---: | ---: |
| 20 m/s | 6.998, 7.023, 7.019 | 7.029, 7.044, 7.037 | 8.023 → 8.054 | 0/0 |
| 40 m/s | 7.679, 7.679, 7.666 | 7.682, 7.709, 7.705 | 8.647 → 8.674 | 0/0 |

B13 spent an additional 0.023/0.024 ms at 20/40 m/s on the short full-scene flights. Planning added approximately 5/9 µs, generation and morphing 12/14 µs and alignment 6/1 µs. The VSync wait shortened by about the service increase. The measured cost retains most of the previous 0.14–0.20 ms gain. Historical terrain-only means rose from 6.436 to 6.448 ms and from 7.087 to 7.107 ms. All six short full-scene pairs and the two terrain pairs per speed retained geometric G95. The additional route driver in A12r cost about 0.013 ms on the 40 m/s control. [Per-repetition and pooled timings](results/pooled13.json) · [Control driver comparison](results/extension13.json) · [Historical geometry](results/historical13.json)

All eight principal full-scene B13 runs stayed inside 1001/60 ms of service with zero lost presentation periods. Northwest terrain-only P95 reached **10.862 ms at 20 m/s and 11.167 ms at 40 m/s**. The four per-run counts over 10 ms were 822, 827 and 431, 428. Across paired repeats, 685 and 354 equal-pose updates exceeded 10 ms with alignment at most 0.25 ms in both passes. Near (62, 17) the 20 m/s repeats spent 7.925 ms packing 6,998 triangles, and total service reached 13.75/13.79 ms. This repeated workload determines the release decision. A separate reserve case observed 19.219 ms of nominal align wait. The dossier preserves incident neighbours, optical activity and control comparisons. [Repeated overruns](results/decision13.json) · [Incident inventory](results/incident-index.json)

| Matched minimal campaign | A12r | B13 | Ceiling |
| --- | ---: | ---: | ---: |
| Full EE process | 6,266,880 B | 6,275,072 B | 6,340,608 B |
| Terrain including shared reserve | 4,096,984 B | 4,126,437 B | 4,499,327 B |
| VRAM | 2,998,272 B | 2,998,272 B | 2,998,272 B |

B13's full-process peak was 5,377,868 B loaded + 766,132 B heap + 131,072 B reserved stack. On the same northwest test the increase was 77,824 B over the extended control. The maximum over all tested scenarios differed by 8,192 B, with the control peak occurring during relocation. B13 used a peak heap of 762,036 B with old and incoming data present on relocation. The terrain formula includes the established 1,710,638 B shared reserve once. The historical stage 12 release peaks were 6,262,784 B full and 4,085,412 B terrain. [Raw components](results/memory13.json)

Native EE witnesses compared 1,724,583 emitted triangles in 360 snapshots. The maximum vertex height difference was 0.0000610 m and the largest sampled seam was 0.0000305 m. The data checks compared 8,466,900 boundary samples and checked 121 addresses and 49 point heights against the finite master. The four fixed-world image-motion samples stayed below 0.396 pixel. Buildings had zero anchor travel and zero exposed points in 515,901 footprint samples. Northwest ground clearance for the flying dragon reached −0.571 m in both implementations. Both repeats on each arm found 38 updates with a vertex below terrain and nine with a vertex beyond the image at 5 m flight height. [Native qualification](results/qualification13.json) · [Paired actor evidence](results/dragon13.json) · [Sampler](results/sampler13.json)

![GS excerpts from the northwest approach, corner and return](results/nw-gs.png)

## Reproduction

The archived stage 12 report HEAD is `98df5f06e35c9e58ebf3876200d0f8d8c644b681` and its measured source is `b3f0181ef962ce29157ab0fb55e17ea60206bf5d`. The stage 13 candidate source is `96e22b72aecbd952e3b7125770e64ca72ea2e2e4`. Its policy is 10 with flags 799, entry 3 and neighbour links 2. [Source manifest](results/SOURCES.json) · [Restore instructions](RESUME.md)

| SHA-256 | Value |
| --- | --- |
| B13 minimal ELF | `cbeb618ac744f19c652922ac4836031a691588dbb36d57a3359bcb461899995a` |
| B13 timing ELF | `831d7a462d906d4f44fdf73b96f42327340d1814a9f4625852e988ac98500e59` |
| B13 DVD | `11a7748584692b219457e87f3b2a434dc50384b3570b7f87fef55d84c5eb707a` |
| Nominal PCSX2 profile | `28a11a48331ae8434bd8edbb5e1fe96f5a82ef07ad4d4b6391dd47d7aedc105b` |

The private kit rebuilt both ELFs and the 1,486,051,328-byte DVD byte-for-byte. The standalone disc booted with HostFS disabled and accepted 12 mapped keyboard edges through its normal pad path. Its logged path was 19.23 km, reaching (32667.38, 7503.10), holding for three telemetry samples and returning inland. A fresh diagnostic run on that disc passed the original regression in 943/943 visible updates. The suite used PCSX2. Physical PS2 timing and human analog input remain unmeasured. Three private GS movies retain selected lossless readbacks. [Rebuild and flight](results/replay13.json) · [Serial schedule](results/schedule13.json)
