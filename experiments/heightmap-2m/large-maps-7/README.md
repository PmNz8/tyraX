# H2 large maps 7 · DVD service, detail and memory

This isolated study is stacked on [draft 14](https://github.com/PmNz8/tyraX/pull/14), frozen at 83d8509ab017ae2c58ab488380b6d3e5b70f4adb. The remote branch and open draft agreed. The unmodified [source map](../large-maps-6/results/SOURCES.json) identifies 19 builds including the separate disc, validation and delayed-writer programs. The original delivery stays intact. The SDK, renderer library and map are fixed.

[Preflight](results/original/preflight.json) checks every build receipt and input, resolves each source by content, verifies the large files and boots the ISO with HostFS disabled. PCSX2 2.8.2 reached 900 frames. Repeating the original delayed logger flight and crossing on new emulator profiles gave 9.086 and 7.601 ms. Flight step 362 prepared twelve grids in 6.015 ms of Bake. Original guest timing, launch settings and raw traces are included.

## Locked comparisons

- Use the original first-person camera and controls, 4,096 m radius, 2–256 m ladder, 51 slots, 448 square GS and the procedural 64 square texture. No change to the M1 weights, safety thresholds, geometry tolerances or 7,168 triangle budget including seams. The stress cases use 4,500 and 3,000. The separate diagonal route stays out of selection.
- A cold process starts with no resident pages, no pending request and a fresh emulator data directory. Host file caches may be warm after integrity checks. Preparation comprises 180 stationary updates on the prepared routes. No presentation or read latency is added to overlapping EE work. Count divided by 294,912 gives modelled ms through GS completion including Begin. Separate presentation, elapsed bus clock and host seconds. Each repetition is a new process on the same input.
- Keep the stage 6 event indices and 95% threshold at 48 and 144 samples per side. Time zero is the external control step, including the first update of an event. Record step +30 and first completed presentation at or beyond 500.5 ms. Retain the original observer exactly. The companion score changes one condition only. Require a reference hit, shown surface, compatible resident source, nonzero absolute grid spacing no larger than the historical distance band and absolute vertical error at most max(0.25 m, 0.008 times horizontal distance). Allow an unfinished phase. Report both counts, including the newly admitted subset, on the same denominator. No ground truth feeds the guest.
- Count a sampled recovery at the first qualifying observation after a deficit and record right-censoring. Distinguish the duration of a view deficit from a node's lifetime. Keep direct stream and full-cut safety checks against the same published state and the unchanged immutable replay.
- Charge the full 1,710,638 B shared reservation plus private linked code, data, BSS and heap high-water increase above renderer initialization. Preserve the 4,499,327 B limit. Present separate whole-EE and instrumentation figures. No recorder storage may back a terrain slot.

No shared engine or editor change. No physical PS2 or optical timing claim.

## Instrumentation

[Builder](build7.py) stages the original headers plus local overrides. Variant 0 retains the original policy and both position banks. H7_LOG selects the shipping binary (0), the timing recorder (1), the validation recorder (2) or an ownership census (3). The last two are excluded from primary timings. The timing recorder reserves 11 MiB for observations, writes after the final flip and captures every update. The 21,700-step run limits full cuts to 34 steps at start, control release and each reversal. Every step still has its cost, pose, contact, memory, admission, page and slot record. The minimal build only writes the header before control and a summary after the run. Booting directly needs neither file. Census samples read Tyra's dynamic bounds storage and the allocated packet sizes. Its flight smoke test found 221,044 B of bounding boxes at peak live memory.

[Runner](run7.py) keeps profiles private. [Decoder](trace7.py) checks clock calibration, record size, caps and the service accumulator. Validation may emit raw witnesses or read GS frames during playback. Never use those capture runs as primary timings.

## Screening

The variant is a bit mask. Bit 1 selects one aligned XYZ bank after the existing VIF drain and GS FINISH. Bit 2 specializes the integer priority heap and updates only odd edge midpoints on an already settled grid. Bit 4 adds low-priority page requests up to three levels ahead in the direction of travel. Bits 8 and 16 shift detail selection by 200 or 380 ms of measured velocity, while keeping the actual eye, support and culling region. Bit 32 limits new grids at speed to four per update. All candidates use the same M1 phase steps and retain the same 192 active-grid capacity. [Observer](quality7.py) checks both deadlines on the guest state. On the baseline at the turn 66.71% met the original rule and 93.01% the geometric rule.

Without live HostFS the control reached **six** reversals in 21,700 updates. To cover the seventh under the same controls, use the additional turns length of 23,700 and compare the first 21,700 separately. No speed or endpoint changes.

On the single flight screen, idle-page prediction did not change deadline credits. Fixed leads improved some straight segments but regressed the turn. Dropping the redundant bank left the controls unchanged and lowered the flight heap high-water by 204,544 B. The edge and heap specialization cut overruns from 121 to 50. Bit 64 removes the directional priority multiplier at speed above 6 m, leaving the full cut budget and camera unchanged. Bit 128 halves the selected horizon. Logger 4 is a diagnostic allocation-site sample with separate bookkeeping. [Trace audit](audit7.py) checks every page hash and generation, accepted movement, clocks, M1 dependencies and retained ownership on recorded cuts.

[Allocation samples](sites7.py) attributed 261,056 live bytes at the flight peak to private package copies. Bit 256 borrows read-only vertex and texture streams only within the draw, then releases every registration after VIF drain and GS FINISH. Bit 512 applies lateral priority only during angular motion, with a shorter extrapolation horizon. Bit 1024 shares per-plane conservative tests across adjacent cells and preserves the exact fallback. Neither the engine library nor the observer changes.

The turn-only policy improved all seven historical 48-square flight observations but cost more during straight flight. Bit 2048 uses the EE's VU0 macro instructions for four STQ vectors at once. Bit 4096 stores bounded priorities in 32 bits without changing their order. Bit 8192 caps the forecast at 300 ms. Validation checks XYZW and both constant texture components after the fence. [Host replay](pc7.py) reuses the historical scenarios and runs the new kernels against both controls.

## Selection for qualification

Take mask 16179 into qualification. Its 300 ms lead and four-grid limit at speed gave three overruns in the single 800-step screen. A 380 ms lead with that limit gave 15. The 300 ms screen has slightly lower historical credit at two intermediate sites. The screen does not count towards qualification. The independent diagonal route was withheld throughout selection. Diagnostic route 10 repeats the pressure controls on a fixed clock for image capture only.

The immutable replay exercises bits 2, 1024 and 4096 together (5122). The reduced edge work changes physical read and store counts. Keep those counters separate from checks of input, active nodes, changed heights, movement, stream, bounds and credited hits.

[Native replay harness](replay7.py) checks the original logical dirty footprint as 81 samples per dirty grid. Physical edge counts remain in the host trace. Each of the 2,120 publications is checked against the separate witness and the stage 6 validation stream.

The original builder accepts a tag, a scope name and a validation switch. Use the Frozen tag with the all scope. The executable is H5.elf to match that loader.
