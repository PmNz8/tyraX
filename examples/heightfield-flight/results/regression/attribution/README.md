# Where the remaining frame time went

The independent ordinary-disc runs reproduced a 2.2734 ms difference between H and C256 after eliminating bank repacking. Enabling complete VIF packet reuse on the same C256 game reduced its period from 5.8144 to 3.6132 ms. The final game limits replay to stable views and uses a 320-bank cap. It reached 3.6161 ms in the same camera. The H reference was 3.5410 ms. [Cold-boot timing controls](controls-ordinary.csv) · [Primary cold boots](../camera/ordinary.csv)

### Complete frame accounting

The separate phase build uses CP0 Count directly. It keeps the ordinary frame pipeline, compiles the engine profiler out and inserts no new waits. Each of the 64 parked rows and 64 low-flight rows spans two consecutive entries to the generated game's loop. The disjoint columns from `input_camera` through `remaining` sum to `ticks` on every row. The following numbers are arithmetic means of the same 64 complete parked frames in each arm, in guest milliseconds. [All phase frames and operation counts](phase-frames.csv)

| Parked frame portion | H | C256 | C256 always replay | Cfix320 |
|---|---:|---:|---:|---:|
| Traversal, frustum and logical-cache maintenance | 0.821 | 0.864 | 0.864 | 0.868 |
| Native preparation, morphing and actual packing | 0 | 0 | 0 | 0 |
| Terrain submission | 0.599 | 0.608 | 0.608 | 0.609 |
| Renderer endFrame including deferred commands | 1.530 | 3.746 | 1.532 | 1.533 |
| Entire instrumented interval, including input, beginFrame, other scene work, HUD and loop tail | 3.553 | 5.820 | 3.605 | 3.611 |

The submit interval records adding terrain draws to the renderer. The work of emitting their deferred VIF commands can occur later. The diagnostic pack timer starts after the unchanged-stream early return. The traversal column includes testing that return. Nested submissions and pool waits are subtracted from pack time. `pack_nested` is the recorded overlap for auditing the subtraction. Counter collection at the next loop entry is included in the instrumented period. [Current phase patch](phase-current.patch) · [Historical phase patch](phase-historic.patch)

### Submitted and presented jobs

A second small probe retained the issued sequence, the independently presented sequence and the durations of existing operations. Closing the HUD chain at the end of the frame submits VIF1 work, which flushes pending terrain commands. That existing PATH3 ordering point took **3.7053 ms** with package-only C256 and **1.5050 ms** with either H or Cfix320. The VIF sequence advanced by 29 per frame with package-only C256, and by 9 with H and Cfix320. The previous job's VIF wait, GS FINISH wait and flip together averaged **0.00827 ms** in all three arms. The wait and flip columns occur within the surrounding frame operations and are reported separately from the disjoint table.

All 63 stable job records per arm showed the frame pipeline active. One job remained pending after each seal, and every new seal had a matching presentation. For each adjacent row, the later presented sequence equaled the previous sealed sequence. The queue therefore had the same depth at both ends of the window. An additional optical control ran H with only the corrected immediate-presentation implementation from `b6cb69bb` and measured 3.5450 ms, 0.0040 ms above H. The final renderer preserves its ordered presentation and pending-reader barriers. [Frame jobs and existing waits](frame-jobs.csv) · [Diagnostic engine patch](frame-jobs.patch)

The stabilized DS4 camera also provides a direct memory check. The matching snapshot and ELF layouts show 30,960 bytes of retained and baked VIF command payload in package-only C256 and C320, and 549,792 bytes in Cfix320. H used the same 549,792 bytes as Cfix320. Both current variants held 260 logical terrain objects occupying 715,520 bytes before container and allocator overhead. These byte counts are separate from the game's sampled RAM peak. [Measured renderer residency and ABI](cache-residency.csv)

### The last 0.0751 ms

