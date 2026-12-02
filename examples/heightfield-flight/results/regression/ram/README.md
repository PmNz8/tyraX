# Whole-game RAM regression

This directory records the isolated RAM census for the PR #4 heightfield
example. The private builds were made from the same heightfield source and
engine as the PR #4 regression build; only the draw-bank default and the
aggregate census differed. No allocator wrapper or per-allocation recorder was
linked into these runs.

## Runs

Each run boots from a cold PCSX2 process with Software GS, MTVU off, Instant VU1
off, normal EE rate, game/host VSync off, and the same host filesystem setup.
The route is deterministic and has six phases. Phases 1 and 4 deliberately
use the exact captured 211-patch camera; phase 5 is the original simple stand
at `x=-300, z=-80, height offset=16`, which is the 44-patch view from the
capacity fixture.

| Phase | Frames at 30/60 Hz | Meaning |
|---|---:|---|
| 0 | 0 / 0 | Map-entry sample before the route starts |
| 1 | 120 / 240 | Four-second stabilized copy of the captured 211-patch camera |
| 2 | 1080 / 2160 | First continuous 36-second flight lap |
| 3 | 1080 / 2160 | Second identical flight lap, without cache reset |
| 4 | 120 / 240 | Four-second repeat of the captured 211-patch camera |
| 5 | 120 / 240 | Four-second original simple 44-patch stand after the flight |

`ram-30-128.csv`, `ram-30-256.csv`, `ram-60-128.csv`, and
`ram-60-256.csv` are the ordinary capacity comparison. The `ram-30-320-natural.csv`
record shows the 320-capacity candidate on the unmodified route (it naturally
reaches 313 banks). That file is retained as a legacy five-phase no-replay
probe and is not used for the cross-rate six-phase comparison. The
`ram-30-320-cfix-natural.csv` and `ram-60-320-cfix-natural.csv` files below are
the corrected six-phase on-demand records. `ram-30-320-full.csv` and `ram-60-320-full.csv` are the
private full-capacity stress records: all 320 banks are materialized at map
load, then the same route is replayed. The `draw_signature` column is a compact
route-consistency check, not a memory value.

`ram-30-320-cfix-full.csv` and `ram-60-320-cfix-full.csv` repeat the full 320
stress after the optional adaptive whole-bag replay is enabled. Replay arms
only after eight unchanged draws with no pack writes and is disabled on
movement. These builds are measurement-only and are not the ordinary 320
reference. `ram-30-320-cfix-natural.csv` and
`ram-60-320-cfix-natural.csv` use the same Cfix arm without the private
full-capacity materializer; they are the true on-demand 320-capacity route.

## Self-contained source artifacts

`normal_ram.cpp` is the small aggregate census driver used for these records;
`normal_route.inc` supplies its deterministic flight path. The driver reads
`mallinfo()` and the two newlib high-water counters once at the normal frame
boundary, and calls the allocation-free `heightflight::poolStats()` view. It
does not wrap `malloc`, `free`, `new`, or `delete`, so it is suitable for a
low-overhead measurement build. `heightfield_pool.patch` reconstructs the
`PoolStats` API and the exact generated-loop hook locations. The companion
phase table and signatures in `REPRODUCE.md` verify that a rebuilt driver is
running the same six phases as the shipped CSVs.

## Metric definitions

- `whole_live_*` is `32 MiB - (mallinfo().fordblks + untapped heap above
  sbrk(0))`. It is the low-RAM/heap view of the whole game: static data and
  live allocations are included, but stack high-water is not sampled.
- `allocator_live_*` is `mallinfo().uordblks`, the live bytes attributed to
  allocated chunks. It must not be added to `arena_*` or to the pool counter.
- `allocator_high_water` is newlib's `__malloc_max_total_mem` high-water
  counter. `arena_*` is `mallinfo().arena`, and `arena_high_water` is
  `__malloc_max_sbrked_mem`; those describe allocator arena growth, not live
  application ownership.
- `pool_bytes_*` is the exact `std::vector` bank storage calculation already
  used by the example: vector-pointer capacity plus `DrawBank` objects.
  The measured ABI is 6,160 bytes per `DrawBank`.
- `banks_*` and `cache_*` are aggregate occupancy/capacity snapshots. The
  logical cache uses 409 unordered-map buckets in these runs; the heightfield
  asset payload is 12,108,930 bytes.

