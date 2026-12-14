# Lark timing and listening results

Keep the resident mix with asynchronous dispatch. It adds 0.009 ms to mean full-scene service on the original routes, leaves the optical schedule intact and keeps the heavy turns inside one presentation period. There was one additional missed period on the extended low pass.

## Matching flights

PCSX2 2.8.2, nominal EE clock, no cycle skip, normal CDVD timing, native 448 × 448. Measurements use the game's Count clock at 294,912 ticks/ms and the archived Merlin inputs and traces. One period is 1001/60 ms. Late means service exceeded that threshold. Lost counts missed periods from presentation intervals, including work after service. Preparation and entry are excluded.

| Active steps | Build | Mean ms | P95 | P99 | Max | Late / lost |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original 16,063 | Merlin | 8.619 | 12.968 | 13.908 | 18.009 | 2 / 2 |
| | Lark | 8.627 | 12.986 | 13.949 | 17.928 | 1 / 2 |
| Heavy turns, 1,584 of those | Merlin | 11.667 | 13.976 | 14.459 | 16.455 | 0 / 0 |
| | Lark | 11.696 | 14.052 | 14.458 | 15.184 | 0 / 0 |
| Extra low pass, 3,964 | Merlin | 9.355 | 10.705 | 11.163 | 14.294 | 0 / 0 |
| | Lark | 9.395 | 10.754 | 11.299 | 16.634 | 0 / 1 |
| Total 20,027 | Merlin | 8.764 | 12.656 | 13.829 | 18.009 | 2 / 2 |
| | Lark | 8.779 | 12.692 | 13.871 | 17.928 | 1 / 3 |

[Summary](results/cost.csv) · [Per route](results/routes.csv) · [Incidents](results/events.csv) · [Short repeats](results/prefix.csv)

Both lost periods on the original routes matched Merlin's steps over snow and the ridge. The 2.62 km low pass added one at command 1434. Graphics synchronization took 8.468 ms before the mixer, which took 0.012 ms. There was no read, install or new sound there. Repeating only the first 1,470 commands moved the wait to command 604. At normal emulator pacing both passed, with a 14.553 ms maximum and zero losses. The cause remains open. All original samples stay in the totals.

[World reads](results/stream.csv) matched over 303 requests, 2,777 sectors, 275 installs, 35 evictions, one hold and zero invalid or blocked steps. Mean time to observe completion on the original routes was 83.317 ms for Merlin and 83.315 ms for Lark. The low pass gave 63.106 and 63.108 ms. The unchanged terrain path retains its 10 ms target. Its last [isolated measurement](../large-maps-22/RESULTS.md) exceeded that target at P99.

[Flight state](results/flight.csv) matched for positions, height, modes, orbit, catches and exhaustion. Only `speed40-q1` revealed a step earlier, with a maximum energy difference of 0.00225. All five diagnostic catches submitted exactly one cue on the consume step. The miss case emitted one snap. There were 362 downstroke and membrane pairs, four landings and three launches. In 169 sustained powered strokes the attack began 9–10 frames before peak thrust.

## Audio budget

A [286-step pilot](results/dispatch.csv) with five steady voices cut mean EE mixer work from 0.07386 ms blocking to 0.01135 ms asynchronous. The final stereo mix averaged **0.01199 ms** across 20,027 steps, with P95 0.01727, P99 0.02007 and peak 0.02941 ms. Those values measure the EE update and submission. Acknowledgements averaged 0.05877 ms, P99 0.07247 and max 0.08949 ms in parallel. [Route counters](results/audio.csv) recorded 14,240 batches, 92,020 operations, 2,461 nonzero loop envelope probes, zero busy replies, errors, dropped or deferred events. RPC time includes transport. IOP CPU utilization was unavailable.

| Resource | Lark PLAY-Q |
| --- | --- |
| EE | 9,051,852 B load segments + 782,324 B historical heap allowance + 131,072 B stack = **9,965,248 B**, up 52,544 B. Peak observed heap 759,860 B, up 192 B. |
| GS | 3,281,920 B, unchanged |
| IOP | libsd and ps2snd load segments 12,944 + 7,504 B. Service thread stack 2,048 B. Temporary upload up to 30,720 B. Largest free block 1,666,560 B on both sides of the upload. Total allocator overhead unknown. |
| SPU2 | 24,576 B reserved below the bank, 1,200,128 B samples, 872,448 B above. Core 1 uses 7 continuous + 11 event slots. Six slots on that core and all of core 0 remain unassigned by Lark. Peak reservation 14 in diagnostics and 15 on DVD, including padded tails. |
| DVD | 586 sectors at LBA 2494. World starts at 3080. Total image 1,331,546,112 B, up 1,253,376 B. Module setup and preload took 0.764 s once. |

## Direct DVD playback

[The playable image](results/disc.csv) booted with HostFS disabled and no ELF override. Over 3,219 counted steps it reached all nine modes, 256 m AGL, 39.99 m/s horizontally and −33.99 m/s vertically. There were 33 reads, 31 installs, two stale cancellations, zero invalid pages, a peak post queue of 7/32 and no late or lost periods. Maximum service was 11.729 ms. The one clean rebuild reproduced both binaries byte for byte and booted into audible flight.

[Listen](results/lark-flight.mp3) for the broadening rush, the break in the wing rhythm during the dive and the lower landing thumps. A long hover still has a regular pulse. The 53.76 s stereo source from PCSX2's internal recorder measured −21.3 LUFS integrated, 3.8 LU range and −5.6 dBTP. Neither channel fell below −80 dBFS RMS in any 20 ms window tested after 0.2 s. Matching the two catch attacks against the first reward frames put both within 6 ms in the recording. The external playback backend was disabled. Physical PS2 timing, device latency and speaker balance remain untested.
