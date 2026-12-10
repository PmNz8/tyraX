# H2 · stage 10 · frame stability

## Decision

Continue with **play, policy 10, 170 sites and at most 16 submissions**. The unchanged scene took 7.44% less time per update at 20 m/s and 6.53% less at 40 m/s on the short course. Long-course means fell by 6.43% and 6.03% respectively. The standard process peaked at 6,209,536 bytes, down 512 KiB. GS usage stayed at 2,998,272 bytes. The release DVD booted through frame 900 with HostFS disabled. All 22 executables rebuilt byte for byte. See [measurements and individual incidents](RESULTS.md), [reproduction and restart points](RESUME.md) and [input hashes](results/SOURCES.json).

The diagonal improved from 734 to 800 geometric passes out of 800. The cold run stayed at 112/220. The eye follows the same surface as the actor during preparation. The withheld direction still loses full-phase frames. At the extreme world edge the rig reconstruction differed by up to 0.000552 m in both arms. Further work should cover cold geometry, exposed building shifts and the intermittent GS wait. All timings come from PCSX2. Control inputs were scripted. A physical pad and console remain untested.

## One larger scene

| Standard, 170 sites | Stress test, 250 sites |
|---|---|
| ![Standard buildings at step 200](docs/img/standard.png) | ![Denser buildings at step 200](docs/img/dense.png) |

These are paired GS readbacks at step 200 with the actor disabled for inspection. Timing uses the complete scene. On the same fast route, mean submissions rose from 10.30 to 18.80. In separate [pixel counts](results/pixels.json) the mean number of visible buildings rose from 5.45 to 8.23. All 1,187 coverage records agreed between the two larger arms. Their timed means were 9.175 and 8.335 ms. Both had zero late updates in 3,561 controlled frames. All six initial frames took over one period to prepare. The fifth preparation frame of the third candidate run took 46.900 ms and missed two refreshes. The larger variant stays off the release disc.

The [site audit](sites10.py) checks the compiled coordinates against the linked table before reconstructing model placement. The EE compiler truncates the hexadecimal literals in this bank. Rounding them to nearest on the host changed two selections. The corrected host check matches all 26,632 selections per arm, without changing the tested game.

## Baseline

This isolated experiment starts from the stage 9 handoff 41a219ce09ceb56af2e3d62bc493d2d8b029c6dc, draft #17. Use measured sources b192ebd6fefd131bd0816791c673c55b5ef399da for live, play and proof. Policy 2, the 170 sites and both atlases are fixed. The colour diagnostic in the handoff is normally compiled out. No models or embedded executables belong in this public branch.

The original DVD booted through frame 900. On the original release, short 40 m/s gave 1187/1187 geometric passes, 8.541 ms mean, 10.594 ms maximum. The diagonal is 734/800 with a gap of 23. Cold entry is 112/220 with a gap of 108. The northbound release check is 625/625 after preparation. Keep the new negative-heading turn in a separate region out of selection. All runs use one PCSX2 process at a time with the earlier software GS profile.

## Protocol

Retain the entire service boundary, including the last stream release. Instrument the VIF drain, a single GS FINISH handshake and both release groups. Use the same render path for timed control and candidate. The split diagnostic exposes the three public calls in align3D with frame recording disabled. Retain the stock function in ordinary trials. Keep the post-flip buffer separate from runtime and report the host separately. The executable receives its policy only at launch. Compare directional weighting in ordinary flight before selecting one policy. Keep the original contact gate and all animation samples.

Use three short pairs and two long pairs per speed, interleaving control and candidate. If the two long pairs cannot settle the tail, allow one further paired observation per affected speed. Confirm operating memory and the standalone boot without the recorder. Test a separate larger scene only after qualification. No hardware performance or human controller claim.

## Screening

Control and probe use the stage 9 direct renderer. Test in-place height reads on complete tiles (1), reuse of identical disjoint object ranges from the last drained submission (2), read-only image-backed texture sources (4), a chase eye on the emitted surface (8), eight-wide UV expansion (16) and larger renderer bags (64). The 32 bit exposes clear, request and wait for one FINISH handshake only. Every selected building still resolves its anchor on every update. Reuse requires equality of placement, range and base height. Validation recomputes every hit, checks UV and verifies the model streams before sending and after releasing. The stock texture wrapper must detach an embedded span on destruction.

