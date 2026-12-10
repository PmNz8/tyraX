# H2 large maps · stage 8

This isolated study builds on [stage 7](../large-maps-7/README.md) at `08ed62ad19d69a12492492a25f25d3cf4cf60702`. That handoff maps the DVD and timed 16179 guests to `d707aeb41fc07c6cb1b5ca1d4e5e5a172b65c803`. Keep the older 5122 geometry control separate. The underlying stage 6 handoff is `83d8509ab017ae2c58ab488380b6d3e5b70f4adb`. No shared engine changes. All guest timings are PCSX2 data.

## Decision

**Partial qualification in PCSX2.** Select the combined runtime for further testing at 20-40 m/s. Keep the prior draft intact. No final player speed is prescribed. Both lower speeds reached every waypoint with one initial safety hold per attempt and no controlled update above 10 ms. At 76 m/s the common route passed, while the historical main flight had one miss in 2,400 and the diagonal one in 800. At 120 m/s both short trials missed at the same installation. Two seven-reversal runs missed 113 and 100 times in 23,700 each. The first lost three controlled refreshes and the repeat lost none. These limits include required synchronization. Preparation, adverse conditions and the software GS are reported separately.

The original 800-step flight now has 800/800 geometric passes in each run, up from 760 for stage 7 and 778 for its stage 6 control. All seven geometry points passed at both resolutions, including the last completed presentation before the deadline. The original full-phase score is still 3/7. The stationary yaw and diagonal sequences have remaining sub-threshold periods. Continuous geometry is not guaranteed everywhere. See [bracketing evidence](results/brackets.json), [retained decisions](results/preservation.json) and [cause chains](results/PATHS.md).

The final charge is 4,047,240 B, a 13,164 B increase for faster geometry and submission with a 452,087 B margin. The standalone disc reached frame 900 without HostFS. See [memory](results/MEMORY.md), [paired GS samples](results/GS.md), [exact build and run index](results/SOURCES.json) and [reproduction](RESUME.md). The Polish report accompanies the analysis archive.

## Preregistered checks

Use the stage 7 DVD, world, master, profile, SDK, two independent hit tests and service boundaries. The full 800-step flight at 48² needs at least 778 geometry passes, a gap at most 9 and first post-deadline recovery by about 551 ms. Independently test the first completed presentation at or beyond 500.5 ms and logical +30 at both resolutions. Count later relapses through the end. Preserve each prior geometry pass. A hard 10 ms budget fails even on an isolated miss. Keep 51 slots and a full terrain charge of at most 4,499,327 B. Refresh loss and preparation are separate.

Driver routes 11–14 start at (19449.5, 13324.25) facing east after 180 stationary updates. Fly 320 m east, turn through π radians at radius 48 m and return 320 m west. The two legs are 96 m apart. They cross three 128 m source boundaries in each direction and visit X indices 151-154 in row 104. The independent mirrored case reaches eight cells across two columns. Heights above terrain are 10 m until 160 m, rise to 34 m at 240 m and fall symmetrically. Pitch follows 18–32°. Sample distance stations including both ends and the midpoint of the turn, plus climb and descent boundaries. End when the last chord is accepted or fail after ceil(60 × 790.797 / speed) + 220 updates. The commanded tangent drives prefetch. Contact checks the actual chord, including the final short segment. A denied chord advances no distance. Route 15 rotates in place at 120°/s through 180° then holds, with the same preparation. Reserve route 16 at (21371.5, 17252.25), heading north, mirrored turn at 76 m/s, and the original diagonal flight until selection is locked. No planner receives the route, remaining distance or upcoming command.

The fresh pinned controls use the exact stage 7 binaries. The new route control adds only the test driver to the same runtime policy. See [preflight](results/pin/preflight.json) for all three repeats. A run counts guest time from inside the EE and records wall time independently.

## Isolated cost

The independent frozen driver reads 1,415 consecutive stage 7 states across three resets. It includes preparation, the high-density outgoing flight, rotation, both pressure cuts, restoration and steady walking. Each installed page comes from the mounted DVD and must match its recorded hash. No service claim includes this forced schedule. Both guests receive exactly the same ordered active and planned keys, phases, camera and cap. Compare all position and STQ byte streams after both fences and the exact prefix length. The alternative bag length is 1,260 vertices, a whole number of 90-vertex textured packages with the original full clipping checks. Capture actual VIF sequences separately.

The first submission comparison reduced mean Send from 1.460 to 1.302 ms. Its synchronization cost is recorded separately. Next compare the identical-state output of three local changes. Bit 1 expands plain four-cell runs from ten aligned corners. Bit 2 specializes the four dyadic parities without storing another residual bank. Bit 8 reuses the already resolved parent slot. Bit 4 selects the longer bags. A validation-only pass supplies vertex, visibility and packet counters.

## Turn screening

The pinned stage 7 failure at 375 has zero unavailable hits and 162 spacing rejections at 48². All 192 nodes are occupied. Test keeping directional priority in turns, then projecting the last measured yaw difference by 120 ms (bounded to 25°), then replacing the octant switch with a continuous cross-track and rear distance penalty. The fourth arm shortens translation lookahead from 200 to 120 ms during steering. The actual eye, collision and clipping always use the current view. An abrupt reversal keeps the prior fallback. Only the historical main flight is used to select a policy.

## Geometry regressions

Replay the unchanged 2,120-step native sequence and the archived host corpus with mask 5122 and local geometry bits 11. Leave the historical untextured submission span and selector intact. The separate textured tape covers the larger 1,260-vertex bags and STQ stream. Host equality excludes physical work counters already listed by stage 7. It still checks actual height differences, events, phases and stream CRCs.

## Selection lock

Qualify **one** combined runtime with H7_VARIANT 16179, H8_OPT 15 and H8_POLICY 4 (short). In the 800-step main flight the directional belt recovered 787 frames. Predicted octants, smooth steering and short steering all reached 800. Short steering had the best minimum geometric share (97.569%) and lowest service maximum of those three (9.162 ms). The previous fully settled measure remains 3/7. This lock precedes both holdouts and the long route. Keep the engine-only arm for attribution. Do not select again on the independent tests.

The first host parity sweep caught two zero attribution counters on the new early return. The first discrepancy was the 3000-triangle descent at index 5 (972 new writes). Restore the three diagnostic write categories and rerun the original comparisons without weakening them. They compile out of the timed and disc guests. The native immutable replay passed all 2,120 publications before this counter correction. Individual build hashes identify the exact snapshots.

## Measured evidence

The [screen](results/SCREEN.md) separates the seven measured frozen brackets from runtime selection. See [timing](results/TIMING.md), [observer results](results/DETAIL.md), [page and contact audit](results/AUDIT.md) and [cause chains](results/PATHS.md). The new host replay reconstructs gaps between the logged long-run windows and compares every recorded cut, visibility result and triangle count with an independent, nonincremental reference. Direct EE witnesses and reconstructed intervals are distinguished. The original descent counter discrepancy is resolved. All 50 PC controls and 46,198 updates passed the original comparisons.
