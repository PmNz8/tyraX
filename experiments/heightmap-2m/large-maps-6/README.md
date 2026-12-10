# H2 large maps 6 · native terrain integration

**Partial qualification.** The DVD boots directly in PCSX2. The selected EE geometry preserves the matched replay. Integrated walking averages 7.591 ms and flight 9.072 ms. Flight exceeds 10 ms in 14.58% of updates. The expanded allocation charge exceeds the budget by 672,925 B. No physical PS2 result.

[Decision and evidence](FINDINGS.md) · [Play and rebuild](RESUME.md) · [Build map](results/SOURCES.json) · [Native costs](results/B.md) · [RAM](results/MEMORY.md) · [Runtime quality](results/QUALITY.md) · [Profiled walks](results/WALKS.md)

This isolated study extends [corrected D2](../large-maps-5/FINDINGS.md) on PR #13 at 916efa70f482d380598ce5ebaf5dd5c67435b15a. The four final binaries refer to guest sources a38189a92314cdc67d168d67e7854b90d39b0ba7. Verified all 347 package entries and compared every stage 5 file with the checkout. The main validation ELF reproduced the same 1,056 ordered observations and byte-identical check dump on PCSX2. [Preflight](results/preflight.json) records the new clock comparison and all four external source hashes. GitHub release 475565552, tag h2-large-maps-master-1, still has the matching asset 856443757.

[The study design](plan.json) holds constant the map, M1, full ladder, observer, 51 slots and camera. [Input generation](inputs.py) checked identical source keys, phases, grid and pose at all three limits for the 321-step walk. The 21-step test4500 subset is for screening alone. Valley is reserved for final qualification. Timing and validation use separate builds through [the original EE infrastructure](bench6.py). No shared engine changes.

The second track uses a native request queue, actual disc pages and player decisions. Replay timings alone do not qualify that integration.

## Selection

One finalist (mode 12, Both) combines a guarded classification and direct writes, faster normalized bounds and exact coincident samples, and four per-grid envelope ranges (6,144 B). The 21-step pressure screen averaged 10.625 ms in D2, 8.901 in Emit, 10.630 in Bounds, 10.289 in List and 8.550 together. Bounds instead targets cold construction. On the full inputs, mean service at 7168 / 4500 / 3000 fell from 8.357 / 10.712 / 9.756 ms to 6.691 / 8.511 / 7.630 ms. Cold near still averaged 12.824 ms. All 2,120 native checks matched D2 in stream CRC, count, contact and seam count. This includes the overlapping screen. Build hashes address files inside [the guest source archive](results/ee-sources.zip). Screen binaries are rebuildable. Full validation and timing binaries are retained.

The DVD probe mounts the same 1,481,896,960 B pages file through the PS2SDK sector API, resolving the root directory during mount. The first and last pages were read successfully on PCSX2. This only tests the transport.

## Full map integration checkpoint

The image now boots the manual first-person controller without HostFS. The boot test reached 900 frames on PCSX2 with a connected emulated pad, 20 pages and 192 published splits. The ISO originally worked with an ELF override only. The BIOS read sectors 16 and 257 then failed to find the executable. Moving the actual little-endian ISO path table to sector 257, as used in [cdvdman](https://github.com/ps2dev/ps2sdk/blob/50896537637a35f7df44585803bbbc5026e65b23/iop/cdvd/cdvdman/src/cdvdman.c#L2850-L2866), fixed the boot. The full ISO is external. [Disc recipe](disc6.py) and [extent hashes](game/disc.json) are retained.

The [guest](game.cpp) computes the planner mode, arrival queue, slot generations, morph boost, current and proposed contact, camera and draw data. The sole input file selects six scalar test parameters. Route 0 is interactive. The default GS material is a repeating 64² RGBA earth tile. A direct read of the previous real GS frame caught a zero Q coordinate and the original 512/448 default aspect on the actual 448-square buffer. Both are fixed for the integrated color and texture runs. The isolated benchmark keeps its historic adapter. [Walking](results/runtime/gsWalk/gsWalk.mp4) and [flying](results/runtime/gsFlight/gsFlight.mp4) show actual GS frames.

[Replay](results/A.md) and [host regression](results/PC.md) verify the selected candidate. The integration logs retain all active keys, phases, plan, slot changes and two positions per step. The first long trace had 208 distinct pages and seven reversals. Continuous HostFS diagnostics sometimes delay the emulator during a DVD request. Keep this measured effect separate when interpreting timing.
