# EE ownership and overhead

Static and linked quantities are from the actual executable and linker map. Private BSS excludes the two shared renderer objects. Heap growth is the entire high-water above renderer initialization including free arena bytes. Retain the full engine reservation.

## Seven reversals, minimal builds

| Owner | Stage7 | Stage8 | Change |
|---|---|---|---|
| base | 66564 | 66564 | 0 |
| drive | 20544 | 20544 | 0 |
| heapGrowth | 466944 | 471040 | 4096 |
| linked | 154538 | 164886 | 10348 |
| links | 4636 | 4628 | -8 |
| otherBss | 2496 | 1856 | -640 |
| otherMaterial | 1984 | 1344 | -640 |
| pad | 512 | 512 | 0 |
| planner | 17644 | 17652 | 8 |
| positions | 344192 | 344192 | 0 |
| recorder | 0 | 0 | 0 |
| residency | 6144 | 6144 | 0 |
| shared | 1710638 | 1710638 | 0 |
| slots | 864960 | 864960 | 0 |
| surface | 27784 | 27784 | 0 |
| tiles | 432 | 432 | 0 |
| uv | 344064 | 344064 | 0 |
| runtimeCharge | 4034076 | 4047240 | 13164 |
| margin | 465251 | 452087 | -13164 |
| process | 5128192 | 5144576 | 16384 |

## Per-executable verification