Each row below changes the named component, keeps the preceding components, and uses three fresh ordinary optical starts. All hybrid camera probes also passed the full RGB reference, exact FP32 pose and 64 completed geometry checks. The successive differences account for the measured remaining period. They include the effect of code and data layout in each linked executable.

| Executable in the captured camera | Mean ms | Increment, ms |
|---|---:|---:|
| H with its original game and engine | 3.5410 | — |
| Hmodern, same game and terrain linked against the current engine | 3.5444 | +0.0034 |
| Hplain, replace only the terrain with the final public example, 384/320 | 3.6012 | +0.0568 |
| Hmix, add the user's owned DS4 terrain changes, including arbitrary LOD masks | 3.6112 | +0.0100 |
| Cfix320, use the actual DS4 shell and live controls | 3.6161 | +0.0049 |

The largest remaining increment belongs to the current terrain implementation on the same historical game shell and engine. The phase data put the incremental parked CPU work mostly in traversal and cache bookkeeping, with a smaller increase in submission. Native preparation, morphing, packing and pool waits were zero. The public implementation retains separately bounded cache and bank ownership, and the DS4 build retains its level controls. The comparisons isolate those components collectively. [Hybrid build, image and topology records](builds.json)

### Low flight and forced reuse

The camera moved 0.54 units in X and −0.27 units in Z per step, three units above the sampled ground. The first step relocates from the parked camera. The table keeps that transition separate from the next 63 consecutive moving frames. All arms matched drawn geometry at every step. H, C256 and Cfix320 averaged the same 2.19 native preparations and 136.62 morph calls per moving step.

| Build | First relocation, ms | Following 63 frames, mean ms | Native / morph, mean ms |
|---|---:|---:|---:|
| H | 18.08 | 11.930 | 0.171 / 1.202 |
| C256 package-only | 12.97 | 11.588 | 0.166 / 1.173 |
| C256 always replay | 18.10 | 12.027 | 0.164 / 1.172 |
| C320 package-only | 12.98 | 11.555 | 0.165 / 1.175 |
| Cfix320 | 17.07 | 11.560 | 0.165 / 1.172 |

Allowing capture on every moving frame costs 0.439 ms against C256 in this segment. The final policy resets eligibility on movement and requires eight stable draws to rearm. Its steady flight differs from package-only C320 by 0.005 ms. The first relocation from a replay-warmed view cost an extra **4.09 ms**. At the demanding 271-patch default view, Cfix320 averaged 4.41 ms with zero repacks. The explicit 192 logical / 16 bank stress forced 211 bank reassignments and 14 fences in each of 64 frames. The complete image still matched the 640 × 480 reference. [Forced-reuse counters](forced-192-16.csv) · [Final fixed views](fixed-views-cfix.csv)

### Reproduction

Start with the input games and toolchain described in the [camera fixture](../camera/README.md). Apply the historical or current phase patch to an ordinary posed project in its own directory. For always replay, set the one explicit terrain bag hint to true in C256. For Cfix320, use the final terrain change and a 320 bank limit. Build without `TYRA_FRAME_PROFILE` instrumentation. Read the 128 × 23 word `phaseRows` table via PINE after `phaseDone` reaches 128. For the separate job build, apply the frame-jobs patch in a private copy of the matching engine, rebuild it, and read the 63 × 14 word `jobTable`. `frame-jobs.csv` includes the final state of the existing waits and the issued/presented sequence for matching adjacent jobs.

For the historic-shell controls, link the H project against the current engine. To obtain Hplain, replace its `src/height*` and `inc/height*` files with the final public example's files. For Hmix use the owned DS4 versions at the same cap and with the same stable replay change. Each uses H's ordinary calls to `heightflight::load()` and `heightflight::draw()`. Compare the first guest load segment and resource hashes when repeating the builds. The host-filesystem profiling pass provides a second measurement of the endFrame shift. [Independent phase cross-check](../profiling/profiling-report.md)
