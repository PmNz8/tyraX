# Resident memory and measurement costs

All quantities are bytes unless indicated. The shipping executable is measured with scripted controls and minimal counters. The same executable boots the disc. Renderer and pipeline objects are excluded from private BSS. The renderer initialization high-water is subtracted once. The historical shared reservation is then retained in full. Every static byte of the guest translation unit, including its private code and data, is accounted for.

## Charge by owner

| Owner | Control-min | DVD | Delta |
|---|---|---|---|
| positions | 688384 | 344192 | -344192 |
| planner | 24440 | 17644 | -6796 |
| surface | 27784 | 27784 | 0 |
| tiles | 432 | 432 | 0 |
| links | 4624 | 4636 | 12 |
| slots | 864960 | 864960 | 0 |
| drive | 20544 | 20544 | 0 |
| residency | 6144 | 6144 | 0 |
| uv | 344064 | 344064 | 0 |
| otherMaterial | 1984 | 1984 | 0 |
| pad | 512 | 512 | 0 |
| recorder | 0 | 0 | 0 |
| otherBss | 2496 | 2496 | 0 |
| base | 66564 | 66564 | 0 |
| linked | 146490 | 154538 | 8048 |
| heapGrowth | 1245184 | 466944 | -778240 |
| shared | 1710638 | 1710638 | 0 |
| runtimeCharge | 5155244 | 4034076 | -1121168 |
| margin | -655917 | 465251 | 1121168 |
| process | 6250496 | 5128192 | -1122304 |

The matched control contains 21,700 updates. The finalist continues to 23,700 for the seventh reversal and reached its final arena size at absolute step 233 including preparation. The stage 6 delivery charged 5,172,252 B. Control-min removes live playback logging and retains both banks. Grid buffers reserve 191,232 usable heap bytes across 576 vectors from initialization. The 20,480-byte staging area is inside the drive. It cannot provide resident samples. The recorded simultaneous condition requires an install, an outstanding request, new grids and submitted triangles in one update. The high-water at those observations already includes the fixed grid reservation on the heap.

## Process, heap and instrumentation

| Arm | Route | Steps | LOAD | Heap0 | HeapMax | Growth | LogBytes | PeakWithStack | StackUsed | Joined | JoinedHeap | Log-us | Work | Mean-ms | Over |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| controlMin | long | 21700 | 4642860 | 231380 | 1476564 | 1245184 | 0 | 6250496 | 3120 | 387 | 1476564 | 2.1028 | 3027437508 | 10.6159 | 19397 |
| controlMin | texture | 320 | 4642860 | 231380 | 1206228 | 974848 | 0 | 5980160 | 3120 | 18 | 796628 | 1.2078 | 2130488331 | 7.8453 | 51 |
| control | texture | 320 | 16179756 | 232916 | 1203668 | 970752 | 11534336 | 17514496 | 3120 | 18 | 798164 | 26.2700 | 2130488331 | 7.8645 | 51 |
| control | turns | 23700 | 16179756 | 232916 | 1482196 | 1249280 | 11534336 | 17793024 | 3120 | 422 | 1482196 | 16.9226 | 812412642 | 10.6276 | 21207 |
| control | long | 21700 | 16179756 | 232916 | 1482196 | 1249280 | 11534336 | 17793024 | 3120 | 387 | 1482196 | 16.9614 | 2818409015 | 10.6662 | 19709 |
| control | flight-1 | 800 | 16179756 | 232916 | 1031636 | 798720 | 11534336 | 17342464 | 3120 | 26 | 949716 | 28.0571 | 4014612998 | 9.1053 | 121 |
| controlHeap | long | 21700 | 4643884 | 230356 | 1487828 | 1257472 | 0 | 6262784 | 3120 | 387 | 1487828 | 13.6351 | 295016781 | 10.6776 | 19789 |
| dvd | texture | 320 | 4299820 | 230356 | 619476 | 389120 | 0 | 5050368 | 3120 | 18 | 603092 | 1.2034 | 2130488331 | 6.3547 | 3 |
| dvd | turns | 23700 | 4299820 | 230356 | 697300 | 466944 | 0 | 5128192 | 3120 | 455 | 697300 | 2.1007 | 230612097 | 10.0862 | 13628 |
| final | texture | 320 | 15836716 | 231892 | 621012 | 389120 | 11534336 | 16588800 | 3120 | 18 | 604628 | 26.0059 | 2130488331 | 6.4457 | 4 |
| final | turns | 23700 | 15836716 | 231892 | 694740 | 462848 | 11534336 | 16662528 | 3120 | 455 | 694740 | 14.3037 | 1298573885 | 10.1149 | 14159 |
| final | flight-1 | 800 | 15836716 | 231892 | 666068 | 434176 | 11534336 | 16633856 | 3120 | 24 | 666068 | 27.3502 | 3139425845 | 8.0413 | 3 |
| final | start | 220 | 15836716 | 231892 | 625108 | 393216 | 11534336 | 16592896 | 3120 | 18 | 596436 | 26.4929 | 1856595624 | 5.8823 | 1 |
| final | pressure | 460 | 15836716 | 231892 | 661972 | 430080 | 11534336 | 16629760 | 3120 | 18 | 600532 | 26.9995 | 2354782545 | 7.0746 | 21 |
| final | fault | 430 | 15836716 | 231892 | 625108 | 393216 | 11534336 | 16592896 | 3120 | 17 | 616916 | 25.5120 | 2790345285 | 4.5492 | 1 |
| final | traverse-1 | 2450 | 15836716 | 231892 | 625108 | 393216 | 11534336 | 16592896 | 3120 | 18 | 604628 | 27.9139 | 701493553 | 6.3927 | 0 |
| heap | turns | 23700 | 4301100 | 233172 | 696020 | 462848 | 0 | 5128192 | 3120 | 455 | 696020 | 10.1783 | 2441064235 | 10.1118 | 14110 |
| check | flight-1 | 800 | 15829548 | 230868 | 640468 | 409600 | 11534336 | 16601088 | 3120 | 36 | 640468 | 424.1738 | 2815956421 | 20.0098 | 800 |
| check | traverse-1 | 2450 | 15829548 | 230868 | 628180 | 397312 | 11534336 | 16588800 | 3120 | 18 | 603604 | 181.2192 | 3151969458 | 14.8361 | 2450 |
| check | fault | 430 | 15829548 | 230868 | 624084 | 393216 | 11534336 | 16584704 | 3120 | 17 | 615892 | 389.8330 | 3020017044 | 10.5272 | 227 |
| check | pressure | 460 | 15829548 | 230868 | 640468 | 409600 | 11534336 | 16601088 | 3120 | 18 | 603604 | 350.0064 | 3840525263 | 17.6321 | 404 |
| sites | turns | 23700 | 4498220 | 232660 | 695508 | 462848 | 0 | 5324800 | 3120 | 455 | 695508 | 10.3250 | 3755349909 | 10.1441 | 14762 |