| Run | LOAD | Heap0 | HeapMax | Growth | Recorder | Process | StackProbe | Simultaneous | SimultaneousHeap | Log-µs | Service | Over | Work |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dvd/flight-1 | 4309292 | 233172 | 679636 | 446464 | 0 | 5120000 | 3136 | 24 | 679636 | 1.7795 | 7.1624 | 0 | 3809737245 |
| dvd/texture | 4309292 | 233172 | 626388 | 393216 | 0 | 5066752 | 3136 | 18 | 618196 | 1.2067 | 5.8009 | 0 | 2130488331 |
| dvd/turns | 4309292 | 233172 | 704212 | 471040 | 0 | 5144576 | 3136 | 455 | 704212 | 2.1078 | 8.7205 | 73 | 943325497 |
| heap/turns | 4308524 | 229844 | 704980 | 475136 | 0 | 5144576 | 3136 | 455 | 704980 | 10.0530 | 8.7893 | 78 | 2566313254 |
| final/blind | 15843884 | 232916 | 679380 | 446464 | 11534336 | 16654336 | 3232 | 18 | 679380 | 25.8082 | 8.2262 | 0 | 3678986348 |
| final/fault | 15843884 | 232916 | 634324 | 401408 | 11534336 | 16609280 | 3232 | 17 | 634324 | 24.1957 | 4.1754 | 0 | 2790345285 |
| final/flight-1 | 15843884 | 232916 | 683476 | 450560 | 11534336 | 16658432 | 3232 | 24 | 683476 | 25.8701 | 7.2195 | 0 | 3809737245 |
| final/flight-2 | 15843884 | 232916 | 683476 | 450560 | 11534336 | 16658432 | 3232 | 24 | 683476 | 25.9032 | 7.2084 | 0 | 1338418924 |
| final/flight-3 | 15843884 | 232916 | 683476 | 450560 | 11534336 | 16658432 | 3232 | 24 | 683476 | 25.8701 | 7.2283 | 1 | 3809737245 |
| final/holdout | 15843884 | 232916 | 671188 | 438272 | 11534336 | 16646144 | 3232 | 21 | 662996 | 26.1087 | 7.7570 | 1 | 3038954531 |
| final/holdout-2 | 15843884 | 232916 | 671188 | 438272 | 11534336 | 16646144 | 3232 | 21 | 662996 | 26.1119 | 7.7817 | 0 | 3281641233 |
| final/pivot | 15843884 | 232916 | 667092 | 434176 | 11534336 | 16642048 | 3232 | 18 | 617940 | 24.7869 | 6.2204 | 0 | 1026718118 |
| final/pressure | 15843884 | 232916 | 662996 | 430080 | 11534336 | 16637952 | 3232 | 18 | 613844 | 25.6321 | 6.4768 | 0 | 2354782545 |
| final/speed120-1 | 15843884 | 232916 | 671188 | 438272 | 11534336 | 16646144 | 3232 | 21 | 671188 | 25.3658 | 8.1460 | 1 | 4153653139 |
| final/speed120-2 | 15843884 | 232916 | 671188 | 438272 | 11534336 | 16646144 | 3232 | 21 | 671188 | 25.3658 | 8.2168 | 1 | 4153653139 |
| final/speed20-1 | 15843884 | 232916 | 650708 | 417792 | 11534336 | 16625664 | 3232 | 20 | 650708 | 26.1829 | 6.2526 | 0 | 3242496543 |
| final/speed20-2 | 15843884 | 232916 | 650708 | 417792 | 11534336 | 16625664 | 3232 | 20 | 650708 | 26.1829 | 6.2367 | 0 | 3242496543 |
| final/speed20-3 | 15843884 | 232916 | 650708 | 417792 | 11534336 | 16625664 | 3232 | 20 | 650708 | 26.1829 | 6.3154 | 0 | 3242496543 |
| final/speed40-1 | 15843884 | 232916 | 650708 | 417792 | 11534336 | 16625664 | 3232 | 20 | 650708 | 26.0142 | 6.8553 | 0 | 2856478019 |
| final/speed40-2 | 15843884 | 232916 | 650708 | 417792 | 11534336 | 16625664 | 3232 | 20 | 650708 | 26.0039 | 6.8870 | 0 | 1630966118 |
| final/speed40-3 | 15843884 | 232916 | 650708 | 417792 | 11534336 | 16625664 | 3232 | 20 | 650708 | 26.0142 | 6.9479 | 0 | 2856478019 |
| final/speed76-1 | 15843884 | 232916 | 675284 | 442368 | 11534336 | 16650240 | 3232 | 23 | 675284 | 25.7424 | 7.6088 | 0 | 244927318 |
| final/start | 15843884 | 232916 | 634324 | 401408 | 11534336 | 16609280 | 3232 | 18 | 609748 | 25.2613 | 5.3078 | 1 | 1856595624 |
| final/texture | 15843884 | 232916 | 626132 | 393216 | 11534336 | 16601088 | 3232 | 18 | 617940 | 24.7092 | 5.9053 | 0 | 2130488331 |
| final/traverse-1 | 15843884 | 232916 | 638420 | 405504 | 11534336 | 16613376 | 3232 | 18 | 617940 | 26.4488 | 5.8386 | 0 | 701493553 |
| final/traverse-2 | 15843884 | 232916 | 638420 | 405504 | 11534336 | 16613376 | 3232 | 18 | 617940 | 26.4801 | 5.8197 | 0 | 2609055098 |
| final/traverse-3 | 15843884 | 232916 | 638420 | 405504 | 11534336 | 16613376 | 3232 | 18 | 617940 | 26.4488 | 5.8852 | 0 | 701493553 |
| final/turns | 15843884 | 232916 | 708052 | 475136 | 11534336 | 16683008 | 3232 | 455 | 708052 | 12.8464 | 8.8176 | 113 | 182450716 |
| final/turns-2 | 15843884 | 232916 | 708052 | 475136 | 11534336 | 16683008 | 3232 | 455 | 708052 | 12.8141 | 8.8111 | 100 | 457931418 |
| final/walk3000 | 15843884 | 232916 | 581076 | 348160 | 11534336 | 16556032 | 3120 | 18 | 581076 | 25.5825 | 6.7228 | 0 | 3837677600 |
| final/walk4500 | 15843884 | 232916 | 622036 | 389120 | 11534336 | 16596992 | 3120 | 18 | 613844 | 25.6441 | 7.7330 | 0 | 1095897629 |
| check/blind | 15843180 | 229524 | 663700 | 434176 | 11534336 | 16637952 | 3312 | 18 | 663700 | 791.1828 | 25.6412 | 212 | 2811424398 |
| check/fault | 15843180 | 229524 | 622740 | 393216 | 11534336 | 16596992 | 3312 | 17 | 622740 | 388.5709 | 10.1085 | 220 | 3020017044 |
| check/flight-1 | 15843180 | 229524 | 663700 | 434176 | 11534336 | 16637952 | 3312 | 33 | 663700 | 535.5791 | 19.1625 | 800 | 3932539694 |
| check/holdout | 15843180 | 229524 | 675988 | 446464 | 11534336 | 16650240 | 3312 | 29 | 659604 | 409.5986 | 21.3659 | 800 | 3951364715 |
| check/pivot | 15843180 | 229524 | 635028 | 405504 | 11534336 | 16609280 | 3312 | 18 | 618644 | 654.7999 | 14.5588 | 180 | 2991620263 |
| check/pressure | 15843180 | 229524 | 651412 | 421888 | 11534336 | 16625664 | 3488 | 18 | 614548 | 296.3872 | 17.1277 | 403 | 13043762 |
| check/speed120-1 | 15843180 | 229524 | 663700 | 434176 | 11534336 | 16637952 | 3312 | 25 | 663700 | 1168.1955 | 26.6867 | 145 | 1673514796 |
| check/speed20-1 | 15843180 | 229524 | 635028 | 405504 | 11534336 | 16609280 | 3312 | 22 | 635028 | 399.2313 | 16.1911 | 1168 | 699225794 |
| check/speed40-1 | 15843180 | 229524 | 647316 | 417792 | 11534336 | 16621568 | 3312 | 22 | 647316 | 467.8343 | 18.7579 | 583 | 17614768 |
| check/speed76-1 | 15843180 | 229524 | 663700 | 434176 | 11534336 | 16637952 | 3312 | 23 | 663700 | 554.2504 | 22.4250 | 280 | 4195627649 |
| check/traverse-1 | 15843180 | 229524 | 635028 | 405504 | 11534336 | 16609280 | 3312 | 18 | 618644 | 192.3839 | 14.2146 | 2450 | 1584835715 |

