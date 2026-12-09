# H2 large maps 4 · stable contact and native replay

**Keep B1 as the baseline. Retain C1 as a partial candidate.** C1 matches F1 at 20/32 deadlines and 15/32 sustained windows. It trades a longer initial hold for reliable contact on the sampled continuous routes. At a 3000-triangle ceiling turn improves from 1.45% to 75.18% versus F1. The native replay puts visibility and stream preparation first for subsequent profiling. Physical hardware and the 10 ms target remain unverified.

[Decisions in Polish](RAPORT_PL.md) · [Recovery and exact commands](RESUME.md) · [PC method](METHOD.md) · [EE method and memory](EE_METHOD.md) · [Draft PR 12](https://github.com/PmNz8/tyraX/pull/12)

Stacked on the [unchanged third experiment](https://github.com/PmNz8/tyraX/pull/11). Standalone research. No engine, SDK, old benchmark or game project is patched. [Plan](plan.json) fixes the finalists, holdout seed, pressure, video and guest windows before dense qualification. All three use M1. Historical ratios, endpoints, clocks and limits come from the parent protocol.

B1 is the belt control, F1 is the full-rate model 9 trial, C1 uses the same local update, fringe requests and Q24. During ascent (enter at +1 m/tick, leave at +0.25 or less) below 40 degrees and within 384 m of a boundary it uses belt priorities independently. A page throttle latches belt until translation or a view change over two degrees. There are no route-specific selection rules.

On first fast near-ground admission (at least 20 m/s at up to 16 m), require a live 16 m grid, project the signed contact error by two ticks and sample current ground 100 and 200 ms along present velocity. Below the two coarsest levels, growing phases can gain one extra step while waiting, after support clamping. Actual clearance, collision and displayed geometry are always checked. A probe cannot authorize a failed current contact.

On overflow the same unpublished bank is rewritten once. Order the active hierarchy by contact and support, then current preferences and retiring nodes. Test at most seven prefixes without writing records, starting with contact closure, and emit the last fitting cut. The empty prefix fits by the root bound. A rejected required support blocks admission. New outer seams interpolate their even edge endpoints and lose endpoint credit. Neither cache nor retired page protections are discarded.

The [screen](results/pilots.json.gz) contrasts probing alone, twice as fast initial phases and both. Single-policy tests left repeat blocks, the unrestricted boost doubled some jumps, and even both failed on exchange. C1 bounds the boost, adds readiness and a trend check, and is the only new finalist. Pilot results are archived separately. EE input selection includes original worst work ticks and a forced failure path, independently of PC outcome.

## Evidence

The full 150-run matrix, 16 silent clips and per-tick records are in results. The native harness uses the frozen TyraX links_bounds archive, SDK v2.0.0 and EE GCC 15.2.0. The first 165 guest preflight steps reproduced the ordered decisions, phases, XZ stream and output sizes, with an explicit precision failure on the diagnostic B1S. A separate run records a preflight, warm pass and three repeats. These are PCSX2 functional and modeled-clock results only. The physical console and a complete streaming game remain unmeasured.

The guest uses the ready-page tape, native selection and native phase progression. Only small source inputs and the extracted working set are supplied. Drivers, memory cards, original PCSX2 installation and BIOS are excluded. The C1 startup guard and activation of accelerated progression are outside the guest windows. Use the collector on both the independent check and the complete measurement.

| Question | Evidence |
|---|---|
| Which deadlines and windows held? | [Historical events](results/EVENTS.md), [all windows](results/WINDOWS.md), [sequences](results/film) |
| What moved and what waited? | [Contact and stopped player](results/GROUND.md), [work](results/WORK.md), [bands](results/BANDS.md) |
| What fits? | [Trials](results/CASES.md), [pressure](results/LIMITS.md), [topology](results/proof.json.gz) |
| What was timed? | [Host](results/HOST.md), [guest](results/EE.md), [distributions](results/EE_DISTRIBUTIONS.md) |
| Can this be checked independently? | [Receipt](MANIFEST.json), [measured ELF](ee/H4.elf), [replay](ee/replay.bin), [build](ee/build.json), [independent rebuild](results/independent.txt) |
