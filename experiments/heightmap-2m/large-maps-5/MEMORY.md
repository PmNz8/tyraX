# Memory decision

**Pass for the specified 51-slot comparison. Full streaming integration remains unqualified.** The maximum capacities and the 1,710,638 B engine reservation are unchanged. The savings come from the physical representation. The same two banks coexist before, during and after a handoff. No overlap discount, reduction in resident slots or removal of synchronization is assumed.

## Comparable terrain and adapter data

| Item in bytes | C1 | D2 | Lifetime and evidence |
|---|---:|---:|---|
| Two guarded banks | 1,376,512 | 688,384 | Each D2 bank is 21,504 × 16 plus two 64 B canaries. Both stay allocated and aligned to 64 B |
| Tile scratch | 141,912 | 432 | 657 × 216 becomes one retained contact tile and one transient leaf on EE |
| Rest of the pool | 47,976 | 52,240 | D2 includes planner 24,440, Surface 21,640, 192 × (8 B mark, 20 B node, 4 B pointer) and 16 B alignment |
| Pool subtotal | 1,566,400 | 741,056 | Static, reported by the guest and the map |
| Height, lo, hi heap | 191,232 | 191,232 | 192 grids × three vectors × 332 usable bytes for 81 binary32 values per vector |
| Base | 66,564 | 66,564 | 129² heights, live even when packed into replay |
| Source capacity | 868,224 | 868,224 | 51 × 17,024, including 124 B per 16,900 B payload for alignment and bookkeeping |
| Converted positions | 344,064 | 0 | The D2 bank is the actual Vec4 source |
| Adapter | 2,316 | 2,316 | Bags 2,128, info 48, paint 12, model 64, color 16, camera vectors 48 |
| **Terrain data** | **3,038,800** | **1,869,392** | All capacities coexist at transition peak and stay allocated in steady use |
| Engine | 1,710,638 | 1,710,638 | Carry over the complete fixed reservation |
| **Projected total** | **4,749,438** | **3,580,030** | **1,169,408 B saved** |
| Margin to 4,499,327 | −250,111 | +919,297 | Same formula as [stage 4](../large-maps-4/EE_METHOD.md) |

The Surface contains the frame-local visibility table (849 × 4) and the pressure index (194 × 4). The pool increase from P to D2 is 768 B after alignment. The 576 heap allocations reserve capacity before the first tick. The two sides of the morph use the same persistent grid state. The current and previous emitted meshes never share a mutable position bank. Four live packets hold 3,136 qwords (50,176 B) plus four 128 B descriptors. They are part of the renderer allocations. The renderer and static pipeline objects themselves occupy 8,704 and 19,840 B. Their existing engine reservation stays intact.

## Allowances beyond that comparison

A second planning estimate charges the more expensive **valley** allocator result. It covers implementation overhead even when transient renderer costs cannot be split from the probe. It does not claim that a native DVD scheduler exists.

| D2 planning item | Bytes |
|---|---:|
| Pool including scratch, metadata and both banks | 741,056 |
| Base rounded to 64 B, all slots, adapter rounded per block | 66,624 + 868,224 + 2,496 |
| Grid allocation allowance, 352 per vector including allocator slack | 202,752 |
| Entire observed increase after preparation, valley | 1,018,580 − 400,084 = 618,496 |
| **Subtotal at peak** | **2,499,648** |
| Additional host policy provisions | 108,608 |
| Engine reserve | 1,710,638 |
| **Data, engine and policy** | **4,318,894** |
| With the historical 98,304 B code and stack provision | **4,417,198** |

The 108,608 B are the original levels 4,096, history 9,216, request 25,088, staging 63,168, retirement 6,272 and extra 768. These allowances are visible in every standard [host trace](results/pc/raw). Bounds, queues inside the native pool, commands in the post-preparation allocator charge and bank storage are each provisioned once. The high-water increase includes file and renderer transients, allocator rounding and fragmentation. It is an allowance based on observed growth, not a live-object measurement or a hard upper bound. Reuse of heap blocks makes the change in high water different from a sum of object sizes. The matched R to P screen raised process heap high water from 612,628 to 711,636 B. That increase is already covered by the larger charge.

A stricter sensitivity check replaces the historical code and stack provision. The main timing object contributes 128,329 linked bytes outside BSS and the replay, including the harness and read-only data. Charging all of this leaves 52,104 B for private stack or further growth. There is no new thread, private stack or explicit scratchpad reservation. If a port additionally had to allocate the **entire** 131,072 B main stack on top of that, the result would be **4,578,295 B**, 78,968 B over. This is a separate ownership scenario. Do not promise that integration fits until shared engine, renderer and stack ownership is measured.

## Whole executable

| Item in bytes | Archived C1 | Matched C | D2 main check | D2 main time | D2 valley time |
|---|---:|---:|---:|---:|---:|
| Embedded replay | 1,839,312 | 2,477,152 | 2,477,152 | 2,477,152 | 2,163,008 |
| LOAD including BSS | 6,370,156 | 6,911,340 | 5,847,596 | 5,763,244 | 5,449,004 |
| Heap high water | 666,772 | 637,588 | 845,268 | 864,084 | 1,018,580 |
| **Break − 0x100000 + 131,072** | **7,168,000** | **7,680,000** | **6,823,936** | **6,758,400** | **6,598,656** |

In D2 main time, the stripped ELF is 5,046,856 B. The LOAD includes 1,961,768 B of text, 19,408 VU text, 2,580,168 read-only data and 993,836 BSS. The replay contains the base, 124 immutable payloads (2,095,600 B) and 314,988 B of headers, states, readiness lists and padding. It exposes at most 22 ready payloads at once, with up to 51 resident on the host. A full-size runtime base and 51 slots remain in both projections above. No credit is taken for limited replay exposure.

Main time heap marks are 167,764 → 229,204 → 401,236 → 864,084 before init, after renderer, after pools and at peak. Maxima by sweep are 847,700 / 864,084 / 864,084 / 864,084. The first 864,084 reading occurs in recovery at tick 148 of pass 2. Valley records 940,756 / 1,002,196 / 1,018,580 / 1,018,580. Last-pass plateaus are evidence for these runs only. The sampled main time stack depth below entry is 1,312 B. The compiler reports a 1,312 B sequence frame and 160 B and 112 B emit variants along a hierarchy of at most eight levels. This excludes unobserved third-party and interrupt depth, so the complete SDK main stack is included for each executable. OS/IOP, GS VRAM, host output and emulator allocations lie outside EE application memory.

[All receipts and peaks](results/ALLOCATIONS.md) · [Object, stack and helper evidence](results/audit.json) · [Main load layout](results/native/D2-all-time/build.json)