## Allocator snapshots

| Arm | Phase | Live | Free | Arena | Entries | Box-storage | Spare-vector-elements-B | Packet-storage |
|---|---|---|---|---|---|---|---|---|
| controlHeap | engine | 203484 | 26872 | 230356 | 0 | 0 | 0 | 0 |
| controlHeap | drive | 203964 | 26392 | 230356 | 0 | 0 | 0 | 0 |
| controlHeap | material | 220748 | 9608 | 230356 | 0 | 0 | 0 | 0 |
| controlHeap | grids | 414284 | 4488 | 418772 | 0 | 0 | 0 | 0 |
| controlHeap | files | 414332 | 4440 | 418772 | 0 | 0 | 0 | 0 |
| controlHeap | end | 911660 | 576168 | 1487828 | 46 | 172220 | 432 | 50812 |
| controlHeap | high | 1328236 | 159592 | 1487828 | 48 | 190892 | 384 | 50812 |
| controlHeap | live | 1354172 | 121368 | 1475540 | 48 | 196012 | 384 | 50812 |
| heap | engine | 203484 | 29688 | 233172 | 0 | 0 | 0 | 0 |
| heap | drive | 203964 | 29208 | 233172 | 0 | 0 | 0 | 0 |
| heap | material | 220748 | 12424 | 233172 | 0 | 0 | 0 | 0 |
| heap | grids | 414284 | 3208 | 417492 | 0 | 0 | 0 | 0 |
| heap | files | 414332 | 3160 | 417492 | 0 | 0 | 0 | 0 |
| heap | end | 619148 | 76872 | 696020 | 32 | 120844 | 768 | 50812 |
| heap | high | 682076 | 13944 | 696020 | 48 | 180780 | 384 | 50812 |
| heap | live | 683852 | 3976 | 687828 | 48 | 182220 | 384 | 50812 |

High and live correspond to the first observed arena peak and largest observed live heap after flips. These can be different steps. Box and packet storage are included in live bytes. Free space in the arena is charged. The drive, material, grid and file boundaries increase live heap by 480, 16,784, 193,536 and 48 B on both census runs. The 191,232 B usable capacity is inside the grid increase. Later growth includes renderer structures and allocator overhead. The 11 MiB observation buffer cannot serve media requests. Allocation tracing uses a separate pair of 8,192-entry tables totalling 196,608 B, already inside its LOAD.

## Caller samples at peak live heap

| Arm | Step | Live | Classified | Unknown | Replacements | Unmatched-frees | Cached-copies |
|---|---|---|---|---|---|---|---|
| allocation | 979 | 1025452 | 1016076 | 9376 | 0 | 0 | 261056 |
| leaseSites | 231 | 625404 | 618652 | 6752 | 0 | 0 | 0 |
| sites | 225 | 683852 | 676804 | 7048 | 0 | 0 | 0 |

See [baseline](allocation/flight-1/allocation.json), [borrowed flight](leaseSites/flight-1/allocation.json) and [final long run](sites/turns/allocation.json). The site probe samples live usable blocks. Generic aligned allocations remain generic. No subtraction for unknown bytes. Site, census and arena samples are separate runs and must never be added together.

The fixed 320-step workload and preparation share one digest across all four binaries, including triangles, active count, installed ID and admission reason. The digest is a workload check, not a vertex CRC. Guest-clock long runs have total requested and accepted distances within one millimetre, one denial, seven turns and 1,150 installations with both finalist loggers. Their digests differ. Use timed rows for tails and minimal summaries for the aggregate perturbation. Record time covers post-flip accounting and excludes the final file dump. Validation also hashes vertices and reads them back. Its time is ineligible.

Process peak is LOAD plus heap high-water plus the full 131,072 B stack reservation. The main-thread watermark scans a 112 KiB probe. The whole-EE envelope excludes OS memory. The automated player uses the scripted path. The pad is connected on the separate boot smoke test. VRAM has two 448 by 448 RGBA buffers (1,605,632 B), a depth allowance of 802,816 B and 16,384 B of texture before page rounding. No additional IOP cache or custom module. The ROM drive and pad service heaps and internal DMA scratch were not independently measured.