The original measured release and the instrumented control have different ELF hashes. Compare their short timing and their exact work before interpreting the effect. Policies 3–9 extend continuous priorities into straight flight. Policy 4 also limits linear lead to 120 ms. Stronger directional weights already increased CPU costs and pressure on the diagonal. Keep screening separate from qualification.

The diagonal control with policy 4 passed 800/800 in 8.066 ms on average, with a matching 892.96 m distance. Policies 3 and 5–7 changed the effective distance during stalls. The 2520-vertex batch did not deliver a consistent saving over 1260. Policy 10 keeps the existing belt within one degree of either map axis and uses policy 4 for oblique flight. Bit 128 tests a compact range index on the released terrain bank. Equality requires the same immediate predecessor, offset, tile, visibility mask and edge ratios with no changed grid heights. Invalidate after a cut and reserve a separate readback band for this diagnostic. The twelfth extension word on the earlier guests was an actor bag count. Decode the retained triangle count only for bit 128. See observe10.py for the extended publication samples.

The range index saved only 431 out of 5156 triangles on the short 40 m/s screen. Packing took 2.457 ms against 2.430 ms without the index on matching geometry. Omit it and the diagnostic-only wider bags. The last screening step reads the four actual support samples at each building on a complete cut (256), with the original slope-aware lookup on any budget cut. Validation checks every answer against the full patch. Both matrix arms omit unused experimental scoring branches (512), so policy 2 and policy 10 remain the only permitted selections.

## Finalist lock

The measured matrix uses ad168e7e853577fcb06d72798cfe10e9119953af with bit set 512, policy 2 for base and 799, policy 10 for live, proof and play. The 170 placements, renderer and material data remain fixed. On the first 40 m/s pair the camera, poses, geometry counts and publications matched on all 1187 controlled steps. Ready time fell from 8.547 to 7.987 ms. The full historical flight and diagonal are both 800/800 on the selected guest and both turn cameras are 180/180. Keep this selection fixed for the held-out heading, serial long runs, fault recovery and separate larger-content check.

The batch definitions live in protocol10.py. The independent camera and timing checks are in contact10.py and audit10.py. Long runs preserve all time rows plus a sample on every page installation and at reversals. Rebuilt image and model inputs remain local.

## Early qualification

The locked short pairs average 7.932 to 7.342 ms at 20 m/s and 8.553 to 7.995 ms at 40 m/s. Both arms missed a flip in the third fast trial. The long interval is inside align3D, with less than 0.05 ms in releases. There is no claim of a fixed tail. The withheld direction passed 800/800 in each arm, although full phase fell from 227 to 206 frames. The new disc booted to frame 900 without HostFS. The first 15 builds all reproduced byte for byte from the source archive. See restore10.py for input checks, sync10.py for the isolated profile comparison, memory10.py for the allocation scopes and tables10.py for pooling by observation.

## Separate load check

Only builds with a submission cap above 16 include additions.hpp. Run sites10.py to verify its 80 extra sites against the master grid. The seed is 0x9a72 with at least 13 m spacing, a 15 m central clearance on each straight and no additions on the turn. Use a single 250-site level capped at 24, still within 170 m, retaining the same models, textures and radius. The larger builds include a 6144-byte contiguous site array and 1920 bytes of constant additions. Compare three short pairs at 40 m/s only after the locked comparison. Measure opaque surviving submissions with a separate five-bit instance-colour pass. The stock disc always ships the 170-site, 16-submission program.

## Closed exposure and model checks

The [three long pairs](results/long.json) give 7.515 to 7.032 ms at 20 m/s and 8.064 to 7.577 ms at 40 m/s. Late counts are 1 to 2 and 5 to 1 respectively. Leave the cause inside the GS handshake open. The extra on/off probe changed FINISH wait but reproduced no large spike. Each long route reloaded 66 different evicted keys. All 3035 controlled samples of the finalist passed geometry. These are samples, not continuous long-route coverage.

The [placement checks](results/placement.json) found 16 clipped frames on the new-zone approach with the control eye and zero with the selected eye. The [independent rigid-pose and site reconstruction](results/support.json) found the same 1.65 m peak building shift during early surface refinement in both arms. The historical pressure script also forces a view below the normal −10° limit and sends the actor entirely out of frame at steps 444–459 in both timed arms. Retain the finding. No such crop was measured within the controller range. See [RESUME](RESUME.md) for reproduction and the distinction between timed and diagnostic paths.
