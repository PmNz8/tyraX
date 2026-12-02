# PR4 regression profiling — independent HostFS cross-check

## Scope and provenance

This report contains an independent HostFS PS2/PCSX2 cross-check for the PR4
regression. All builds and emulator state were private copies under
`.tyraX-tools/reg-prof`; no shared source file was changed and no commit or
push was made.

- Workspace revision: `038a2610413939058a00759c7f8029639a9d91ff`
- Historical fixture: `.tyraX-tools/camera-ab/heightfield-first` with its
  historical engine copy
- Current fixture: `tyrax-projects/heightfield-ds4`
- Private engine copies: `engine-historical` and `engine-current`
- Build caches: `build-reg0` and `build-reg0-historical`
- Emulator: private portable PCSX2 profile under `.tyraX-tools/reg-prof/pcsx2`
- Renderer: Software Renderer (`Renderer = 13`)
- `VsyncEnable = false`, `WaitLoop = true`, normal 1x limiter,
  `HostFs = true`, `EnablePINE = false`
- Each run booted a fresh ELF directly; no savestates were used.

The engine and game were built with `TYRA_FRAME_PROFILE=0`. The game-only
`TYRA_REG_PROFILE=1` marker is a private instrumentation layer that reads the
PS2 COP0 count and emits one record after every 50 frames. It does not add the
engine's diagnostic alignment or fairness-drain behavior.

## Matched view

All ordinary runs use the same fixed FPP camera:

```text
position = (6.179746150970459, 244.1321563720703, -327.065673828125)
look_at  = (6.944273471832275, 244.6314392089844, -327.4733581542969)
direction = (0.764530422802242, 0.499284862669812, -0.407685980282144)
yaw = 20.910245895385742
pitch = 0.522779405117035
```

The current C128, C256, and C256 always replay runs select the same terrain: 24,832
triangles and 211 packed/drawn terrain records, with per-LOD draw counts
`61,44,38,23,18,16,11`. The C256 and C256 always replay configurations use
`heightflight::Config{384,256}`; C128 uses the default capacity. The current
field topology identifier is `2392129827`.

## Disjoint phase measurements

`REGPHASE` contains non-overlapping spans (milliseconds):

- `upd`: loop entry through the update work, ending immediately before
  `renderer.beginFrame()`.
- `scene`: `beginFrame()` through the end of scene/heightfield drawing.
- `tail`: after drawing through the instruction immediately before
  `renderer.endFrame()`.
- `end_observed`: the observed `renderer.endFrame()` call boundary, including
  any synchronous work before that call returns. It is not a direct GS/flip
  measurement.
- `sum`: the sum of those four spans. The log write occurs after
  `end_observed` and is
  excluded.

The table is the arithmetic mean of the latest 20 records in each staged log
(19 records for the short C128 run):

| Build | upd | scene | tail | end_observed | sum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Historical H | 0.018 | 1.446 | 0.548 | 1.537 | 3.549 |
| Current C128 | 0.020 | 16.704 | 0.552 | 4.037 | 21.314 |
| Current C256 | 0.020 | 1.510 | 0.546 | 3.743 | 5.819 |
| C256 always replay | 0.020 | 1.512 | 0.547 | 1.537 | 3.616 |

This localizes the normal-behavior H to C256 gap to the observed `endFrame`
stage. Scene work changes only by about 0.06 ms. The C256-to-C256-always-replay
change removes about 2.2 ms from that observed stage, bringing the total close to H while
leaving terrain selection and draw counts unchanged.

An independent native optical C256 cross-check attributes the slow part of
that observed stage to flushing deferred commands while closing the HUD VIF1
chain. The actual GS wait/flip is approximately 0.008 ms and stable, so the
`end_observed` value must not be presented as GS/flip latency.

The parser used for the table is `parse_regphase.py`. It intentionally reports
the tail of an appended log so that a later fresh boot can be distinguished
from stale records without rewriting the raw evidence.

## Causal A/B: C256 always replay

The current pool counters at the matched view were:

```text
C128: buffer_recycle=83, fence=1, fence_ticks=3447016, deferred_submit=2
C256: buffer_recycle=0,  fence=0, deferred_submit=1
C256 always replay: buffer_recycle=0,  fence=0, deferred_submit=1
```

The isolated C256 always replay change is one private project-side line in the terrain pack
bag:

```text
C256: bag.cacheWholeBody = false;
C256 always replay: bag.cacheWholeBody = true;
```

The engine copy and all other game behavior are identical. At C256, the
always-replay probe removes the repeated deferred-command flush cost. No
blanket safety conclusion is made about other capacities: existing versions
and fence paths continue to protect mutable data, including the C128 path with
`buffer_recycle=83`. The intended final `Cfix320` policy is bounded replay,
enabled only after eight stable draws; this always-replay build is only the
causal diagnostic, not that final policy.

## Short low-flight test

The `lowflight` private project is the C256 always replay diagnostic with
`remotePad = true`. The generated
pad runner executed the script in `lowflight-pad-script.txt` for 7.5 seconds:
right-stick turn, left-stick flight motion, Cross ascent, then another flight
motion and neutralization. The runner completed all 13 steps and released the
pad. The exact private PCSX2 process was then stopped.

The latest 20 low-flight phase records were:

```text
upd=0.791 ms, scene=0.290 ms, tail=0.544 ms,
end=0.296 ms, sum=1.922 ms
```

The log contains no `Failed`, `assert`, `crash`, or `ERROR` lines. It repeats
the expected terrain topology and C256 always replay pool state; this smoke test is evidence
that the generated remote-pad flight path boots, accepts input, and keeps
rendering, not a proof of a particular final world coordinate because the
flight project does not emit position telemetry.

## Files and reproducibility

- `historical-reg0.log`
- `current-c128-reg0.log`
- `raw-logs.zip` (the expanded C256, C256 always replay, and low-flight logs)
- `phase-summary.csv` (small parsable comparison)
- `pool-summary.txt` (pool and native optical cross-check notes)
- `current-c128-reg0.log` and `historical-reg0.log` (short logs kept expanded)
- `parse_regphase.py`
- `lowflight-pad-script.txt`

The large repetitive private-boot logs are retained only inside
`raw-logs.zip`; the compact CSV and text summaries are the review-facing data.
The archive preserves append history, while `parse_regphase.py` can be used on
an extracted log to reproduce the latest-record summary.

## Limits

These are relative PCSX2 Software Renderer measurements. They establish the
causal direction at the matched C256 view, but they are not a physical-console
timing result. The historical and current images were visually matched at the
fixed view; no claim is made here about every camera pose or capacity beyond
the existing version/fence protections.
