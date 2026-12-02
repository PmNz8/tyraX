# Heightfield draw-buffer pool and right-edge regression

The playable example at [e41f609c](https://github.com/PmNz8/tyraX/commit/e41f609c65f26b9480c2c4d6db6ff94df25f993a) keeps up to 384 logical FP32 tiles and 128 expanded draw buffers. Geomorphing uses VU0, with a 1× split distance and full map range. The earlier reference was [ed28c503](https://github.com/PmNz8/tyraX/commit/ed28c503bb2d8375725a847f1ab39428e563af51).

## Playable integration

Five scenes, two laps and three PCSX2 2.8.2 software-GS boots per arm gave 1,200 matched measurements of pose, selected geometry and triangle counts. The 20 canonical captures matched pixel for pixel. RAM came from separate allocation-observer boots. All times are guest frame periods.

| Metric | Previous stock | Integrated pool |
| --- | ---: | ---: |
| Observed whole-example peak | 25.751 MiB | 22.518 MiB |
| Repeat mean | 6.419 ms | 6.549 ms |
| Highest repeat scene P95 | 22.044 ms | 19.867 ms |
| Repeat maximum | 25.719 ms | 21.707 ms |
| Cold maximum | 37.747 ms | 40.567 ms |

The ordinary generated flight project also built and ran through the editor's F5 path. A 192-tile, 16-buffer configuration of the same code forced 77 bank recycles and five resource waits in the initial frame. Its rendered terrain matched the default.

## Missing triangle at the right edge

The old stock and the integrated pool both reproduce a small coverage fault at route step 120. At 0.75×, 51 pixels show the sky through the first triangle of tile LOD1 (x=80, z=164). At 1× the affected capture has 49. The stock image at 1× also changes with screenshot cadence. The adjacent poses match. Projecting the submitted strip and casting world-space camera rays independently place terrain in front at every disputed sample.

At 0.75×, submitting just this tile in its own explicit batch restored exactly the 51 pixels without a DMA wait. Finishing the enclosing batch before drawing the tile gave the same result. A queue drain inside the original open batch, or advancing the geometry version, each preserved the fault. The incorrect internal command or batch state still needs identification.

The fixtures contain one real triangle, camera/projection data and the covered samples at each density. With Python and Pillow, run the checker from this directory. The standard image reports 51 missing pixels and exits with status 1. The isolated submission reports zero and exits successfully.

```sh
python right-edge/check.py right-edge/standard-075.png
python right-edge/check.py right-edge/covered-075.png
```

For a 1× capture use `--density 4`. [0.75× fixture](right-edge/lod1-3.json) · [1× fixture](right-edge/lod1-4.json)

## Follow-up experiments

The subsequent frame-presentation investigation found the missing triangle
in the next draw buffer. The original and split-batch draws submitted
identical VIF1 chains and REF data at the DMA boundary. A PATH1 FINISH
before the PATH3 draw-target switch restored all 51 disputed pixels at
0.75× and removed them from the following buffer. The shared renderer now
orders these operations once per immediate 3D frame. The independent
coverage check now passes all 51 samples at 0.75× and all 49 at 1×.

To reproduce either case, start in `results/right-edge` with PS2DEV on
the path and `TYRA` set to the absolute path of the Tyra tree containing
the freshly built `engine/bin/libtyra.a`.

```sh
python prepare_probe.py /tmp/terrain-edge --density 3
make -C /tmp/terrain-edge ENGINEDIR="$TYRA/engine" TYRA_MAKEFILE="$TYRA/Makefile.base"
```

Boot `bin/present.elf` with PCSX2 Host Filesystem enabled and its working
directory set to `bin`. Once `probe.done` appears, run
`python check.py /tmp/terrain-edge/bin/displayed.ppm --density 3`.
Use a fresh directory and density 4 for the 1× case. Both adjacent frames
of the longer route also matched their original captures in full.
The following measurements describe the earlier build.

At frame 327 the standard renderer held 492 complete VIF bodies (2,911,008 payload bytes), plus 257 package copies (519,456 bytes), command blocks and metadata. The zero-delta diagnostic program bypassed these caches while rendering the same CPU/VU0-prepared geometry. In a separate test, skipping only whole-body capture/replay for terrain lowered the whole-example peak by 2.825 MiB at 1× and 2.353 MiB at 0.75×. The shared renderer still missed the right-edge triangle, so the playable sample retains its established caching behavior.

In another A/B, limiting new surface preparation reduced the cold maximum from 39.41 to 25.59 ms. Warm mean rose from 6.50 to 7.03 ms. After a teleport the target topology arrived two frames later and the fully morphed image six frames later. Whole-frame budgeting extended that delay to eight frames. Predictive preparation used 162 of 324 speculative requests and increased mean frame time. These mechanisms remain experimental. The figures describe this emulator route. Physical-console timing and stack high-water remain unmeasured.

## Terrain cache after the presentation fix

The generated heightfield now skips complete VIF packet bodies for its mutable
strips. The comparison used the same fixed renderer, seven levels, full range,
384 logical surfaces and 128 expanded banks. Three independent PCSX2 Software
boots each ran four passes through the five stress scenarios with a single
cache initialization. Separate boots observed allocator calls and GPU command
residency. Peak RAM includes the guest executable and test instrumentation.

| Metric | Whole-bag cache | Terrain opt-out |
|---|---:|---:|
| Whole guest peak at 1× | 20.810 MiB | 19.416 MiB |
| Whole guest peak at 0.75× | 20.872 MiB | 19.458 MiB |
| End of the four passes at 1×, MiB | 20.431 / 20.406 / 20.400 / 20.420 | 19.386 / 19.385 / 19.383 / 19.385 |
| Mean repeat frame period at 1× | 6.527 ms | 6.409 ms |
| Parked low view, repeat period P95 at 1× | 2.677 ms | 2.887 ms |

At 1× the renderer's peak whole-body allocation dropped from 989,416 usable
bytes to zero. Package copies remained active (peaks 652,460 and 661,020 bytes),
as did retained commands (42,000 bytes in both arms). The 26 full captures per
density matched at every pixel. Draw signatures, triangle counts, per-level
counts and range matched across 4,800 paired timing rows per density. A
192/16 forced-reuse run exercised 77 bank reassignments and five fences.
In the ordinary generated flight game, a visible box drawn through the
standard object path changed 7,036 pixels below the HUD in each arm.
The complete mixed scene below the HUD matched between arms.
