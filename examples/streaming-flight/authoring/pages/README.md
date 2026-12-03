# Streaming height pages

The production flight demo uses `bake_world.py`. It creates the HFW3 optical
world directory consumed by `src/world_boot.cpp`: `root.bin` contains the
resident coarse bounds and region offsets, while `pages.bin` contains the
region directories and lossless 64 KiB DVD groups. The route is a separate
`route.bin` asset copied next to those two files by the example packaging step.

The input is one little-endian `u16` raster with exactly 16,384 by 16,384
samples. The authoring tool uses a memory map, so the 512 MiB input is never
expanded into a Python list:

```text
python bake_world.py terrain.u16 flight
```

The HFW3 bake has seven independent levels. Every page covers 64 by 64 cells
and stores a 67 by 67 sample window (one-cell halo on every edge). Page
records use the production `flags=1` row codec: each row starts with an
absolute little-endian `u16`, followed by signed one-byte deltas; `255` plus
an absolute `u16` is used for an escape. CRC32, encoded size and conservative
minimum/maximum metadata are stored with every record. A record may begin at
any byte within its aligned 64 KiB group, but it never crosses that group.

`PageCache` in `inc/stream_pages.hpp` is shared by the renderer and flight. It
owns a fixed decoded-page pool, supports `(LOD, x, z)` requests and pinning,
performs exact triangle interpolation when a page is resident, and falls back
to recorded conservative bounds while a page is missing. One nonblocking DVD
group is read or decoded at a time; the decoder yields after
`kDecodeBudgetSamples` samples. `allocatedBytes()` reports the fixed raw
decoded-slot allocation, while `residentBytes()` reports only ready-page
occupancy. Hot slot and queued-page lookups use fixed open-addressed indices;
the 96-slot scan remains only for choosing an eviction victim.

The world adapter calls `beginWorldFrame` -> `requestGround` ->
`serviceWorld`. With prefetch enabled, a pinned safety point adds a low-
priority unpinned 3x3 local ring; a non-pinned corridor prediction requests
only its center page because the flight path already supplies multiple future
points. Visible terrain parents use priorities 220+, pinned safety pages use
255, and the ring uses 96, so speculative work cannot outrank required
coverage. If the fixed 64-entry queue is full, a newer urgent request may
replace only the least-urgent unpinned entry; pinned entries are never
displaced. Disabling prefetch suppresses the unpinned prediction and ring;
required pinned collision requests remain enabled. `worldStats()` and
`writeTelemetry()` are cumulative since cache open. `bytesRead` counts 64 KiB
groups, `usefulBytes` counts encoded page bytes consumed, `queueFrames` counts
frame wait, and `queueTicks`/`decodeTicks` are real EE CP0 measurements (zero
in the host-only test).

The host page-cache acceptance test exercises the production flags=1 decoder,
halo/interpolation, delayed and failed reads, bad-CRC retry, directory-record
refresh while queued, priority/seek ordering, bounded prefetch, full-queue
urgent admission without pin displacement, group reuse, stationary
no-redundant-I/O, pin reset, full-cache eviction, raw-memory accounting and
recovery from a cache filled with `Error` slots:

```powershell
./tests/pages/run_host_tests.ps1
```

`DvdPageSource` uses only `sceCdRead` and polling `sceCdSync(1)`. Its
`configureDiscTest(extraFrames, failEvery)` hook is deterministic and intended
for acceptance testing rather than shipping gameplay settings.