The census calls `mallinfo()` and reads the two allocator high-water counters
once per frame and stores only phase aggregates. It never hooks `malloc`,
`free`, `new`, or `delete`, and it keeps no frame history. EE stack usage, GS
VRAM, IOP/SPU RAM, allocator fragmentation beyond the exposed arena counters,
and PCSX2 host memory are outside these numbers. Live peaks are sampled at the
frame boundary around the normal render/update loop, not asynchronously; the
allocator and arena high-water fields are monotonic counters and therefore may
exceed the corresponding end-of-phase live value.

## Result summary

The captured view is the exact fixture used by the regression (`211` submitted
patches). At that view, 256 banks allocate 211 banks and cost `1,300,784 B` in
the pool versus `788,992 B` for the 128-bank build. During the two flight laps,
the 256 build reaches all 256 banks (`1,577,984 B`), while the 128 build stays
at 128 banks. The logical cache reaches 305 entries during flight; it reaches
313 on the 30 Hz return/simple views and 306 on the 60 Hz return/simple views.
The larger bank limit does not enlarge that cache. The phase-5 draw signature
is distinct from the 211-patch signature, so the simple stand is not being
inferred from the RAM counter alone.

The maximum whole-game live readings over the full route were:

| Rate | 128 banks | 256 banks | Increase |
|---|---:|---:|---:|
| 30 Hz | 24,321,960 B (23.195 MiB) | 25,110,568 B (23.947 MiB) | 788,608 B |
| 60 Hz | 24,338,808 B (23.211 MiB) | 25,078,296 B (23.917 MiB) | 739,488 B |

The pool itself increases by exactly `788,992 B` for the additional 128 banks.
The whole-game peak increase is `788,608 B` at 30 Hz and `739,488 B` at 60 Hz;
the difference is allocator/layout and phase variation, not a second pool size.
The 256-bank candidate remains below the 32 MiB EE limit with about `8.05 MiB`
and `8.08 MiB` low-RAM headroom at 30 and 60 Hz respectively; this is not a
claim about arbitrary maps or stack peaks.

The 320-bank candidate adds 64 banks to the 256-bank pool. The natural route
reached 313 banks (`1,929,360 B` pool bytes); the full-capacity stress reaches
all 320 (`1,972,480 B`). Its maximum whole-game live readings were:

| Rate | 320 full-capacity stress | Increase over 256 | Pool increase over 256 |
|---|---:|---:|---:|
| 30 Hz | 25,642,424 B (24.455 MiB) | 531,856 B | 394,496 B |
| 60 Hz | 25,574,200 B (24.389 MiB) | 495,904 B | 394,496 B |

That leaves about 7.5 MiB of the low-RAM view below the 32 MiB EE limit in
this route. The stress is an upper-bound measurement, not a production
allocation policy; it proves the memory cost of a fully resident 320-bank cap.
The optional cache remains the same 409-bucket logical cache and peaks at 305
entries in flight, so increasing the bank cap does not by itself enlarge that
cache.

## Adaptive replay RAM and renderer cache budget

The adaptive replay's first stationary phase is the captured 211-patch view.
The table reports the increase in the whole-game low-RAM reading and in
`allocator_live_peak` against the matching full-320 run without replay:

| Rate / phase | Whole-game increase | Allocator-live increase |
|---|---:|---:|
| 30 Hz / 211 stationary | 1,102,528 B | 1,102,528 B |
| 30 Hz / lap 1 max | 1,016,208 B | 1,016,208 B |
| 30 Hz / lap 2 max | 530,512 B | 530,512 B |
| 30 Hz / captured 211 return | 1,116,960 B | 1,116,960 B |
| 30 Hz / simple 44 return | 1,230,640 B | 1,230,640 B |
| 60 Hz / 211 stationary | 1,102,528 B | 1,102,528 B |
| 60 Hz / lap 1 max | 930,832 B | 930,832 B |
| 60 Hz / lap 2 max | 530,480 B | 530,480 B |
| 60 Hz / captured 211 return | 1,115,536 B | 1,115,536 B |
| 60 Hz / simple 44 return | 1,237,504 B | 1,237,504 B |

Those deltas are for the deliberately preallocated full-capacity stress. The
natural on-demand Cfix route reaches 313 banks at 30 Hz and 306 banks at 60 Hz;
its phase maxima are:

| Rate / phase | Whole-game peak | Allocator-live peak | Pool bytes / banks |
|---|---:|---:|---:|
| 30 Hz / 211 stationary | 25,455,576 B | 19,745,148 B | 1,301,040 B / 211 |
| 30 Hz / flight lap 1 | 26,477,304 B | 20,766,876 B | 1,880,080 B / 305 |
| 30 Hz / captured 211 return | 26,716,024 B | 21,005,596 B | 1,929,360 B / 313 |
| 30 Hz / simple 44 return | 26,806,904 B | 21,096,476 B | 1,929,360 B / 313 |
| 60 Hz / 211 stationary | 25,455,576 B | 19,745,148 B | 1,301,040 B / 211 |
| 60 Hz / flight lap 1 | 26,356,856 B | 20,646,428 B | 1,880,080 B / 305 |
| 60 Hz / captured 211 return | 26,603,144 B | 20,892,716 B | 1,886,240 B / 306 |
| 60 Hz / simple 44 return | 26,366,744 B | 20,656,316 B | 1,886,240 B / 306 |

