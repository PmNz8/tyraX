# H2 large maps 5 · native terrain costs

Standalone experiment on [frozen C1](https://github.com/PmNz8/tyraX/pull/12) at 1dec77473285d1d974e76f77b3c8f1c711bc20a1. The source branch, 709 manifest entries, master and page hashes, nine control slices, 100 original payloads and native guest preflight matched before starting. The fresh PCSX2 2.8.2 check recovered all 165 witnesses, with 16190047 COP0 ticks over 8094976 bus ticks and a one-tick adjacent read. No physical target was configured.

[Plan](plan.json) keeps the 33 original C1 steps and adds matched pressure, empty views, a world boundary and three continuous runs. The walk at 4500 is reserved for final qualification. No reset inside a continuous run. Readiness is still a recorded input. The benchmark keeps the previous renderer library, compiler, emulator and M1 policy. All costs refer to a native replay on the emulator. No change to a shipped editor, renderer or game.
