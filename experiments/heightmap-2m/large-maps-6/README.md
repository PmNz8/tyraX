# H2 large maps 6 · native terrain integration

This isolated study extends [corrected D2](../large-maps-5/FINDINGS.md) on PR #13 at 916efa70f482d380598ce5ebaf5dd5c67435b15a. The four final binaries refer to guest sources a38189a92314cdc67d168d67e7854b90d39b0ba7. Verified all 347 package entries and compared every stage 5 file with the checkout. The main validation ELF reproduced the same 1,056 ordered observations and byte-identical check dump on PCSX2. [Preflight](results/preflight.json) records the new clock comparison and all four external source hashes. GitHub release 475565552, tag h2-large-maps-master-1, still has the matching asset 856443757.

[The study design](plan.json) holds constant the map, M1, full ladder, observer, 51 slots and camera. [Input generation](inputs.py) checked identical source keys, phases, grid and pose at all three limits for the 321-step walk. The 21-step test4500 subset is for screening alone. Valley is reserved for final qualification. Timing and validation use separate builds through [the original EE infrastructure](bench6.py). No shared engine changes.

The second track will use a native request queue, actual disc pages and player decisions. Replay timings alone do not qualify that integration. No physical PS2 measurement is available.

## Selection

One finalist (mode 12, Both) combines a guarded classification and direct writes, faster normalized bounds and exact coincident samples, and four per-grid envelope ranges (6,144 B). The 21-step pressure screen averaged 10.625 ms in D2, 8.901 in Emit, 10.630 in Bounds, 10.289 in List and 8.550 together. Bounds instead targets cold construction. On the full inputs, mean service at 7168 / 4500 / 3000 fell from 8.357 / 10.712 / 9.756 ms to 6.691 / 8.511 / 7.630 ms. Cold near still averaged 12.824 ms. All 2,120 native checks matched D2 in stream CRC, count, contact and seam count. This includes the overlapping screen. Build hashes address files inside [the guest source archive](results/ee-sources.zip). Screen binaries are rebuildable. Full validation and timing binaries are retained.

The DVD probe mounts the same 1,481,896,960 B pages file through the PS2SDK sector API, resolving the root directory during mount. The first and last pages were read successfully on PCSX2. This only tests the transport.