## Allocator census on the long route

| Phase | Live | Free | Arena | Entries | Box-storage | Unused-vector-bytes | Packet-storage |
|---|---|---|---|---|---|---|---|
| engine | 203484 | 26360 | 229844 | 0 | 0 | 0 | 0 |
| drive | 203964 | 25880 | 229844 | 0 | 0 | 0 | 0 |
| material | 220748 | 9096 | 229844 | 0 | 0 | 0 | 0 |
| grids | 414284 | 3976 | 418260 | 0 | 0 | 0 | 0 |
| files | 414332 | 3928 | 418260 | 0 | 0 | 0 | 0 |
| end | 621772 | 83208 | 704980 | 21 | 124308 | 264 | 50812 |
| high | 677004 | 27976 | 704980 | 32 | 177676 | 0 | 50812 |
| live | 687756 | 17224 | 704980 | 32 | 187532 | 0 | 50812 |

Process is the sum of LOAD, heap peak and the 131,072 B main stack. The stack probe covers 112 KiB. Simultaneous requires installation, pending read, grid construction and submitted geometry in the same update. The 51 slots cost 864,960 B. The 20,480 B staging area is inside the drive and is never sampled. All three arrays for 192 grids are reserved up front. Grid capacity and packet allocations are inside the heap charge. The box and packet census is a separate run. Storage in that table is already included in live bytes.

The single position bank and STQ stream stay borrowed until drain and GS alignment. A 160 B row expansion is local to the stack and is never submitted. A larger bag reduces the number of descriptors, changes renderer allocations and leaves the maximum VU package unchanged. The two loggers reserve 11 MiB each in separate guests. Validation adds work and witness output. Only timed runs feed the service table. Texture replays share a fixed input step for the recorder comparison. Disc boot runs manual control separately.

VRAM allowances are 1,605,632 B for two 448² RGBA targets, 802,816 B for depth and 16,384 B for texture before page rounding. No added IOP module or page cache. Internal ROM, driver heap and device scratch use were not measured. The whole-EE number excludes OS memory.
