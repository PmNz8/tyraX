# Ownership at peak

Bytes, decimal. Derived from the time ELF section map, guest sizeof values, stack watermark and allocator data. The manual DVD always uses the same fixed pools. Its automatic run with continuous logging is the full-application stress measurement. The historical 1,710,638 B includes shared engine resources. Retain the entire reservation. Deduct the engine objects from private BSS and baseline heap from private growth. The process measurement uses the actual image instead.

## Static allocation breakdown

| Object | Bytes | Lifetime |
|---|---|---|
| Planner | 24,440 | priority heap, two phase sets, dependencies and hash buckets |
| Surface | 27,784 | grid metadata, visibility, prefix costs and 6,144 B of cached ranges |
| Tile scratch | 432 | contact plus one transient tile |
| Two banks | 688,384 | 2 × (344,064 B XYZW + 128 B guards) |
| Links and padding | 4,624 | node records, page pointers and alignment |
| 51 source slots | 864,960 | 51 × 16,960 B including age, key, generation, pin, alignment |
| Drive | 20,544 | 20,480 B staging and 64 B controller/alignment. One pending request |
| Media metadata | 6,144 | unique pending demand, resident table and cancellation state |
| UV | 344,064 | one writable 16-byte STQ per vertex, after drain and FINISH |
| Material state | 1,984 | 28 texture bags, object pointer, guards and alignment |
| Pad | 512 | pad buffer and input state |
| Remaining private BSS | 2,496 | adapter, camera, counters and padding |

Private BSS totals 1,986,368 B. The remaining 28,544 B in h4.o BSS are Renderer and StaticPipeline (8,704 and 19,840). The initialized 72 B pilot lives in data. The immutable 129² far field occupies 66,564 B in rodata. No second in-flight page is hidden in the slot count.

## Historical and expanded comparisons

| Scope | Bytes | Margin |
|---|---|---|
| Historical D2, unchanged | 3,580,030 | 919,297 |
| Narrow integrated storage with engine provision | 3,971,382 | 527,945 |
| Observed integrated data and engine, before private code | 5,025,210 | -525,883 |
| Integrated charge with linked guest contribution | 5,172,252 | -672,925 |
| Sensitivity if a new full stack were needed | 5,303,324 | -803,997 |

The narrow comparison sums private BSS, base, 191,232 usable grid bytes, 16,508 B of texture and descriptors, the pilot and reservation. It excludes later renderer growth and is insufficient for sign-off.

The expanded comparison charges 1,986,368 private BSS + 66,564 base + 147,114 remaining linked bytes in the guest object + (1,491,668 allocator high-water − 230,100 after common renderer initialization) + 1,710,638 historical provision. The allocator delta of 1,261,568 already covers the 576 grid vectors, texture, CDVD setup, telemetry, packets, allocator slack and later renderer allocations above baseline. It is an inclusive provisioning rule. Individual allocator origins are not inferred from one high-water counter. It deliberately keeps the initialization reservation and does not add the packets or main stack to this sum again. This exceeds the limit even before private code. No new terrain thread is created.

The linked LOAD, including BSS, is 4,644,140 B (2,408,072 file bytes). Its measured peak end is 0x6da000. From 0x100000 this is 6,135,808 B. Adding the actual 131,072 B main stack provision gives **6,266,880 B**. Main SP was 0x1ffe860. The deepest modified guard was 3,120 B below it in a 112 KiB probe. The caller, initial frame and stack setup are above this sample. The termination break 0x6cf000 is lower than the peak. Kernel-reserved low memory is outside these numbers.

On the long run, 1,107 controlled updates had an outstanding read, new grids and emitted geometry together. Their high-water reached 1,491,668 B. Peak live allocated bytes after flips were 1,389,868. The [per-leg table](B.md) shows that the high-water stayed at 1,491,668 B from leg 2. Live bytes fell again on subsequent outward legs. The fixed pools, all grid capacities, material and engine remain allocated across a return. Varying live bytes include Tyra renderer state. No per-call-site ownership of the entire opaque library heap is claimed, and a finite plateau is not a permanent bound.

The renderer keeps 4 packets with 3,136 qwords (50,176 B) and 4 × 128 B descriptors. Position and UV banks are aligned, the renderer queues work, then VIF1 drains and GS FINISH precedes reuse. The check build hashes positions across the fence and checks each STQ. CPU geometry is copied out of the drive buffer only after the nonblocking poll and data cache invalidation. The two banks retain independent canaries.

VRAM is separate. Two 448 × 448 × 4 pixel color buffers occupy 1,605,632 B before GS allocation granularity. A 32-bit storage allowance for depth is 802,816 B. The only additional image is 64 × 64 × 4 = 16,384 B with no CLUT or mip chain. The EE texture builder passes its existing storage to TextureData. No normals or lighting are streamed. The renderer already owns the framebuffer allocations. Existing ROM CDVD and pad services use IOP resources, not included in EE totals. No custom IRX, worker or additional IOP page cache is allocated. Internal ROM module heap and DMA scratch were not independently metered.

The delayed writer is a separate instrumented binary. Its fixed 10,485,760 B recorder is absent from both the disc executable and the historical comparison. It is never used for residency. The following full process estimates include all diagnostic bytes.

## Real and diagnostic process peaks

| Program | LOAD | Heap-peak | Stack | Peak-with-stack |
|---|---|---|---|---|
| time | 4,644,140 | 1,491,668 | 131,072 | 6,266,880 |
| check | 4,637,484 | 1,260,756 | 131,072 | 6,029,312 |
| deferred | 15,129,900 | 1,204,948 | 131,072 | 16,465,920 |