The natural-route maxima are `26,806,904 B` (`25.565 MiB`) at 30 Hz and
`26,603,144 B` (`25.371 MiB`) at 60 Hz. The full-capacity Cfix maxima are
`26,850,264 B` (`25.606 MiB`) and `26,689,736 B` (`25.453 MiB`), respectively.
At those matching maximum phases, full minus natural is `43,360 B` at 30 Hz
and `86,592 B` at 60 Hz. The unused pool tail accounts for `43,120 B` and
`86,240 B`; the remaining `240 B` and `352 B` are allocator/layout variation.
Therefore the full-natural gap must not be attributed solely to unused banks.
The natural route leaves approximately `6.44 MiB` and `6.63 MiB`, while the
full-capacity upper bound leaves `6.39 MiB` and `6.55 MiB`, below the 32 MiB
low-RAM view in this route.
The Cfix increases are not direct renderer-cache allocation counters. They are
matched whole-game low-RAM and allocator-live differences between runs, so they
include allocator/layout effects and are only an approximate guest-side cost
attributable to the replay payload. No second per-allocation hook was installed.
The direct stationary renderer-cache ABI census is
[`attribution/cache-residency.csv`](../attribution/cache-residency.csv). For
the current C256 and C320 variants it reports `28,560 B` retained plus
`2,400 B` baked, or `30,960 B` total, and `260` Geometry objects with
`715,520 B` of Geometry payload in both variants. The H/C320-fix snapshots
report `0 B` retained plus `549,792 B` baked, or `549,792 B` total. The
C320-fix row also has `260` Geometry objects and `715,520 B` of Geometry
payload. The historical H row has the same 260 entries and 549,792 B renderer
payload, but its older Geometry ABI is `8,880 B` per object (`2,308,800 B`
logical payload), so it must not be mixed into the current C256/C320 Geometry
comparison. Use that direct census for exact cache-object footprints rather
than treating the whole-game delta as a byte-for-byte renderer-cache size.

The engine's compile-time renderer limits are:

| Renderer cache | Hard budget | Single-block cap | Lifetime / eviction |
|---|---:|---:|---|
| Baked VIF stream | 262,144 qwords = 4,194,304 B | 1,024 qwords = 16,384 B | 250 frames / at most 8 evictions per frame |
| Retained command | 8,192 qwords = 131,072 B | 7 qwords = 112 B | 250 frames / at most 8 evictions per frame |

The CSV `cache_peak`/`cache_buckets` columns are the logical heightfield cache,
not either renderer command cache: it reaches 305 entries during flight, 313
on the 30 Hz return/simple views and 306 on the 60 Hz return/simple views in
409 unordered-map buckets. The hard renderer budgets are separate limits; the
allocator deltas above show what this route actually filled.

## Instrumentation size

The ordinary reference ELF from the same example is 4,130,196 bytes, with
`text/data/bss = 3,586,025 / 228,568 / 706,524` bytes. The no-hook aggregate
census ELF is 4,135,380 bytes for the 128/256 builds, with
`text/data/bss = 3,590,577 / 229,016 / 706,524` bytes: `+5,000` bytes of
loadable text/data and `+5,184` bytes on disk. The 320 no-hook build is
4,135,636 bytes (`3,590,829 / 229,016 / 706,524`), where the extra text is the
private full-capacity stress materializer. BSS is unchanged; the census owns
no persistent multi-frame table.

The fixture is the standard generated `flight.tyra` FPP template, not the DS4
retail game template or HUD. It has no authored HUD (`hud: []`), FPS and memory
overlays disabled, the profiler flag enabled, and no camera FOV override; the
Tyra renderer therefore uses its ordinary 60-degree default FOV. These values
are reproducible for the heightfield-flight fixture and are not a claim about
DS4's retail HUD/FOV or its additional runtime objects.

These are measurement builds only. The production game should keep the
ordinary ELF and the single PR #4 render path; retain the CSVs and this method
as the reproducible evidence. The Cfix source delta is the small
`add_replay.py` transformation recorded in `REPRODUCE.md`; it changes only the
terrain bag's `cacheWholeBody` arming and does not modify the engine library.
