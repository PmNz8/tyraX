# H2 stage 18 · Vegetation, scree and high ridges

This standalone experiment adds a deterministic landscape to the optical H2 prototype. The parent is [draft #25](https://github.com/PmNz8/tyraX/pull/25) at `bf9b09c2ed2fcbed56e925ab05ebc314f859456d`. Its GitHub head and branch both matched that commit before work began. The working game starts from the generated **PLAY-Q** units (queue change `2c40729f`). Timed and image comparisons use the existing C17c observers (`445da66f`). They have no ordinary controller log to defer. Do not mix the controllers with the service traces.

## Qualified game and measurements

The [measurement record](RESULTS.md) covers the final Rush game, its queued controller, timing distributions, screen comparisons and outstanding risks. In PCSX2 the paired representative mean increased by 0.932 ms, with six lost periods in each version. The heaviest paired turns reached 15.143 ms at P99 in Rush. The qualified game retains short mesh distances for plants and rocks. The additional projection and clipping experiments in the record were diagnostic builds only.

Run `python -I -S -B verify18.py` from this directory to check the published numbers against their inputs. Optional local checks are described [below](#compare-a-recovered-screen-capture). The independent rebuild matched the game disc and all 32 executable entries. Physical PS2 performance remains untested. Earlier attempts below are kept for comparison.

## Design brief recorded before screening

Keep the 448-square progressive view, original aspect correction, fog, 60 degree FOV, 4,096 m horizon, 2 m finest grid, 7,168-triangle terrain limit, 51 slots, 192 nodes, per-frame M1, settlement visibility, dragon and presentation fences. No terrain slots for decoration, no second optical queue and no per-frame world generation.

The reference PLAY-Q process uses 7,569,408 bytes including the heap bound and stack. Its GS high water is 2,886,656 bytes. The base terrain limit stays at 4,499,327 bytes. Keep the existing terrain and colour ledger and debit extensions separately.

| Growth allowance over parent | Reason |
| --- | --- |
| 3 MiB EE | Roughly one MiB for optical payloads and local queries, one for geometry, buffers and transitions and one for texture data, code and slack. Leaves over 9.7 MiB to the 20 MiB net goal. |
| 448 KiB GS | Indexed cutouts and a second sheet for silhouettes and rock surfaces. Leaves over 800 KiB for other content. No framebuffer change. |
| 96 MiB disc | A small number of extra sectors on selected levels, with no extra seek or reads for objects. |
| +1.6 ms mean and +2.6 ms P99 | Matched representative full views at both speeds, settlements and normal biome tours. Starting at the historical 6.98 / 10.34 ms, this would still leave about 3.7 ms at P99. Also report full populations, stressful views, losses, peaks, the actual disc path and time spent in the projector. A repeatable new missed presentation in realistic play is a problem even within these service targets. |

Screen at matched poses first. Compare real supplied meshes with different distant representations, including fixed crossed captures and view-facing coverage. Test clumps and actual screen contribution at different ranges. Keep both rejected trials and underperforming camera angles. Select by continuity, quality, time and memory together. Only the chosen solution enters full qualification.

## Prior art and input contract

- The editor's [runtime graph](../../../docs/procedural-runtime.md) supports terrain masks and procedural choices but not these sampled pre-lighting colours. Its reported graph workspace scales with generated points. H2 already has a stable world lattice and authoritative optical heights.
- [Deep forest](../../../examples/deep-forest/README.md) shares meshes and groups by spatial cell. Its 210-unit far limit and 7,000 rows over 560 × 560 units make the direct world-wide table unsuitable here. A 36-byte row at that density would take over 800 MiB before mesh storage. The fixed crossed planes are a useful control.
- The [impostor path](../../../docs/impostors.md) offers azimuth capture, binary cutouts and colour padding. A billboard per distant stem would still generate far too many submissions. We can retain the technique in a small set of bounded streams.
- The private owner library supplies 31 vegetation shapes, 19 rock shapes and six summits with two finishes. Their GLBs are Y-up and the source palettes are linear. The package READMEs credit the lighter vegetation and its source atlas to the owner's Drakan-derived collection. Use the user's files locally. The repository holds recipes and numerical evidence only.
- Stage 17 assigns a dominant material class at 16 m intervals on the first three levels. Its class zero combines dark and pale grass. Read the unlit RGBA-like albedo records at 2 m (fourth byte is the class), relief and deterministic regional fields for habitat. The lighting field affects exposure separately. Exclude foundations, lanes and footpaths. Keep these decisions independent of fog, camera, cut, slot order and time.

Set the environment with `environment18.ps1`. Parent points to the existing clean stage 17 folder with `base`, `dane`, `final` and `playq`. Area is a separate private folder. Models is the root containing the supplied vegetation, rock and summit packages. The sibling stage 17 source and recovered runtime are read-only.

## Offline prototype

With the environment loaded, run the three steps in this directory with the pinned Python. The empty output folders are relative to the private data directory.

```powershell
py -3.14 -S -B author18.py world
py -3.14 -S -B flora18.py atlas 512
py -3.14 -S -B summit18.py world atlas
```

The first generator reproduces the same 8 m records on two complete runs. `seed18.hpp` defines the world key and layout. Records keep the root sampled at the finest triangle and nearest 1/64 m, model, exposure, size, habitat and protection. Where loaded, a future fauna query needs only the e2 record at floor(x/8), floor(z/8). Bits 28–30 distinguish meadow, glade, wood, highland, ochre, talus, snow and settled land. A surrounding window is preferable for forest edges. If absent, defer the query or resolve from author data. Missing residency and an empty model are not habitat types.

The initial prototype kept the height and lighting streams intact. Later trials darken some colour indices while preserving heights, anchors and material classes. Within existing padding e0 carries four-bit ground cover per 4 m cell. On e2 and e4–6, a 16 KiB extension carries 64² stems or summaries of the actual crowns and outcrops at 32, 64 and 128 m. Bounds and an independent checksum fit before the terrain checksum. The transfer grows from 9 to 17 sectors only there. E1 and e3 keep the 9-sector record size. This costs 72,613,888 bytes without scheduling a separate object read. Test the increased transfer time in play.

The art pass reads the 30 selected models in three mesh resolutions from GLB, preserving authored UVs and the near indexed atlas. Each cutout is a depth-tested re-projection of its textured mesh. The second indexed sheet also holds stone and summit textures, groups of different populations, and three generated herb clumps. The summit pass considers local maxima with real relief, rejects protected areas and sinks the base rings of all three levels below their support samples. The exported recipe records source fingerprints. The originals are never modified.

## Matched optical screen

In the pinned environment the initial names are `draft2` and `atlas1`.

```powershell
py -3.14 -S -B build18.py B01 dvd:B01:opt1 A01:light17:1 Ref01:light17:0
py -3.14 -S -B run18.py original:Ref01:oak-n370_10_1_3 opt1:A01:oak-n370_10_1_3 opt1:B01:oak-n370_10_1_3
py -3.14 -S -B measure18.py Ref01 A01 B01
```

Replace oak by crowns or open. For GS readback use the separate label suffix `-n235_10_1_3_75`. All three observers take the first 150 frames for entry and a stationary hold. The next 220 timed samples have no image readback. A01 keeps meshes longer then crosses two captures. B01 shortens the spatial zone and expands a single vertical facing quad. Both use the same generator, camouflaged by neither changes to the terrain nor changes to the controller. No VIF stream can change or be released before both original fences. The optical record is checked before its owner changes. Cold-start waits are reported separately.

| Service mean in motion, ms | C17c observer + cameras | A01 | B01 |
| --- | ---: | ---: | ---: |
| Oak grove, walking | 6.553 | 14.559 | 11.269 |
| Aerial crowns | 7.207 | 11.930 | 10.610 |
| Settlement departure | 8.382 | 11.339 | 10.542 |

A01 also reported 44 overflow events across 28 of the 220 oak steps beyond the hold. B01 reported none. The fixed crosses improve some high angles but amplify geometry and overdraw. Both have rows of distant crowns and groups floating on steep terrain. The B01 live oak workload spends 3.49 ms just gathering and emitting the scene streams. Screen-space emission, spatial reuse, coverage and contact deserve separate trials. The standard Tyra particle billboard expands one center in VU1 but samples the full texture. The required per-instance atlas rectangles are not supported by that program.

### Direct submission, locality and coverage

Mode 3 projects a rectangle from the live projection, uses the parent's reversed depth and fog and sends an atlas UV pair, colour and two XYZF vertices through the GIF. A separate Path 3 FINISH accounts for its tail. This avoids expanding six positions, colours and STs for distant coverage. Mode 4 caches 384 recently decoded blocks. Lookup compares the full key and part before reuse. No handle pins terrain and a miss decodes exactly the same recipe. Reuse produced identical RGBA for all twelve readbacks and the same motion signatures in all 660 moving frames of the three short comparisons. Prepared frames in the initial hold can issue and retire IO on different frames.

| Mean service in motion, ms | C01 · mode 3 | D01 · mode 4 | Dlow 1,200 m | Dmax 4,096 m |
| --- | ---: | ---: | ---: | ---: |
| Oak | 10.430 | 9.841 | — | — |
| Crowns | 9.636 | 9.012 | 8.777 | 9.328 |
| Open | 9.909 | 9.502 | 9.161 | 10.389 |

Use `C01:light17:3:draft2:atlas1:STONE=7200` or change the experiment label and mode. Append `:FAR_R=1200` or `:FAR_R=4096:PEAK_R=4096` for the range screen. Recreate draft2 and atlas1 with the recipes at 31e911e7. Dmax projects real extra coverage but also emphasizes the initial floating walls.

Mode 5 uses draft3 and atlas2 with compact rocky outcrops, irregular group positions, narrower lower trunks and a foreground cutaway. Instead of the initial centroid height, stand anchors sample the local surface. The optional darkening in the new authoring pass uses only existing palette entries at the same sample on every level, with the original height, light, horizon anchors and material classes. It attenuates elongated crown shadows where the mountain already blocks the southern sun. Use `E01:light17:5:draft3:atlas2:STONE=7200 dvd:E01:opt3`. Its opaque silhouettes are much less regular, but translucent foreground meshes still write depth before distant cards and can punch holes through the forest. Do not select E01.

### Foreground and change of scale

Mode 6 writes the distant field before spatial leaves. Ordinary foreground geometry precedes the camera cutaway and faded foreground is sorted back to front within each stream. A raw mesh and tint span can be reused only at an identical offset with all fields equal to the preceding owner. F01 (mode 6 with the E01 data) measured 9.357 ms under oaks, with no background holes in either failed E01 pose. F02 cut the spatial radius to 18 m and the individual radius to 127 m. It reached 8.621 ms but exposed the sharp belt dividing near and far trees in flight.

Mode 7 caches sprite inputs and overlaps irregular transition bands keyed to a common parent. Build `G02:light17:7:draft3:atlas2:STONE=7200:TREE=21:MID=13:HIGH=7:UNDER=15:EDGE_R=149:MED_R=450:HIGH_R=1020:FAR_R=1840:ALPHA=29` and `Ref02:light17:0`. Use opt3 vs original. Movement-only means in the short turn screen were 11.343 vs 9.432 ms (marketspin), 10.178 vs 9.150 (downspin), 9.050 vs 7.588 (firtwist), 9.941 vs 7.942 (oak40). Preserve a 6.59 ms supplemental submission in a single fir-turn frame and a missed presentation on the market control. Comparisons with earlier routes named shadow and valley use the suffix 17 for those legacy camera IDs.

`audit18.py draft3 atlas2` independently decodes all 87,376 optical records and compares 369,163,600 height occurrences, shared tints, anchors, detail classes and checksums to the master and the parent. The worst stored site error was 0.007874 m. No large model envelope intersects a foundation or lane. One conservative herb envelope reached 0.0761 m across a path margin. This check is against world data. It does not establish contact with the moving, capped terrain.

### Projection and high angles

The vector trial reserves VF20 through VF31 for projecting catalogue sprites, independently of VU1 work. The reciprocal transition factors are built outside of the frame loop. Compare V01 and Vno with identical mode 8 settings and VECTOR=1 or 0. With 150 update lead-in, 220 moving updates and no image readback, costs fell from 8.843 to 8.533 ms at oak, 8.790 to 8.407 over the canopy and 9.339 to 9.125 near town. In twelve real readbacks at most 120 pixels differed in one comparison, five by more than eight intensity units.

Oblique views exposed trees collapsing into lines. Mode 9 adds mirrored overhead captures on the same atlas. A trial also spaces out talus more and clears even the conservative grass margin at paths. T01 uses light17:9:draft5:atlas3:STONE=7200:TREE=21:MID=13:HIGH=7:UNDER=15:EDGE_R=149:MED_R=450:HIGH_R=1020:FAR_R=1840:ALPHA=29. Regenerate world and captures, including summit18.py draft5 atlas3. The audit now also emits the vertex tint index for comparisons with live packets. For draft5, all 369,163,600 occurrences passed and there were no foundation or lane intrusions. The 16,777,216 records include 3,819,436 tree sites, 212,263 large outcrops and 7,895,947 occupied sites in total. The finer layer contains 33,957,132 tufts and stones.

T01 measured 8.575, 8.747 and 9.105 ms in the same three motion screens. Including the visible stationary hold gives 8.364, 8.234 and 8.790 ms. In the G02 turn tests, the new means are 11.099, 10.281, 8.834 and 9.583 ms. The raw downspin frame at k=240 shows the difference in the bottom third. Keep capture runs separate from costs. No batch overflow in these turns. The extra fir-turn submission still reached 7.368 ms. No claim of hardware timing. The separate post-cap observer uses the parent's independent ray reconstruction with an exact check of optical bytes by key level. Later sections cover motion, range, contact and final verification.

### Range and overhead

The additional fixed cameras came from an offline survey of slopes in 19,200 view cones plus building and ridge views. Run light17 mode 9 with the T01 settings, FAR_R=4096, PEAK_R=4096 and RANGES=2 (full) vs RANGES=1 (withhold one contribution), both on the same DVD. Use emerald, deep, beyond, gorge, horns, rift, east, spine, ridge, far1100, far1300, far1500, far1750 with suffix -n228_10_1_3_1004. The parent records a real GS image every fourth update. Run ranges18.py with both arm names and all labels. A first diagnostic suppressed village.send without matching its release. The immutability assertion fired in far1100. Repeated all thirteen probes with the corrected diagnostic. The release guard is unchanged in the game. A pre-ablation frame has to be bit-identical in RGB and controls, camera, cut and old scene must still match during the ablation.

In emerald, removing forest groups at 600–1000 / 1000–1500 / 1500–1850 / 1850–2400 / 2400–3000 / 3000–4096 m changed 7,973 / 5,394 / 1,963 / 2,371 / 2,449 / 3,910 pixels by at least 8 units in one channel. In far1300 the 1–1.5 km forest band changed 1,729 pixels, rocks 190 and buildings at all visible ranges 287. In east the same forest band changed only four, the rocks 381. In rift, distant peaks at 2.4–3 km contributed 97. Some silhouettes almost disappear behind the terrain. The outermost woods read as thin strips, with few recognizable stems. Do not equate any changed pixel with recognition or a submitted group count with individual objects.

On the same atlas and programme, extending 1840 to 4096 (peaks 3350 to 4096) cost 6.790 → 7.324 ms in surge, 8.516 → 9.051 under oaks, 8.753 → 9.035 over crowns, 11.123 → 11.618 in marketspin, 9.115 → 9.624 in open and 9.616 → 10.131 in oak40. The profiled far layer alone took 0.43–0.77 ms. A 256² near sheet saved 196,608 bytes on each processor but lost pine detail and did not speed up the short screens. Disabling filtered alpha blending removed light outlines at a cost in transition quality. A layered tree strip (flora18.py atlas5 512 layered) adds a shorter front row and more varied crowns without increasing texture memory.

Mode 10 checks the validated page height interval before expanding herbs, clips projected block bounds more tightly, extends cutaway to non-colliding summits, fades distant rubble sooner and orders pages by level and full world key. The 3120 m trial (Maple, ALPHA=39, PEAK_R=4096) reached 6.907 / 8.731 / 8.582 / 11.214 / 9.263 / 9.809 ms respectively. The icewalk flight no longer shows a full-screen occluding wall inside the summit. Extended logs separate GIF sprites and vertex counts by stream. The separate verifyLight binary saves decoration anchors on the same updates as actual XYZ packets. roots18.py checks these against the world keys and independently intersects the exact output triangles. In the first 18 visible snapshots individual oak meshes hit the surface to within 8 mm where covered. The coarse surface can sit tens of metres below the distant representative on ridges. Investigate static placement before accepting these views. No performance numbers are taken from the validation binary.

### Placement under relief changes and pressure

The next author revision selects a nearby point in the same clump that agrees better across nested triangular lattices, with a penalty for displacement. It never relocates a real stem or derives an anchor from live LOD. The full 8 m records remained byte-identical across draft5 and draft6. The 47.48 second end-to-end cold bake of draft6 needed 3,848,036,352 peak private bytes on the host. A second decode passed all optical pages and the full foundation and lane test. Across eight verifyLight journeys (sampleL → sampleR, same 4096 m drawing policy) the P95 absolute height discrepancy on covered, submitted coarse groups fell from 12.898 to 4.807 m. These are aggregate centres measured against actual triangles, including screens where terrain obscures the group. A separate footprint observation exposed 537 unburied vertices out of 776 on summit base rings at distance. Use summit18.py draft6 atlas6 skirts to pack a per-instance downward extension for just the remote base ring in the unused bits of the sun word. Keep the peak itself fixed. The atlas6 sheet uses the same layered colours as atlas5.

pressure18.py identifies dense locations without relying on what happens to be visible. The 11 trial Bark uses draft6 and atlas6 with STONE=3456 and LEAF=5616, saving 313,344 stream bytes before metadata. Six loaded turns passed without overflow. Mode 12 (Solid) uses an enclosing cylinder over all three model levels for early rejection. In 131 image pairs from ten routes all RGB samples were identical. The first three forest turns thicket, tangle and cedar moved from 11.212 / 11.531 / 11.151 to 11.005 / 11.325 / 10.905 ms. The same C17c cameras took 8.559 / 8.890 / 8.469. These are deliberate load tests and above the intended representative cost. ORDER=2 experiments with near sorting to reduce outlines. supply18.py separately samples resident keys in the view cone, without interpreting a page as a visible tree. Legacy valley, shadow, shale and ridge routes carry the suffix 17 when run through run18. The out-and-back observer can use LONGFORM=1 for its unabridged logs. No extra recording space is present in the controller build.

### Compact local transforms and distance-dependent extinction

The mode 13 library converts 14,046 positions to signed 1/512 m with a signed 1/8192 light multiplier. Normals and UVs already fit the other eight bytes. The EE load drops from 734,976 to 622,592 bytes after alignment. VU0 expands the leaf stream while preserving the dedicated projection registers. On tangle, Compact measured 11.163 ms vs Solid at 11.325 and Scalar (EXPAND=0) at 11.372. Small subpixel differences remain. Mode 14 also reuses the otherwise vacant space in the level-zero cover for locally sampled 4 m herb roots. Invalidation clears the bitset on each successful installation.

For the 14 trial Dell use `light17:14:draft6:atlas6:STONE=3456:LEAF=5616:TREE=21:MID=13:HIGH=7:UNDER=15:EDGE_R=149:MED_R=450:HIGH_R=1020:FAR_R=3420:ALPHA=39:PEAK_R=4096:ORDER=2` with the opt6 image. Keep the 3120 m Fern (VEIL=0) and 3950 m Veil controls. A broad fade dissolves sparse crowns first and breaks up thin streaks. In the 370-frame oak screen the three costs after warm-up were 8.736, 8.687 and 8.879 ms respectively. Over the first 5,593 records including captures there were 479, 487 and 552 direct sprites per frame and zero overflows. Do not mix the captures with the timing sample. The 3420 m setting is a traversal upper bound. A distance-weighted alpha test cuts it back further. Far crowns still shimmer when the display has only a handful of pixels for the whole stand.

Use bind18.py on a validation arm after observe18.py. It replays the capped mesh, checks topology, UV, page colour and exposed world coordinates and compares actual decoration anchors against those same triangles. In the second base-ring observation, 869 covered vertices were all buried. There was no matching triangle for 195 others. This is a sample over submitted geometry, including occluded surfaces, not a guarantee of penetration depth at every point.

### Screen-space stability

The 512 × 256 sheet still fits the same GS allocation. Mode 15 repacks its lower-right quadrant as level-specific integrated stand projections. Use `flora18.py atlas7 512 layered mip` for Alder and add `soft` for atlas8 Willow. Willow reserves 45 CLUT entries in three partial-opacity bands. Mode 16 also integrates a second view of each individual crown, changing after about 57–73 m times its size. Use `flora18.py atlas9 512 layered mip soft wood` and `summit18.py draft6 atlas9 skirts` for Grove (`light17:16:draft6:atlas9:STONE=3456:LEAF=5616:TREE=21:MID=13:HIGH=7:UNDER=15:EDGE_R=149:MED_R=450:HIGH_R=1020:FAR_R=3420:ALPHA=39:PEAK_R=4096:ORDER=2`). Seven extra 24 px cells fit by giving the most distant clumps only 16 × 12 samples each. The 512-square mesh texture, 3D geometry, display and camera are unchanged.

Run ripple18.py on the named arms. It measures absolute second temporal differences in side crops of the actual GS images. It includes genuine movement, so it is only a comparison for identical camera paths, not a pure shimmer metric. Over 265 successive frames of surge, rows 201–266 fell from 0.572 (Dell) to 0.503 (Alder), 0.454 (Willow) and 0.439 (Grove). Over the middle band of crowns at every other frame they fell from 6.37 to 4.80, and the share above 20 fell from 5.57% to 2.38%. In that flight the timed service mean was 8.722 vs 8.692 ms. A high-to-low transition remains visible.

The diagnostic out-and-back with LONGFORM=1 shows why a screenshot must match animation too. The 9,020-frame pilot returned to exactly the same cover, but there were 8,122 different pixels at steps 300 and 9,000. The dragon phase differed. After also checking a 9,320-frame run, capture every 354 steps and compare 354 vs 9,204 with return18.py. In the 9,225-frame pilot over 5,605.60 m, all ten of the evicted initial pages were reinstalled and the two complete RGBA readbacks matched. The east-40 legacy driver also needs the 17 suffix. Check both the route number and requested length.

### Selection for optical qualification

Flint (17) packs hot entries into 64 bytes instead of 80, including the scale of a single tree in the space used for the lower cut of a group. With district alignment the directory saves 50,752 bytes. Rill (18) uses the EE scalar minimum for finite fades and a range test on 16-bit screen coordinates. In 47 captures each, both changes preserved every RGBA byte vs Grove. The thicket, tangle and cedar clocks for Rill were 10.916, 11.164 and 10.861 ms.

A small boulder still crossed the walking actor in the shale camera. Sorrel (19) extends the partial cutaway to low shrubs and boulders and retains the summit skirt when a draw is deferred. Taller, uneven herb silhouettes use the same positions and texture sizes. The independently checked footprint margin for these cards is at least 0.545 m along paths. In the 11,450 records across 24 short trips there were no capacity overruns. Highest leaf, stone and direct sprite counts were 2,934 / 1,548 / 716. The tangle screen was 11.200 ms, P99 13.18. Keep the 5,616 / 3,456 / 2,304 ceilings to handle denser poses. The cheaper Rill changes little in the timings and has a worse sight line, and the 4096-m stand trials are hard to distinguish at the horizon. This led to the first qualification attempt with Sorrel, retaining the original display and controller budget. See the combined-turn rejection below.

Use `author18.py draft6`, `flora18.py atlas10 512 layered mip soft wood grass`, `summit18.py draft6 atlas10 skirts`, `audit18.py draft6 atlas10` and `release18.py`. The latter retains the original diagnostic parent binaries for the legacy controls. Only the additional tours need a new C17c camera driver. Use `campaign18.py plan` to validate all old numeric configurations and `campaign18.py` to run a single guest at a time. Groups can be supplied explicitly. Never mix optical controls, terrain-only, validation or image captures with full-scene timing. The cold and controller results below belong to their named attempts.

## Product checks and independent clocks

The current program overlay is `f7cbfd464c3d0464c69e33ace7573cc3e9a97b8a`. The first Rush overlay was `17bf35d8468b2dfed7b14dac86ae5a34ba5036aa`. The first overlay was fixed at `01d49a63b330b360cd8cad8d6468e99792ceb06c`. The [Sorrel receipts](results/sorrel) and commit `e3d20932` retain the interrupted configuration. The [initial Rush receipts](results/rush-initial) and commit `9c77ded1` retain the second attempt. Use the bootstrap to build the corrected third attempt. The profile probe and the supplemental rim routes share the overlay but have separate configuration and driver hashes. The profile arm differs from woods18 only in config.hpp. The northern/eastern/southern rim pair changes only game.cpp and routes16.hpp relative to its respective timed parent.

For a new offline build, extract the stage 18 source archive to a short path on Windows and use the matching private input folder. Run from that directory with AVX2 and stock CPython 3.14 via the Windows launcher.

```powershell
./rebuild18.ps1 -Root F:\restored18 -Owner F:\owner18
```

The owner folder contains the checksummed stage 17 source, its five private archives in zrodla17, the three local model packs in one ZIP and wejscie.json. Use the complete set from the same release. The bootstrap checks the manifest and all seven archives before using the recovered stage 17 toolchain. It restores the parent, regenerates the world and sheets, decodes all new records, links the programs and masters the disc. No BIOS or emulator is required to reproduce the media. Check `finish/final/results/seal18.json` and `finish/final/candidate.iso`. The control and PLAY-Q identities, source-map fingerprints, optical extents, site bytes, library, independent checks and scenario tables are pinned in [the product receipt](results/products18.json). Runtime clocks, scratch paths, PE timestamps and screenshots are not product identifiers.

To retest on the same machine, from the extracted source use a separate PowerShell session with an existing legally configured PCSX2. This changes only the environment of the current shell. Use a fresh build tree with no previous emulator traces.

```powershell
$root18 = 'F:\restored18'
& ./environment18.ps1 -Parent "$root18\b" -Source17 "$root18\src17" -Area $root18 -Models "$root18\models" -Run finish -Pcsx2Dir 'F:\tools\PCSX2'
py -3.14 -S -B -u dvd18.py
py -3.14 -S -B -u campaign18.py
py -3.14 -S -B -u rim18.py test view check
py -3.14 -S -B -u sample18.py test report
py -3.14 -S -B -u canopy18.py test view check report
py -3.14 -S -B -u layers18.py test report
py -3.14 -S -B -u collect18.py
py -3.14 -S -B -u score18.py
py -3.14 -S -B -u animation18.py
py -3.14 -S -B -u quality18.py
py -3.14 -S -B -u ledger18.py
py -3.14 -S -B -u return18.py loop18
py -3.14 -S -B -u compare18.py
py -3.14 -S -B -u missing18.py
py -3.14 -S -B -u qualification18.py
```

Keep a single optical guest. The standalone script targets only the newly opened emulator, with one full PAD flight including F8 and two shorter paced repeats without F8. It checks the original timing profile, no HostFS, no program replacement, normal optical speed and the actual embedded ELF. Do not mix the separate fast boot check with the three host-paced journeys. The diagnostic runner uses a guest override for observation or camera replay. All map reads still use CDVD. In another shell with the same environment, `collect18.py --watch` can observe completed traces instead of waiting for the end of the run. The independent camera and post-cap triangle checks are CPU-heavy. Contact and topology checks must reconstruct the full vertex output even if the ray oracle already cached an identical cut.

The default campaign has 440 jobs. The additional ten settlement poses use two matched timed runs per pose and five pairs of captures. The 12 cost probes are separate from all absolute and paired timing. They report the sum of clipped direct-sprite rectangle areas in units of one 448-square screen. The sum includes transparent and hidden fragments and excludes spatial meshes. It measures projected footprint, not actual shaded fragments or memory bandwidth. Use `score18.py --partial` and `quality18.py --partial` to inspect work in progress without finalizing tables. Keep unpaired steps in the absolute results. A matched comparison requires the same camera, rider, capped cut, request and buildings. Report forced cuts separately from normal limits.

## Independent evidence

The following passes do not alter the selected program. The local release includes the owner inputs, unfiltered traces and GS images. Source fingerprints in the two [observer receipts](results/observers18.json) also cover the supplementary page tests. These observers are separate from the 19 programs in the product receipt.

- Run `screen18.py` in the exploration environment for 55 builds and 565 completed optical probes. These contain 269 clocks, 268 captures, 26 geometry checks and two minimal runs. The indexed partial frame file from the first far1100 assertion is separate. The table for the three early views now consistently starts at step 150. The previous C01 departure entry included its idle period.
- Run `habitat18.py census` and `habitat18.py where 23168 14464` after rebuilding. Input coordinates are metres in [0,32768]. Use the last cell at the upper boundary. The e2 media header uses high Z, low X. The runtime key uses high X, low Z. Look up the 4-byte word at 18432 + 4 × (64 × localZ + localX) in a 17-sector record. Use bits 28–30 for habitat, bit 31 for the broader protection band, bits 16–20 for the object and 21–24 for exposure. Low bits are the candidate ground height, not the height of an arbitrary query point. A zero model can be a valid environment. Future fauna should combine local neighbourhood, exclusion distances, species weights and actual collision height. Keep the 64 MiB authoring index off the EE.
- `habitat18.py invert test` writes a second temporary build under the private area. It inverts visibility, incidence and sky, leaving the slope byte alone. This changed the exposure of 16,727,202 of the 16,777,216 plots, plus the light bit on every occupied 4 m site. Zero other field changes on all four extended levels and the herb layer. The alternate data never enter the game image. Among grass samples the unlit red buckets ≤78, 79–114 and ≥115 had tree occupancies 80.4%, 33.4% and 2.85%.
- `dvd18.py` verified ordinary boot with HostFS and PINE disabled. The long journey at 100% host pacing exercised walking, flight, fast flight, an eastern turn and a short return. The 29,414 fully summarized intervals and two sets of 4,314 valley intervals had no late service or lost periods. Keep the extra tails of 40, 60 and 60 steps outside these counters. The 35 F8 images and 1,851 checked axis samples include no truncated images or axis mismatches. The pulse reports give a maximum, not individual service percentiles.
- `sample18.py test report` measures overlapping transparent sprites and fences separately. Mean clipped rectangle area spans 0.278 screen equivalents on frost to 5.143 under oaks. The maximum in thicket is 5.819. This includes invisible fragments and excludes spatial leaves. No physical GS claim follows from the emulated waits.
- Run `compare18.py` and `missing18.py` after the collectors and tables. The ray test checks the actual hit, G95 and stricter full-phase counts for matched rows. The footprint test checks all visible timed camera positions against unresident pages, lens and size bounds. A positive estimate can still be occluded. The five-metre samples toward a canopy top do not test every side pixel. The all-resident summit list needs no page-supply test.
- `freeze18.py --initial shoot review` records the first input pause. It can cancel the request or allow a previous velocity to persist. `freeze18.py shoot review` instead continues the turn for 28 steps and then restores the selected pilot for every observation. The camera matches the original positions and angles exactly. This time the two optical passes supplied the target page. The only image difference requested is withholding that decoration page in one pass. Across 125 paired readbacks at pan step 284 and thicket steps 332, 335 and 338, the page contributed one to six sprite commands per view and zero changed RGB pixels. These poses have settled cuts, which can differ from the original moving cut. Keep the earlier supply delays in the record.
- `sampling18.py capture` records continuous 448-square GS images on 28 tours, including the recovered turn cases. It supersedes the initial 17-tour plan in `video18.py` and samples all 19 original films at both rates. Choose the extended plan before recording. Use the image commands below for alignment checks and side-by-side H.264 playback via local FFmpeg and ffprobe. The left view uses the camera control, the right uses the treatment. These frames come from the GS after the actual flip. Play the full-rate runs at 60000/1001 fps and the three-step runs at 20000/1001 fps. Capture time is excluded from all timing budgets.
- The paired representative aggregate includes both speed settings, the world tours and all 23 additional normal biome tours. The historical representative subset is also retained. Deliberate pressure and failure injections remain in the absolute full-scene tables. The supplementary load and rim tours are reported separately.

### Additional stress and image diagnostics

The first set of natural turns reached 6,984 submitted terrain triangles near buildings and a dense canopy. Those high-cost shots did not trigger the final cut there. To make the conjunction testable, sample near the actual village coordinates, favour forward wedges with many trees and feed the unmodified planner into the host reconstruction with a settled cut. This ranking cannot establish what is rendered. The private screening log records 6,861 candidate positions, 49 for which the approximation reached pressure, then an angular refinement and selection of eight inhabited directions. They use the normal 7,168 limit. No density edits, forced page state or dropped synchronisation. These extra cameras are a selected stress population, excluded from the representative budget.

The restore includes the extra camera and switch ELFs. The timed commands above cover their records. For the image passes run these additional commands after the main campaign.

~~~powershell
py -3.14 -S -B sampling18.py capture
py -3.14 -S -B video18.py canopy rim views films
py -3.14 -S -B sampling18.py encode motion
~~~

Both additional arms have their own source and program digests in [the pressure receipt](results/canopy18.json). As with the rim tours, only game.cpp and routes16.hpp differ from the respective camera control or selected timed treatment. The report tests simultaneous pressure, at least one submitted house, at least fifty individual trees, and then an actual angular rate of 90 degrees per second or more. An occupied building packet does not establish an unobstructed view. All affected frames remain in the absolute cost report.

The optional cross-build check uses the archived C17c evidence. Run `geometry18.py` with the extracted reference results directory as argument after the 34 corresponding optical witnesses have passed. It keeps both the original step numbers and a second constant offset per run keyed to first movement. It checks matching cuts without selecting by triangle count or output. On corrected Rush the same-step comparison found 732 pose-matched pairs with every position in the same order. Six additional comparisons at differing poses had a different submitted count, despite equal grids. The motion-aligned comparison found 1,754 pose-matched pairs including 505 under pressure. All 11,238,121 submitted triangles matched in order. With the full timing signatures, 1,671 such pairs remained, 464 under pressure. The samples from the two alignment methods overlap.

Use the motion check only as a review aid. A tile is 16 by 16 pixels. Two side strips and an upper strip give 448 tiles, avoiding most of the animated actor. A flagged transition changes luma by at least 24 in at least 64 pixels of one tile. For each of the two previous and two subsequent transitions at most 16 pixels in that tile may meet that threshold. A moving edge, a heading change and genuine disocclusion all qualify. Compare equal capture rates and inspect flagged frames before attributing a change. The probe reads the original RGBA bytes, never the H.264 approximation.

**Qualification paused after the DVD group (284/440).** The new canopy series exposed 18 lost presentation periods in 6,345 visible frames, with 14 at the first capped frame following an uncapped one. The peak treatment service reached 17.30 ms. Even though the individual P99s were below the nominal period, the losses recur across multiple high turns. Preserve this failure and test whether the same image can avoid the duplicate prefix work before continuing. These timings apply to the first Sorrel build only.

## Second selection after the combined turn failure

The 18 lost periods came from 14 over-budget services and four other missed deadlines. The retained C17c arms lost one period in 6,343 visible steps. Forecasting saturation from the previous high view (pitch over 0.70 radians, at least 176 active nodes, 6,912 emitted triangles or more) reduced treatment losses to five. This only chooses the existing exact prefix path earlier. The original cap, priority, helpers, cut search, camera, contact, movement, transitions, data and fences still apply. The selected path uses the prepared masks even when the complete prefix fits.

The pack at millwood step 505 still took 7.15 ms, including repeated software double arithmetic at clip boundaries. On the existing 31 mm ambiguous strip, rebase the cell against the actual camera before casting to float. Filter each plane at its most favourable corner heights with a guard of 16 float truncation units against the sum of input magnitudes. Within that guard retain the original double test. At the same step pack dropped to 5.48 ms. A separate three-route build compared all filter calls with the original on EE. No discrepancies. Validation arms keep that comparison.

Batch colour operations in independent groups of three or four on VU0. Keep the order of the four original operations per vertex, including alpha. Specializing the two endpoint weights showed little additional gain. For positive high fixed-point numerators, use the same integer round-to-even result by adding half a unit minus one plus the retained low bit. Use the general path for all smaller and negative numerators. The proof arms cross-check both forms. Reed lost zero periods in 6,345 visible steps. At identical poses, active grids and reported terrain counts, all 212 matched RGBA frames agreed with Sorrel.

Finally unroll the independent page checks, validate the nonnegative binary32 height interval in unsigned order, normalize signed zero only for comparison and copy aligned chunks after all checks. Keep the staging area, version, schedule, hash recurrences, victim check and slot count. Spokes step 197 I/O dropped from 1.404 to 0.983 ms. The intermediate Stream screen still has two long align waits of 7.98 and 33.23 ms (three missed periods). Keep them in the evidence. The Rush pilot recorded zero lost periods in 6,346 visible steps, 16.05 ms worst service and 213 matched RGBA views with zero differing pixels. Only 6,279 of its visible steps match all compared Sorrel fields including the active grid array. One observed cause is a DVD completion at step 412 instead of 411 after Sorrel missed a period on 407.

Select Rush (20) for a fresh optical qualification. These are pilot numbers. The final source adds a defensive bound check, assertions in validation programs and a mode guard for legacy builds. The complete comparison must use its own media and observers.

## Controlling for the faster terrain path

The version comparison bundles a faster terrain path with additional geometry and sprites. To measure just the visible layer, [the switch test](layers18.py) uses a second pair of diagnostic programs over the same Rush disc. Both initialize the forest, its GS resources, the larger drive stage and the complete checked pages. Both keep the baked ground shadows, animated actor and all settlements. Only the extra per-frame preparation and rendering of the decorations are conditional.

The [switch receipt](results/layers18.json) pins both ELFs and 32 ordered runs. After normalizing the 14 equal-length arm names in assertion strings, the binary images differ by exactly one initialized bit. The first 150 steps of these dedicated probes cover loading and a controller hold. Keep all later visible observations in the absolute table, then match the full five fingerprints before computing per-frame differences. Include both queue waits and long aligns. These probes are outside the 440 jobs and the budget populations.

The product receipt contains 19 rebuilt programs. The stationary page check, selected pressure and switch pairs add six more, each with a separate receipt. The restored C17c ELF programs for the historical controls remain unchanged. The **first Rush attempt** used an optical image of 1,688,088,576 bytes. The EE load segment grew by 2,449,408 bytes before the heap adjustment. The ordinary program with HostFS disabled reached frame 900. On the second qualification, 2,255 matched high turns with at least 50 individual trees, one submitted building and a binding terrain cap had a service mean of 13.618 ms, P99 of 15.204 and no missed periods. Both versions missed the ray threshold on the same additional perch frame (2,185 of 2,304 hits). Keep this separate from the historical main tours.

## Why the first Rush pass stopped

The first instrumented NW pass (`proof18 nw-40-w_10_1_3`, job 199) returned to the console menu without completing a single trace file. The same display profile had already completed 198 jobs, plus 16 extra pressure runs. An isolated diagnostic on the same image identified the comparison in `Surface::fromQ`. At Q29 numerator `0x61acec6000`, the fast path produced binary32 `0x444359d9`, consistent with rounding the exact quotient to nearest, ties to even. The reference produced `0x03800000`.

On the EE, PLZCW with a zero high word and 0x30 in the low word produced **two** counts (0x1f and 0x19). Declaring only a 32-bit asm output gave the compiler permission to assume a sign-extended register. In the proof program SLTI could then compare both counts at once. The existing arithmetic paths that first used a word subtraction did not exhibit this failure. Declaring the actual 64-bit destination and explicitly selecting its low word lets the compiler normalize it before a full register comparison. The compiler emitted SLL before all three affected SLTI sites. An independent explicit word-shift trial and the corrected operand both completed the 4,000-step NW route. The validation clock includes full reconstruction and cannot stand in for the timed game.

Retain the original [Rush identities](results/rush-initial). The fix applies across all new mode 20 programs, including PLAY-Q. The proofs also check the observed case and 42 halfway or adjacent inputs at startup. They continue to compare the original and accelerated computations at runtime. Mismatches write the guest failure marker. Rebuild all programs and requalify the new disc from scratch. No terrain, placement or presentation settings change.

## Corrected disc and program identity

Use the receipts at the root of [results](results) for the corrected build. The current Rush image contains 1,688,090,624 bytes. The PLAY-Q executable is 4,421,704 bytes with a 9,125,900-byte load segment. The old and corrected Rush editions use identical pages, models and positions. The image changed by one sector. Verify the SHA-256 values in the receipt even if the image length looks familiar.

The fresh validation series started with `proof roots witness` before the timing groups. The first 4,000-step NW pass logged all 43 checks and all seven legs. Reversing the illumination inputs alone changed 16,727,202 plot exposures and the full 33,957,132 occupied herb samples, with no change in placement or habitat. Neither test establishes frame rate. The release comparison separates service, presentation, image, memory and independent restore evidence.

## Additional pose matching

`animation18.py` retains the ordinary paired counts and exports a stricter comparison after `score18.py`. A clip transition saves the previous local pose for a 180 ms interpolation. A common frame number, sample and phase of the incoming clip can therefore coexist with different bone positions. For each clip change keep the previous state and remaining interpolation time, including any previous interpolation still in progress. Compare these additional inputs at both the original and the first-motion offsets. The control file is `mixing.csv`. The two earlier poses are listed in `otherPose.csv` for rejected matches. These are input checks, not bitwise proofs of the rendered matrices. Absolute times, losses and controller logs retain every applicable observation.

The filter kept all 105,519 same-step full-scene matches. It removed 121 of 132,911 motion-aligned matches. All 121 came from the first eleven steps of a clip change on each of eleven runs. Contact classification was unchanged. For the other 132,790 motion-aligned pairs the reconstructed minimum distances matched. With the original step numbers, all 39,198 representative matches survived and the mean difference stayed at +0.932 ms.

The additional `qualification18.py` exporter reads the final tables. It checks row coverage, additive counters, means and maxima against the aggregate timers and writes [a compact summary](results/qualification18.json) and [one row per optical run](results/optical18.csv). These are measured results for this run. They are separate from reproducible build fingerprints. Parts 0 and 3 denote terrain only and the full scene. The means, quantiles and peaks are service times in ms. The interval columns measure presentation spacing in ms. The `over10` target applies to terrain only. The disc, ELF and trace columns hold SHA-256 digests. The same-step and first-motion comparisons can share frames and cannot be added to each other.

The source bundle for the sealed game predates these optional checks. Add the separate observer files to that bundle, or use the latest experiment scripts with the same pinned game and driver inputs. The extended motion check and animation filters have no EE code changes.

## Optional visibility and placement observers

These builds extend the evidence after the corrected release set was sealed. They do not modify any of the 25 programs or the disc. Use the same prepared tree and environment as the release, including `bandsOn`, `witness18` and the corrected source pin. Build the probes even without a console BIOS to check their identities.

```text
py -3.14 -S -B -u facade18.py build
py -3.14 -S -B -u footview18.py build
py -3.14 -S -B -u extras18.py
```

With a local PCSX2 profile and completed `bands proof roots witness` trials, run each script again with `shoot review` in place of `build`. Capture work is excluded from all timing populations. For a different disc revision, first measure new offsets. The 15 positions in [the input table](results/offsets18.json) belong to this particular set of submitted terrain triangles.

- The facade observer keeps triangle counts and draw order and degenerates only the chosen house triangles. It checks matching camera, rider, cut, submissions, distances, decoration and the earlier with/without-all captures. It adds 212 pairs over four different settlement views. Removing one house at a time changed at least one pixel by 8 or more channel levels for 81 of 86 individual submissions across 45 distinct IDs. The farthest such contribution was four pixels in one column, 1,609.1 m away. A closer house at 360.4 m contributed nothing in its test frame.
- The placement observer takes candidates with a positive anchor offset larger than one projected pixel and no earlier terrain intersection along either of two test rays. It keeps the original scene, hides just the selected item, then draws that item at the measured surface height in that frame. Check each trace against the proof camera and the digest of the submitted XYZ stream. A change in projected centre alone does not establish a visible gap at a trunk or rock.
- The first observer build used eight fractional digits in the generated C++ constants. At shale step 245 the EE compiler encoded the 567.1500244140625 m height one binary32 step lower and the strict identity guard stopped that diagnostic. Emit exact hexadecimal binary32 constants and check the whole 15-entry table in the linked image before any new shots. Keep the equality guard in the guest.

All 23 corrected placement replays finished. The 15 triplets matched their reference cameras, actor poses and submitted terrain positions. Three selected items had zero RGB contribution. In ten cases part of the silhouette replaced the clear colour on the skyline. In each of those ten at least one affected column reached the non-sky portion of the image. At the largest projected displacement (2.84 pixels) the rock reached the slope in 17 columns. Two other visible contributions blended into nearer shapes. These are sample bounds. A billboard can overhang the slope and the measured centre of a group need not coincide with a visible trunk.

### Check the recorded coarse forest against its source

The independent `stands18.py` pass only needs the release DVD and generated world. In the same environment, run `py -3.14 -S -B -u stands18.py`. Compare `tables18/standsFull.json` with [the reference census](results/stands18.json). Then, **after** `missing18.py` has written all visible full-scene camera and residency records, `py -3.14 -S -B -u standview18.py` produces `tables18/standFit.json`. See the [projection results](results/standview18.json). These are host diagnostics with no effect on any game binary.

The independent census reads every individual record and coarse group from the mastered ISO. It checks the dominant family, tie rule, most frequent shape, rounded light and size, encoded counts, protected centres and bounded search. All 128 omissions with eligible stems or high rocks had no unprotected candidate within that search. Of those, 75 had no candidate anywhere within the block. The test compares empty, wooded and rocky neighbours across page boundaries, with 64 shifts of each grid. The 128 m level has only three real internal page boundaries per axis. In Z it has 144 transitions out of 768 pairs, more than 60 of the 64 alignments. Sample the crossings in motion as well.

At 128 m the count rounds up in fours. Only groups of one and nine cross a silhouette threshold, 2,801 out of 64,997 occupied groups. Exact counts would select a narrower patch for the 679 nine-tree groups. Test both against the horizontal interval between the extreme trunk bases, once in 12 horizontal directions per block and again in the recorded cameras. The latter covers 200,321 group/view pairs before occlusion, with a median absolute width error of 5.41 pixels for the shipped patch and 14.12 for the narrower one. The long routes give some blocks many repeated votes. The all-block test also favours the broad patch by median error. Neither test measures how much of a rectangle contains leaves, or how much the terrain hides at the GS.

### Verify near-camera LOD decisions

Short transitions are intentional. The mesh levels trade extra branches and contours near the camera against the submission cost in dense areas. Each stored root has a fixed scale and a deterministic multiplier between 0.88 and 1.1146. Multiply the nominal 7, 13 and 21 m by both for trees and large formations. Low vegetation and ordinary stones use 15 m for the last threshold. Use three-dimensional distance from the eye to the root. Measuring from the dragon, a vertical tree tip or the centre of a projected rectangle gives different answers.

Run `levels18.py --census` on the regenerated site table for the [distribution across occupied plots](results/thresholds18.json). Over all 3,819,436 tree plots the middle 90% of mesh-to-image radii span 14.72–28.06 m. For the 2,302,136 ordinary rock plots the corresponding interval is 10.52–20.05 m. A plot has one vote in each distribution. The bounds of different objects' LODs can overlap.

After the standard post-cut geometry observers, run `levels18.py` without arguments. The [observations](results/checkedLevels.json) cover 93,818 submissions of 8,572 distinct sites in 2,906 sampled frames across 51 traces. The separate moved-root experiment deliberately changes the input and is excluded. Fourteen comparisons lay within a centimetre of a threshold. A double-precision calculation from the logged pose predicts one different choice, 0.078 mm past a boundary on shale at step 545. Reproducing the single-precision camera in `visibility.hpp` and the distance operations in `walk18.inc` yields all 93,818 recorded choices. The report's `differing` field counts double-precision differences. A separate assertion checks the single-precision replay. These are counts of submitted objects. Occlusion, abrupt changes of outline and projection error on large flat images require separate GS image tests.

## Check the records without a development kit

In a full checkout, run `python -I -S -B verify18.py` from this directory. The script uses the Python standard library. It reads the published records of this experiment and the parent stage. It does not import the private build environment or inspect an emulator.

The check pairs the two rows for each group, route and scene setting, compares program and disc digests against the corresponding build records, checks the optical page sizes and recomputes weighted means, maxima, additive counters and memory totals. Recomputing a percentile needs the original distribution. Averaging the per-route P99 values would give a misleading number.

[Counts by model](results/siteLevels.csv) connect the two placement tests. All 212,263 large rock locations share the tree distance rule. The 85,426 spires and 121,145 cliffs participate in the far groups, while 5,692 lower ledges remain individual. The three coarse levels each see the same 206,571 eligible rock sites.

To verify a game image locally, append `--iso "path/to/TyraX_H2_18_Rush_PLAY-Q.iso"`. This reads the image once and verifies the whole DVD and the recorded byte extents of the boot configuration, game ELF, world data and page checksum. The published records are the reference. The consistency checks alone cannot authenticate a run or establish how the game will behave on a different device.


### Compare a recovered screen capture

[Playback measurements](results/playback18.json) cover one high-speed pass above a spruce and one close pass along the shale wall. The two programs on both tours are `control18` for C17c and `woods18` for Rush. The additional runs used the rebuilt discs, recovered observer executables and the offline PCSX2 kit. The two ordinary DVD boots are separate checks with HostFS disabled.

Run `python -I -S -B verify18.py --capture "path/to/one.rgba"` to identify a local 448 by 448 RGBA observation. The recorded steps are 350 and 351 on `oak40` and 335 and 473 on `shale`. Each example is exactly 802,816 bytes including the GS alpha channel. PNG files and H.264 frames encode a different byte stream.

The same option accepts the complete `H6.gs` file for either camera at a capture interval of one step. The reference file hash covers the entire original recording. A second hash is the SHA-256 of the concatenated **binary** SHA-256 digests of the consecutive raw frames starting at step 150. It permits comparison after the lead-in even if the opening timings changed. This check compares only against the listed runs and samples. A mismatch in a new run may require looking at state and optical timing. No local media or screenshots are uploaded.
