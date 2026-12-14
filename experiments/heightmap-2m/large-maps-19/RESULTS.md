# Talon PLAY-Q · Stage 19 results

**Keep the hunting loop.** It added 0.255 ms to mean service and 0.247 ms to P99 on the selected Rush courses. The ordinary DVD ran in PCSX2 2.8.2 at native resolution with nominal EE and optical timing. Physical PS2 timing is unverified. In particular, the most demanding camera turns leave little headroom.

## Selection

Testing a single possible home with a 3 m terrain span limit left many slopes empty. On 64 spaced Rush pages, 44.0% of interior sample points had a potential mammal within 48 m. Five candidates reached 59.6%. Testing local triangle gradients instead reached **87.1%** with 6,538 homes. Removing the density gates raised coverage to 91.7% at 11,705 homes. Talon keeps the gates. The percentages describe potential homes in a sample, before visibility or hunting.

Low circling birds alone left high flights empty. A second 128 m grid adds wide arcs at 73–88 m above the local anchor. Earlier trials also showed that transparent trees could hide nearby bodies through depth writes. The final pass sends animals before the cutaway vegetation. Baking palette colours and poses avoided a new GS texture allocation.

## Matched routes

One campaign used 25 full and 6 terrain-only cases. The Rush column comes from the same archived route settings and visible phase of each case. This selection weights the hardest views more heavily than the complete stage 18 campaign. Counts can differ slightly when the panel clears on a different step. The table keeps every visible frame after fixed preroll. Times in ms measure service before the presentation wait. Late means service over 1001/60 ms. Lost counts missed periods from actual flip intervals.

| Sample | Version | Frames | Mean | P95 | P99 | Max | Late / lost |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full game | Rush | 24,610 | 8.758 | 13.251 | 14.516 | 36.568 | 1 / 2 |
| Full game | Talon | 24,610 | 9.013 | 13.518 | 14.763 | 16.195 | 0 / 0 |
| ≥50 trees, buildings, ≥6,400 terrain triangles | Rush | 2,307 | 11.571 | 14.577 | 15.059 | 15.907 | 0 / 0 |
| Same criteria | Talon | 2,305 | 11.833 | 14.829 | 15.282 | 16.195 | 0 / 0 |
| Four canopy turns | Rush | 3,175 | 11.974 | 14.675 | 15.236 | 15.985 | 0 / 0 |
| Four canopy turns | Talon | 3,175 | 12.221 | 14.945 | 15.538 | 16.195 | 0 / 0 |
| Terrain | Rush | 8,479 | 6.682 | 9.210 | 9.825 | 16.580 | 0 / 0 |
| Terrain | Talon | 8,479 | 6.721 | 9.264 | 9.812 | 16.382 | 0 / 0 |

- Of the heavy Talon frames, 1,714 also drew wildlife. Their P99 was 15.147 ms. Direct wildlife work including HUD submission averaged 0.110 ms across the full sample, P99 0.258 ms. The total comparison also includes changes in synchronization. No wildlife or flora packet limit was hit.
- The other 3,002 full-scene steps include fixed preroll and loading. Rush recorded 27 late / 28 lost and Talon 31 / 32. The only invalid read in Talon was the deliberate fault case. The archived Rush spike at `warpturn-q1` step 333 did not recur. This does not establish a general fix.
- Terrain exceeded 10 ms in 60 Rush and 54 Talon visible steps. Both had a large end-of-frame wait at `marketspin-q1-ground` step 265. The inherited stress and forest-turn G95 exceptions remain open. No terrain thresholds changed.
- A visual review found that a seed-dependent sign could reverse the model while the path advanced. Only facing and banking changed after the campaign. The final two targeted checks, separate from the table, reached P99 15.693 ms on `woodpass-q1` and 15.213 ms on `spokes-q1`, peak 16.221 ms. Across 1,597 visible frames there were zero late or lost periods. Captures used separate runs.

[Per-case results](comparison.csv) include both populations, the two `Facing` checks and gameplay probes. [Hunt events](hunts.csv) include the previous and current frame's energy. A tick is 1/1024 s.

## State and actual disc

A hare, boar and gull each retained their identity across the approach LOD change. One boar was caught at 40 m/s and another attempt at zero energy restored 42 units. A raven was caught at 81 m flight height. A distant tap gave no credit. Landing at zero, walking and resuming full speed worked. After replacing both the local slot and the habitat page, returning early gave no second catch. In a separate real-time cooldown trial, the same hare returned after 86,017 active ticks and could be caught again.

On the final ordinary DVD, without HostFS or an ELF override, controller inputs caught a gull at 9.5 m and a hare at 7.5 m. The dragon landed, walked, resumed fast flight, climbed and orbited. Completed PLAY-Q windows covered 1,014 steps, peak service 13.368 ms, zero late, lost or invalid and queue depth at most 7 of 32. A clean rebuild matched both ELF and ISO byte-for-byte by SHA-256 and booted from the rebuilt disc.

## Memory and streaming

The release load segment grew by 180,224 B to 9,306,124 B. Counting the 131,072 B stack and Rush's conservative 770,036 B heap allowance gives **10,207,232 B** (9.73 MiB) out of 20 MiB net, leaving the separate 8 MiB reserve untouched. Diagnostic buffers are excluded. GS high water stayed at 3,281,920 B, leaving 891 KiB. The inherited terrain base stays at 4,188,909 of 4,499,327 B.

The disc grew 59 sectors (120,832 B). The 97,368 B pose library is in the executable. PAGES.BIN starts at LBA 2481. Each full visible population started 255 reads for 5,928,960 B. The world stream is reused intact, with no wildlife reads or extra page slots. Occlusion by scenery, simplified circling, near LOD changes, and session-only catches remain limitations.
