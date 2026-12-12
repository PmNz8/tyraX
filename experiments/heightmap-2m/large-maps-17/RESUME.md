# Recover the baseline in a fresh directory

The upstream tree is `3e5acca7ef4e6fc27aeaaf09367b358c43bf98c8`. The chosen C16b assets and generated code use `47de9c55069e953f35d32b6c97e734bf2adaf316` with release receipts from `c562e65b9c60fbc72903a39113730430168e2d38`. Archive with `git -c core.autocrlf=false archive` on Windows. The default local setting changed line endings in 259 files. With the explicit option all 260 files matched the archived owner checkout byte for byte. Ignore time-dependent ZIP headers when comparing Git exports.

The authenticated local inputs are in `E:/TyraX-PR20-restore/Etap16`. The second copies are embedded in the stage 16 analysis ZIP. The stored FP32 master and page stream are also checked separately under the parent directory's `inputs`. The emulator and the owner's BIOS are in the workspace's `.tyrax-tools/PCSX2`. Python for Windows 3.14 is required. This is a standalone experiment outside the editor's normal build. The following PowerShell sequence starts in the stage 17 directory. Use a short fresh location for each run. Controller input is directed only to the new emulator process. Leave its window open.

~~~powershell
$code = (Get-Location).Path
$area = 'F:/CD/PS2_ALT/Etap17'
$r = "$area/baza"
$pkg = 'F:/CD/PS2_ALT/Etap16/TyraX_H2_duze_mapy_etap16_WYNIKI.zip'
py -3.14 -B recover24.py $r
if ($LASTEXITCODE) {throw 'Input verification failed'}
Set-Location -LiteralPath "$r/bundle/kit/large-maps-16"
. ./environment16.ps1 -WorkDirectory "$r/game" -WorkspaceRoot $r -RecoveryRoot "$r/local"
$env:PYTHONPATH = "$r/modules;$env:PYTHONPATH"
py -3.14 -S -B restore16.py --source "$r/receipts" --art --dvd minC C16 CX
if ($LASTEXITCODE) {throw 'Build failed'}
py -3.14 -S -B disc_input16.py minC
if ($LASTEXITCODE) {throw 'Optical boot or controller failed'}
py -3.14 -S -B lab16.py 'C16:speed20-q1_10_1_3:speed40-q1_10_1_3'
if ($LASTEXITCODE) {throw 'Flight controls failed'}
py -3.14 -S -B "$code/gate17.py" $pkg
if ($LASTEXITCODE) {throw 'Receipt failed'}
Set-Location -LiteralPath $code
$env:H17_BASE = "$r/game"
$env:H17_BAKE = "$area/wypiek"
[IO.Directory]::CreateDirectory($env:H17_BAKE)
py -3.14 -S -B survey17.py
~~~

The compact results ZIP is used only for comparing reference receipts. The complete kit supplies the build inputs. The optical check boots the regular DVD without HostFS or an ELF substitution. The subsequent telemetry runs use the timed ELF and read the terrain from that same DVD. The launcher removes host throttling while preserving the nominal EE and GS settings, the guest frame limiter and the final fence. Use the guest service time for comparisons. The host can run the replay much faster than the target frame rate.

## Full selected release

C17c uses source revision `445da66f5f93f7b1cfd1ec4dce27fb41ea142d15`. The [stage manifest](results/release.json) covers all 754 generated source units of the 17 programs, the 25 offline products and the four disc images. It authenticates the unchanged C16b controls. The 25 offline products also match the earlier screens. The native executables and optical layout changed. Rebuild from the **tip** containing both the source and its release receipt. Use LF files.

| C17c item | Expected SHA-256 |
| --- | --- |
| PLAY | `ae018662dea1bc0f6458ea2ad1a7f57bb5556b325ba298d3fcec688a050cef65` |
| Timed | `9cb36aa4c0c85757b3f384bed04c44f980186ba1794b41beec28cb080211a7de` |
| Playable DVD | `33667e32202e12685d7ff6e298a1350804171824a4f72610f84ea64e60cf9aae` |
| LF manifest file | `facbddcd24e5f48e5f13185425a5183d85218ba2a3da8b093e34a2c63fa1f4e6` |
| Canonical product digest | `5ffc2409b04dc5b43b13dcb668f340eb98bc7771316eac16a983b44e60b9e1f1` |


Use the stage 17 directory with LF source bytes. The [release manifest](results/release.json) identifies the measured game source by Git commit, generated units, program inputs, memory layouts, full optical extents and offline data. The [clean driver](rebuild17.ps1) runs without PCSX2. It also reproduces C16b from the pinned archived material and original FP32 inputs. The owner directory contains exactly the five named ZIP inputs checked by [recover24.py](recover24.py). They include the Python packages, compiler, linked library, map, private art and support tools. Keep these owner files private.

On Windows with Python 3.14 x64, the Python launcher, an AVX2 host and a short fresh path, run the following from the LF stage directory. Leave about 40 GB available for regeneration, more for raw captures. Python 3.14.4 and Windows PowerShell 5.1 were used here. If working from a ZIP, extract it with `py -3.14 -m zipfile -e source.zip E:/H17-code` and change to that directory. The private kit supplies MinGW 16.2.0. FFmpeg and PCSX2 are only used for the optical, controller and media checks.

~~~powershell
$root = 'E:/H17-clean'
$owner = 'F:/CD/PS2_ALT/Etap17/Wydanie/odtworzenie'
./rebuild17.ps1 -Root $root -Owner $owner -Portable
~~~

Omit `-Portable` inside the repository to check Git ancestry and compare the upstream export with the pinned checkout again. For that mode choose the original stage 16 owner directory so the independent copy of the map is available next to it. Portable recovery has only the signed-off ZIP inputs and does not rely on Git or on the external duplicate. The hash of the verification result is in `final/results/seal17.json`. [The verifier](seal17.py) re-reads both the DVD file and each embedded extent. The authoring tools, field, palettes, indices and all four packed page files reside under `dane`. Generated EE sources and compiler outputs are in `final/build` and deployable programs in `final/builds`. The optical control is `final/candidate.iso`. The same script then makes [the second PLAY disc](results/playq17.json) at `playq/final/candidate.iso`. This changes only the PLAY console path. The earlier recovery used for the initial confirmation predates that command. Running `playq17.py` once in the separate environment below adds the second image without changing the existing one. A launch of the bare ELF without the matching DVD has no terrain data source.

## Optical verification

The machine must have the owner's PCSX2 installation and BIOS. The BIOS and captured profiles are excluded from the repository. Use a new work root for a new campaign. In another shell, set the same values for `$root` and `$owner` before using the following commands to restore the environment and exercise the release. The optical jobs run serially. The observers can run concurrently in separate shells with the same environment.

~~~powershell
$emulator17 = 'F:/CD/PS2_ALT/.tyrax-tools/PCSX2'
./parentcheck17.ps1 -Root $root -Pcsx2Dir $emulator17
. ./environment17.ps1 -Root $root -Pcsx2Dir $emulator17
py -3.14 -S -B -u disc17.py
py -3.14 -S -B -u walkthrough17.py
py -3.14 -S -B -u shots17.py "$root/final/results" "$root/final/results/tables/nativeCheck17.json"
py -3.14 -S -B -u matrix17.py plan
py -3.14 -S -B -u matrix17.py
py -3.14 -S -B -u reappearance17.py --supplement
py -3.14 -S -B -u observe17.py
py -3.14 -S -B -u observe17.py --bind
py -3.14 -S -B -u streamcheck17.py
py -3.14 -S -B -u shadeproof17.py proof17 verifyX verifyLight
py -3.14 -S -B -u contact17.py
py -3.14 -S -B -u anchors17.py
py -3.14 -S -B -u cost17.py
py -3.14 -S -B -u cost17.py --quality
py -3.14 -S -B -u ledger17.py
py -3.14 -S -B -u trace17.py
py -3.14 -S -B -u readmission17.py
~~~

Run [the parent control](parentcheck17.ps1) once after the offline rebuild. It verifies the upstream image and program hashes, runs a regular C16b controller flight and both speed controls under `base/game`, and checks their identities. Add `-VerifyOnly` for a disk-only preflight. The optical commands require this upstream launch for the paired standalone comparison. This second check works without the historical stage 16 analysis ZIP. The initial gate above records the additional independent comparison against that ZIP. When resuming an existing campaign, keep its original upstream launch and start at the environment line.

The [primary record](results/qualification17.json) covers 568 original jobs and six supplemental return captures. Two VM pause markers lie outside the guest tests. The X17 rock-q1 resume precedes ELF loading, and the light17 rocky-sun pause follows the completion line. The pilot controls and the independent replay have separate logs.

The [qualification receipt](qualification17.py) re-reads both original controller logs and snapshot digests. It counts fast movement from valid moving samples in either program and compares the emulator, profile, firmware and medium with the timed evidence. The view-group table cross-checks the passed, failed, empty and correct counts against each raw oracle result. It retains the weakest single view in each full-scene group. The ratio of total correct rays to total hits can hide a weaker view.

It also reopens both sets of per-view ray counts for every strict full-scene timing pair. The `matchedViews` record separates empty reference views and reports mismatches in each of three counts per update. These are hits on the source terrain, G95 geometric credits and stricter M1 credits. G95 allows either sign of the valid step marker. The M1 oracle requires a positive marker as well, so an unsettled surface can pass G95 and lose M1 credit. This is separate from running the controller at every update. Equal counts per view do not establish equality at every ray.

[Submitted vertex comparison](streamcheck17.py) reopens all twenty paired witness runs and checks the compressed trace and XYZ hashes against the topology binding. It first compares visible witnesses at the same update. A separate table uses the difference in the first accepted move, or the first shown step on a stationary route, as a constant offset for each entire witness stream. Do not combine the two tables. Eligibility for the `cut` group requires the same active multiset with phases, budget, pressure and requested plan. It does not use emitted counts, vertex positions or output order. The `withPose` subset also requires the same camera, rider and building LOD map. The original, narrower fingerprint, including ordered records and triangle counts, is reported as `strict`. The [comparison file](results/streamcheck17.json) lists pairs as two update numbers, strict flag, pressure flag, parent triangle count and pose flag. It distinguishes exact order, exact multiset of oriented triangles and the independently replayed full post-cap grid. Different submissions include camera coordinates for both sides.

[Check every embedded foundation](anchors17.py) after the rebuild, even without PCSX2. This reads all 26 release and control executables and verifies the packed library against the parent digest. It decodes the points, triangles, site levels and transform fields from the actual PLAY bytes. On each regular terrain grid it tests bottom vertices and splits the lower edges at all grid and anti-diagonal crossings. The minimum along each affine piece occurs at an endpoint. This covers the full catalogue on static grids. [Replaying contact](contact17.py) addresses the separate question of coverage on the actual emitted cuts and intermediate morphs seen by the moving camera. See the [complete static record](results/anchors17.json).

An optional partial memory ledger exports completed rows and defers the total until the matched pressure builds establish common sizes. Use the complete ledger for decisions.

The [matrix](matrix17.py) reuses the stage 16 route definitions. Groups can be supplied separately. Completed receipts are skipped. The disc driver sends ordinary inputs only to the new PCSX2 process. Every run with a trace uses an isolated profile, the matching optical image and an instrumented ELF. HostFS carries configuration, counters and proof data. It supplies no streaming payload. Service starts at the beginning of each guest update and ends after the frame fence and release, before the blocking flip. Run the detailed witnesses separately from timing. The [ray observer](observe17.py) uses the original FP32 source, a fresh stage-local cache and a separate post-cap topology pass. Keep the two optical controls for the same speed. Do not select the faster run.

With Windows PowerShell 5 the archived compiler emits diagnostics on standard error even on success. The clean driver preserves them as text when redirecting output and checks each native exit code. This also allows the full command to be logged in one file.

A second directory exposed absolute names in the stripped PS2 binaries. The first independent PLAY differed by 128 bytes in size even though all generated units matched. The builder now maps the GCC assertion prefix to the diagnostic spelling from the measured build with `-fmacro-prefix-map`. This option changes the literal strings only. It never uses the original folder as an input or a destination. The unmodified compiler, SDK and source hashes are still checked. Two tests from a third path reproduced the measured PLAY and the unmodified-renderer regional control byte for byte. The complete comparison includes all seventeen programs, data hashes and four optical images.

## Compare the outputs

Use the same environment after the measured runs. FFmpeg and ffprobe must be on PATH for the video checks. The visual pass uses a fresh media folder in the experiment root. Keep the GS readbacks from the optical jobs until these commands and the archive checks finish.

~~~powershell
py -3.14 -S -B -u aligned17.py
py -3.14 -S -B -u impact17.py
py -3.14 -S -B -u threshold17.py
py -3.14 -S -B -u install17.py
py -3.14 -S -B -u stability17.py
py -3.14 -S -B -u visual17.py
py -3.14 -S -B -u appearance17.py
py -3.14 -S -B -u stationary17.py
py -3.14 -S -B -u photometry17.py
py -3.14 -S -B -u slopes17.py
py -3.14 -S -B -u reappearance17.py
py -3.14 -S -B -u visibility17.py
py -3.14 -S -B -u skyline17.py
py -3.14 -S -B -u projection17.py
py -3.14 -S -B -u qualification17.py
~~~

[Cost tables](cost17.py) keep every visible update, every preparation update and every admission panel in distinct populations. The primary paired cohort uses equal step numbers with equal camera, character, triangle budget, active records, target plan and building LOD map. The original long-route timing logger supplies dense times and sparse full geometry. Missing geometry never counts as an exact match. The [supplementary table](aligned17.py) synchronizes to the first accepted move for scripts that follow the initial optical admission. It reports exact pairs separately from pairs with all position components within 1 mm, angles within 0.001° and animation phase within 0.001. Both tables retain the same cut requirements. Neither overrides the absolute distributions.

[Page service analysis](install17.py) joins the exact timing pairs to the optical logs. On installation steps it checks the completed page, slot, generation, eviction and next request. It keeps issue-only, quiet and different-state steps separate. A quiet step can still poll the disc. The measured interval starts before planning and ends after service. It includes decoding and validation on the EE. The drive overlaps updates. See the [breakdown](results/install17.json) and the local per-installation table `results/tables/install17.csv`.

Run the [return supplements](reappearance17.py) before visual analysis. The frozen matrix includes two `revisit-film` runs whose stage 12 parser forces photo stride zero. They have telemetry but no exposures. Keep those records. The supplement uses the existing stage 16 parser under an explicit `rephoto` label. Both programs must repeat route 28 for 1,140 steps with only the capture field changed from 0 to 1006 (from step zero, every sixth update). The two further terrain-only return flights remove the rider and houses for a direct image comparison after eviction. Two extra runs of route 28 use parts 2 to remove only the animated rider. For both observations and their preceding updates, the cross-check requires an identical view, cut, plan and town LOD history across the two settings. Compare the animation phase in addition to the base sample. These builds do not enable the optional pose CRC. The qualification receipt accounts for all six extra optical jobs separately from the original 568.

[Visual matching](visual17.py) checks the selected and preceding updates in each exposure. A permutation of refinement records must also reproduce the identical ordered post-cap XYZ stream and phase set. Each movie uses the longest contiguous matching exposure sequence. The frame rate is 60000/1001 divided by the capture stride. Encoding verifies every decoded movie. The delivered PNGs preserve the original RGB bytes. PCSX2 F8 captures during standalone play are independent of these optical comparisons.

[Stationary exposures](stationary17.py) use successive GS samples during the initial hold in all 19 appearance scenes. Check the same camera at every intervening step, including the preceding update, and the same pose, plan, actual cut and sites across builds. Report changes on the fixed border (top 100 rows or outer 50 columns) separately from the animated centre. No pixel values enter the selection. The border includes sky. [The result](results/stationary17.json) says nothing about frames between readbacks or a moving camera.

[Image checks](appearance17.py) measure the old 32 m period on a flat route, spread of detail edges at each mip, and raw changes in the movie pairs. Screen variation includes motion and animation. [Light separation](photometry17.py) predicts differentials from the actual capped geometry and offline palettes. For eight regions, it samples a 16 by 16 grid of terrain intersections with depth 8 to 210 m, excludes the central rider area and any frames with buildings, and reads 3 by 3 pixel patches without a brightness filter. The near-flat crossing also checks the shadow-to-local ratio more than once at each fixed world point. [Slope contrast](slopes17.py) uses neighbouring GS intensities at equal surface distances in two orthogonal directions, on one triangle. It reports the steep subset, a more extreme subset and a control where the two screen-space separations are within 15% of each other. These are measurements of appearance on the final raster. The geometric distortion itself comes from the triangle normal. [Motion replay](stability17.py) traces from the first camera and evaluates identical world XZ points on the next mesh. It measures the motion of the baked component before detail, fog, dither and occlusion by other objects. It keeps forced reductions to 4,500 and 3,000 triangles separate from normal operation.

[Market outlines](skyline17.py) measure the production images after matching them with both ID passes at the current and preceding update. The masks identify pixels and play no role in the brightness calculation. For each of the eleven market views with a colour capture, use every horizontal and vertical link from Bell market to a non-building pixel. Compare the absolute luma difference (0.2126 R + 0.7152 G + 0.0722 B) to local variation. The reference neighbourhood consists of all adjacent horizontal or vertical pairs of non-building pixels, both within eight pixels in each axis of a market pixel. Count each link once. These neighbours can include sky or a character. The [results](results/skyline17.json) include mean and median edge differences, local mean and 90th percentile, and the number of edge links strictly above that percentile. This is a relative image statistic, with no claim of a perceptual threshold. A change to the colours of the surroundings alone can change it.

[Private archives](archive17.py) can be produced outside the checkout. When running the additional tests below, defer the `evidence` archive until after `supplement17.py`. Rerunning the archive command verifies an existing ZIP instead of replacing it. The command below saves the regenerated programs, all four bake outputs, traces and raw GS images. It hashes every input during packaging and reads back each ZIP member. For the historical screening work, pass the optional category `screening` with `--pilot <original-pilot-work>`. That category is not required for reproduction of the release.

~~~powershell
py -3.14 -S -B -u archive17.py "$root/archives" generated fields evidence captures
~~~

## Follow-up for a pressure discontinuity

The first selected build exposed a colour change on the northwest approach when the planner held a grid at phase 16 while the triangle budget omitted it. Pause a qualification between optical jobs with a file named `hold17` in the work directory. The observer stops between batches if it sees `stop-observer`. Remove those files before resuming the same directory. To reproduce the separate check after restoring the release, use a fresh shell in the stage directory.

~~~powershell
. ./environment17.ps1 -Root $root -NorthwestProbe -Pcsx2Dir $emulator17
py -3.14 -S -B -u pressure17.py prepare
py -3.14 -S -B -u pressure17.py
~~~

This builds the original C17a and a pressure variant, authenticates the first DVD, and runs an instrumented validation, uninstrumented heap test, timing pair and separate GS exposures. No special window or image transfer runs on the timed pair. The wide optical log covers 4,000 northwest steps. The photo window covers steps 2,620 through 3,119. The analysis synchronizes on the first admitted movement, then requires equal camera, dragon, cut and building history for the selected and preceding steps. It projects two previously identified world coordinates into the image, rejects the central rider area and checks terrain obstruction. The 5 by 5 windows include the actual dither, detail and motion of the view. Their variation measures the delivered effect at those sites only.

The [offline sweep](settling17.py) takes the original C17a runs for `nw-20-q1`, `nw-40-q1` and `pressure` in the regular experiment directory. It estimates the baked component for the first build and five return curves. Those trials use the reconstructed post-budget surface and never replace the hardware-path comparison. The [validation program](reentry17.py) requests additional dumps during pressure and recovery. The [shade checker](shadeproof17.py) reconstructs the surviving node set from the terminal footprints independently of the EE rank mask and checks the actual colours against the pressure history. It rejects disagreement on the cut, the UVs or the shared edges.

In the isolated northwest environment, follow the first screen with the commands below. The third script compares reuse on and off at the same colour history. The fourth compares rotated tile borders on the ground and checks the extremes of fine texture in five further views.

~~~powershell
py -3.14 -S -B -u pressure17.py --brief prepare screen cost images
py -3.14 -S -B -u retrytest17.py
py -3.14 -S -B -u texturecheck17.py
~~~

For the offline comparison, run `edgeguard17.py` from the C17a timing environment with those original labels. It writes additional tables in the sibling NW17 results folder. Then run `selection17.py` in the northwest environment. That last script only condenses the evidence. It does not choose the winner during a clean release build. C17b no longer requires executing the A screens.

The world projection check measures all 536,870,912 native triangle lifts and the cell classes on 64 equal geographic blocks. The vertex witnesses separately report the stretch of triangles actually carrying fine texture. Run the clean build and tests with the verification scripts from the tip of the branch. The measured-source commit pins the generated inputs and precedes its measurement receipts.

## Check the selected build

Use the [C17c manifest](results/release.json) and [full rebuild procedure](#full-selected-release) for the playable disc. The [verification script](seal17.py) checks the selected build against its generated units, program bytes, offline products and disc images. The final public tree also contains validation and documentation added after the measured program source.

### Earlier screening manifests

The C17b screen used `1d24255e7f82df1e48b9e1964769c2142c3e33ed`. Use [release-b.json](results/release-b.json) to identify its results. [release-a.json](results/release-a.json) records the superseded C17a screen. The two manifests have identical hashes for the parent programs, parent disc and 25 offline products. Their program hashes and optical images differ. The C17b manifest covers 738 generated source units across 17 executables, including the pressure probes. For C17b the verification reports the DVD digest `12c0ed6af734873cd813dd6b33bc75c738d4d4daf568be740072a65112611e61` and the product digest `66d0dd1963904526ab10f570b3ab6f18e984142318f48ddaef33fae8b3abb588`.

## Check a shadow from the playable spawn

[The short flight](walkthrough17.py) starts after the standalone boot receipt. Use the same isolated PCSX2 runtime. Its window is driven through a keyboard mapping for ordinary PS2 buttons and sticks. Square changes flight speed to 40 m/s. Hold R1 for about 3.4 s, then hold the left stick fully right with no camera turn for 27 s. Press Triangle, wait for the landing and walk a few metres. Take off, climb and return to the left. The terrain beneath the rider crosses the penumbra twice. [The sample check](walkthrough17.py) records the first crossing in each direction and reads the closest 2 m FP32 vertex, including the distance and height of the blocking ridge. The F8 snapshots are asynchronous.

For the additional wall-clock check, use a separate clean build, run `disc17.py` and choose `walkthrough17.py --realtime` in place of the ordinary short flight. It omits the host's `-unlimited` option, checks NominalScalar and FramerateNTSC, and records the elapsed time between the first and last valid PAD samples outside the preparation screen. This is a rough host pacing check with a 20-step sampling interval, separate from the per-update guest timing statistics. Keep the two directories separate.

[Terrain threshold crossings](threshold17.py) match the first admitted movement and require exact camera, actor, cut and building state in both arms. With two repeats they require matching states across all four observations. “Newly above twice” means both C16b samples were within 10 ms and both C17c samples exceeded it. Count the reverse change as well. A separate column marks a wait over 2 ms in any of the four observations.

[Wait accounting](impact17.py) uses the original inclusive timing populations. It also checks for late updates in both repeats near the same motion step. Its three-step window on either side is a sensitivity check. [Readmission](readmission17.py) checks all three long flights in each treatment. It follows each reinstalled generation until the next overwrite of that slot. It identifies recorded requests separately from recorded active nodes that survived the triangle budget. [The return check](reappearance17.py) examines repeated views within each build and keeps the separate optical checksums in [trace17.py](trace17.py). After the 568 jobs, two additional optical readbacks repeat the eastern return without buildings or the rider. Building visibility can retain different LODs on approach from the opposite direction. Keep those exposures separate from the terrain-only comparison. The long-route record is sparse. An unknown cut is recorded as null even when all framebuffer pixels match. The four short relocations have dense cut records. [The public receipt](qualification17.py) is written to the private results tables for review before publication. Regeneration of the release uses source and data hashes. Incidental waits, controller samples, preparation durations and frame counts can vary on a new run.

## Inspect the three corner transitions

The supplementary GS probes follow the two largest baked differences on the southwest turn, a close transition on the northeast turn and both original northwest screening sites. Run them after the main matrix in a separate directory. These jobs are not speed samples.

~~~powershell
. ./environment17.ps1 -Root $root -FocusProbe -Pcsx2Dir $emulator17
py -3.14 -S -B -u focus17.py "$root/final" prepare
py -3.14 -S -B -u focus17.py "$root/final" acquire measure
~~~

[The check](focus17.py) authenticates both optical images. It removes the capture window from an in-memory copy of each generated translation unit and requires the complete resulting source digest to agree with the sealed regional control. The original northwestern comparison used the earlier detail texture on both sides. These extra sequences compare the original C16b renderer against the final C17c settings. The northeast pair draws the ground only because the close test point falls in the conservative rider exclusion. Report camera and geometry correspondence with the original trace separately. The measured patch includes all remaining changes from projection, dither, filtering and fog. A world-space change on the mesh need not produce the same numeric change in the final image.

## Check rare changes and repeat a selection from the clean rebuild

The following extra checks retain the data from the original pass. Run [the motion replay](stability17.py) first. Use the same probe directory prepared above, then a different clean rebuild root for confirmation. Supply the actual emulator directory when restoring an optical environment.

~~~powershell
. ./environment17.ps1 -Root $root -FocusProbe -Pcsx2Dir $emulator17
py -3.14 -S -B -u events17.py "$root/final" prepare
py -3.14 -S -B -u events17.py "$root/final" acquire measure
py -3.14 -S -B -u exposures17.py
py -3.14 -S -B -u air17.py "$root/final" prepare acquire
py -3.14 -S -B -u factor17.py "$root/final" prepare acquire measure
py -3.14 -S -B -u south17.py prepare acquire
py -3.14 -S -B -u southreview17.py "$root/final"

# Dot sourcing rebinds $Root in this shell. Keep the primary location.
$first17 = $root
# Produce another clean build using the same five inputs.
$second = 'E:/H17repeat'
./rebuild17.ps1 -Root $second -Owner $owner -Portable
. ./environment17.ps1 -Root $second -Pcsx2Dir $emulator17
py -3.14 -S -B -u disc17.py
py -3.14 -S -B -u walkthrough17.py --realtime
py -3.14 -S -B -u recheck17.py "$first17/final" acquire
py -3.14 -S -B -u cost17.py --partial
py -3.14 -S -B -u recheck17.py "$first17/final" measure
py -3.14 -S -B -u threshold17.py --partial
. ./environment17.ps1 -Root $first17 -Pcsx2Dir $emulator17
py -3.14 -S -B -u air17.py "$first17/focus17" measure
py -3.14 -S -B -u supplement17.py "$first17/focus17" "$second/final"
~~~

[The event pass](events17.py) reconstructs *all* sampled mesh changes exceeding eight luma codes in consecutive updates with the ordinary 7,168-triangle limit. It first checks every compared mesh sample at those times against the saved motion arrays. The pair of generated programs restricts readback to a neighbourhood around each event. Reverting that predicate must reproduce both sealed source digests. Both programs display terrain only. The comparison requires the camera, feet XZ, motion and capped geometry of the timed run at three consecutive steps. It then verifies the colour history by reproducing the same mesh change at the same XZ on the readback trace. A line-of-sight and image margin test can exclude a point. Repeated routes with the same event use one optical pair. Keep the repeated and distinct counts separate. The reported pixel differences include projection, detail, dither and atmosphere. This sample is conditioned on a large change in the new renderer and cannot estimate the prevalence of flicker in the world.

[The event frame exporter](exposures17.py) uses the raw, paired GS samples. It preserves both successive images of the ground in both programs. It records the image indices and the projected coordinates of the same world location, checks the RGB payload after PNG decoding and requires the recorded 1, 3 and 5 pixel square luma averages. The image files remain private. All table rows remain available even if a point is excluded or a second route uses the same exposure.

[Distance fog control](air17.py) rebuilds X17 in the probe directory with just `H17_HAZE` switched off. Normalize that single definition in memory and require the complete measured source digest, input, texture and candidate disc. The eleven market views, home and valley are additional picture captures only. Measure in the primary environment after `skyline17.py`. Match the fixed update and the preceding one including their actual cuts, look up the same masks and compare the ordinary renders to this extra control. Preserve the edge results for both original images and recheck all RGB hashes. The catalogue for each run must match the measured anchored catalogue. The [fog results](results/air17.json) retain the maximum RGB difference, the count of changed market pixels and how many differed by more than one channel code. Each ordinary image is compared separately to the clear version. This comparison never contributes to service times.

[The lighting controls](factor17.py) add 24 optical jobs to the probe root. The four modes compare albedo alone, incidence, incidence with mountain shadow, and all terms including sky access. Different lengths of the embedded assertion paths in the original programs change addresses. Rebuild incidence and full lighting under five-character program names with the same generator and existing optical images. Require identical EE text and identical complete executables after normalizing only the inline material block and the equal-length names in diagnostic paths. Within the block, require identical bytes after the palette and root indices. These checks only read the executables.

The cost tables include all visible samples and two strict intersections across seven programs. The first uses equal update numbers. The second uses the first accepted move, falling back to first visibility. Both require camera, rider, active cut, target plan and building level map equality. Neither depends on measured cost. The separate detail control disables near texturing and its startup priming, so differences with that control include code layout and changes to submission. The illumination comparison changes only precomputed data and diagnostic names.

In the forced cap sequence the timing-dependent animation increment can make the strict intersection nearly empty. The separate `stress-0` and `stress-3` records compare the same update numbers across all seven arms. They still require exact post-cap inputs, plan, settlement map, velocity, animation sample, clip, leg state and actor count. They allow a maximum pairwise spread of 1 mm in each coordinate, 0.001° in each angle and 0.001 in animation phase, applying the earlier route alignment tolerances to the full group. They report the largest spread of the simulation time increment separately. The saved update list and costs at each of the 4,500, 3,000 and restored 7,168 caps make this sensitivity check auditable. None of these bounded samples is added to the strict comparison.

[The southern probe](south17.py) checks two repeatable alignment outliers. It records progress markers around two short windows. At each target it repeats the draw of the prepared frame three times, keeping the prepared data and making an additional flip per draw. It checks hashes of the participating geometry, colours and UV buffers. These six optical runs add work to the guest and are excluded from all timing distributions. [The observer](southreview17.py) checks program and optical identities, matches the two sites, locates microVU log entries between successive guest progress markers, and checks the order of the messages on regular launches. It accepts the earlier A and B measurement roots as optional additional arguments for the [historical comparison](results/south17.json). A reproduction from the final release alone includes C16b, C17c and the six diagnostics.

A microVU tag indicates a program entry point. PCSX2 2.8.2 writes it in [mVUcreateProg](https://github.com/PCSX2/pcsx2/blob/v2.8.2/pcsx2/x86/microVU.cpp#L121-L137) on the [new-program path](https://github.com/PCSX2/pcsx2/blob/v2.8.2/pcsx2/x86/microVU.cpp#L254-L258). Entries sharing an address can have different microcode. The order of the log lines and the change in repeat waits support a possible first-use contribution in this emulator. They cannot assign a fraction of the delay to recompilation or predict physical hardware timing. The original measurements include the entire alignment call.

[The confirmation set](recheck17.py) starts from a second set of byte-identical products. It selects 18 pairs independently of the second-pass timings. It covers the four jobs paused during C17b and their controls, the edge clusters, both short full-scene and terrain-only speeds, the elevated orbit and northwest at 40 m/s. Its comparison requires equal configurations and program identities across rebuilds. Four-way comparisons require matching recorded states. Overall timing counts remain inclusive and independent of those matches. The second sample neither replaces nor enters the first distribution.

## Focus on three visible settlement outliers

The nominal C17c pass contained three visible late updates on the representative routes. Two occurred in the primary paired population. The third was a stationary frame before the pairing window. Keep all three in the raw totals. [This separate check](village17.py) repeats just those three pairs in reverse order after the fixed confirmation set. It uses two new instrumented programs only on the approach with a wait seen at the same position in both earlier candidates. Removing the post-flip marker and redraw block must restore the entire generated source of each program. Like the southern diagnostic, these extra draws do not enter a timing distribution.

Use the same `$first17` and `$second` roots as above. The new comparison optionally accepts two earlier private measurement directories after `--earlier` for the historical columns. Omitting that flag needs only the new recovery and the confirmation copies.

~~~powershell
. ./environment17.ps1 -Root $first17 -FocusProbe -Pcsx2Dir $emulator17
py -3.14 -S -B -u village17.py "$first17/final" prepare acquire
. ./environment17.ps1 -Root $second -Pcsx2Dir $emulator17
py -3.14 -S -B -u village17.py "$first17/final" repeat
. ./environment17.ps1 -Root $first17 -FocusProbe -Pcsx2Dir $emulator17
py -3.14 -S -B -u village17.py "$first17/final" measure --confirmation "$second/final"
. ./environment17.ps1 -Root $first17 -Pcsx2Dir $emulator17
~~~

[The recorded settlement comparison](results/village17.json) also lists every visible late update and lost interval in each source trace. Preserve both the separately marked probes and the unmodified timed launches. A long interval just after the extra presentations is expected in the marked programs.

For a second check of the C16b controller launch in the clean recovery, run `./parentcheck17.ps1 -Root $second -Pcsx2Dir $emulator17` once. Switch back to the second environment and use `archive17.py "$second/archives" parent` to save just the second recovery's parent evidence. The first launch is already included in the primary evidence ZIP.

## Verify controller input and host pacing

A standalone receipt can be checked with `py -3.14 -B padcheck17.py "$first17/final"`, or with a path to the parent game directory. The [input check](padcheck17.py) re-reads the PAD samples from the emulator log and verifies the prefix used for the keyboard script. It lists any tail printed while draining the last capture. Count a sustained direction only if the intended keys are unchanged across three samples. The axis thresholds of 104 and 152 come from stage 15. Distinguish an intended host input, an axis received by the game, and the distance accepted by the controller. A posted message is not an acknowledgement from the guest.

The independent repeat includes a check with the host limiter enabled during the ordinary flight. The [four extra runs](cadence17.py) use the same keyboard route and both PLAY discs without screenshots. Run them after `parentcheck17.ps1` above has established the second C16b boot. Keep both recovery directories. The guest programs and profile are unchanged. The order is C16b, C17c, C17c, C16b. Save the private evidence of the second recovery after this step.

~~~powershell
. ./environment17.ps1 -Root $second -Pcsx2Dir $emulator17
py -3.14 -S -B -u cadence17.py acquire measure compare --primary "$first17/final"
# Both additional flights retain the four original acquisitions.
py -3.14 -S -B -u cadence17.py acquire measure compare --extra-pair --primary "$first17/final"
. ./environment17.ps1 -Root $first17 -Pcsx2Dir $emulator17
~~~

Compare the log timestamps of adjacent 20-update PAD samples after admission. The slow-window list uses 350 ms, approximately 21 nominal periods. Keep absolute elapsed guest steps per host second separate from the timing logger's service times. The wall windows contain host scheduling, rendering, optical emulation and any outstanding work. They cannot establish an individual presentation time or a hardware frame rate. The flight with screenshots also has an independent elapsed time recorded by the host controller.

We expanded the original four by one more C17c and C16b pair after observing a missed input during the first paced C17c flight. Keep that flight. `sampledReadWindows` identifies windows with an outstanding page at either sample. These do not identify the exact start or completion of a transfer, and a read may take place between samples. Compare sites by the page present at the trailing sample on the outward leg and report the position. A missing page in this list is not proof of no read.

[The full controller receipt](results/pad17.json) includes the four long runs, both original valley checks and six extra flights. [The stricter audit](axes17.py) also checks the orthogonal axis, neutral directions, right stick and button mask. It uses exact digital PCSX2 values after three identical intentions. This is specific to the scripted keyboard profile. A physical joystick may have a nonzero centre error.

## Locate presentation delays after the flip

[The six probes](drive17.py) run against unchanged discs from the second recovery. Their **diagnostic ELF override** adds the [1,600-step buffer](drive_probe17.inc) and an end-of-trip dump. The first pair preserves the original post-flip block. The next pair brackets it. The last two retain those brackets and [defer console output](postflip17.inc) during a pending page. The sampling path still runs every 20 updates. All three pairs use the ordinary controller driver at 100%, with HostFS and F8 off. Reserve the interval 400 through 1999 for measurement. Start the dump only at step 2020. The trip ends at step 2060. These guests carry at least 166,400 bytes of additional trace storage and never enter the PLAY memory claim.

~~~powershell
$timing = Join-Path $second 'drive17'
. ./environment17.ps1 -Root $timing -BaseDirectory "$second/base" -Pcsx2Dir $emulator17
$env:H17_BAKE = Join-Path $second 'dane'
py -3.14 -S -B -u drive17.py prepare acquire measure
py -3.14 -S -B -u archive17.py "$second/archives/optical" screening --pilot "$timing/final"
. ./environment17.ps1 -Root $first17 -Pcsx2Dir $emulator17
~~~

[The optical record](results/drive17.json) compares start-to-start and flip-to-flip intervals. Subtract the previous service and flip time from the first or the current service and flip time from the second. Both must give precisely the same number of EE ticks from the previous presentation to the next start. Controller output includes a check and stack accounting in the timed post-flip block. Actual service, calls to issue or poll a read, placement, align and output are available separately in the private CSV. The last row has no following sample. Do not equate delayed console timestamps with presentation times.

## Verify the queued PLAY image

The additional [PLAY entry point](playq17.py) is reproducible with the same five inputs. It compares all 43 regenerated units against the ordinary C17c manifest. The entry point in `game.cpp` wraps the post-flip writes. The other 42 files, baked assets, textures, movement and clock settings remain unchanged. The page extent moves from sector 2077 to 2080. All files on the two disc images except the executable have identical payloads. Keep both receipts.

The [32-line buffer](postflip17.inc) occupies 8,192 bytes plus counters in BSS. A record is formatted when sampled. Only delivery is delayed until no page is outstanding. A full buffer or failed format discards a diagnostic, counts the loss and announces it at the next drain. No wait, retry of the transfer, camera change or skipped input is used to make space. The [small interval counters](post_pulse17.inc) report the previous 100 steps at each hundredth step, starting with a partial span after reveal. They count service over one nominal period separately from missed presentations. The interval ends on the flip at k and includes logging after the previous flip. The post-flip maximum covers the preceding writes, with a one-step shift at span boundaries. The code reports queue depth before the current flush in the next report. Use the complete spans, report the remaining tail and check for `H17 lost-post`. Individual host timestamps of deferred messages no longer locate flips.

~~~powershell
$queued = Join-Path $second 'playq'
. ./environment17.ps1 -Root $queued -BaseDirectory "$second/base" -Pcsx2Dir $emulator17
$env:H17_BAKE = Join-Path $second 'dane'
py -3.14 -S -B -u playq17.py
py -3.14 -S -B -u disc17.py
py -3.14 -S -B -u walkthrough17.py --realtime
py -3.14 -S -B -u axes17.py "$first17/final"
py -3.14 -S -B -u qcheck17.py repeat memory measure
py -3.14 -S -B -u qcheck17.py repeat measure --extra
py -3.14 -S -B -u archive17.py "$second/archives/queued" screening --pilot "$queued/final"
. ./environment17.ps1 -Root $first17 -Pcsx2Dir $emulator17
~~~

[The additional verifier](qcheck17.py) checks the real program at boot and during the long trip, one paced valley trip with F8, three without, 28 memory jobs plus 10 extended jobs. The third trip without F8 was added after the climb input was interrupted in two of the first three trips. Preserve both result sets. The extra memory jobs use the unmodified `minX17` tour program, bound to the same baked data. Only the new PLAY process is charged for its own linked size. The heap bound takes the greater of the standalone high-water mark and the route ledger. [The axis check](results/axes17.json) covers the earlier ordinary controllers as well.

Record failed attempts under their own names. [One interrupted run](results/incomplete17.json) reached the opposite boundary while holding the wrong axis. It is not a successful controller run. The controller saved evidence before the ordinary completion check rejected it. The private evidence includes the original log and screenshots in a separate archive. For that specific data layout only, `qcheck17.py interrupted` rechecks the failed prefix from `$queued/nietrafiony1`. Its historical command still points to the original acquisition directory. Match the retained bytes by digest.

[The supplemental receipt](results/supplement17.json) from [the verifier](supplement17.py) authenticates both sets against the original optical environment and the signed-off program identities. It checks the hashes of the exported frames, the encoded corner sequences and the original and repeated traces. It records counts, exclusions, positions, changes and repeat observations without publishing the images or the machine profile. Run this step before sealing the evidence archives to include the new receipt.

The optional probes write to separate directories. To keep all source traces and their individual SHA-256 digests, run the following in the primary environment after completing the preceding checks. The output directories must be outside the raw input trees. The archive scripts skip the emulator and firmware directories.

~~~powershell
. ./environment17.ps1 -Root $first17 -Pcsx2Dir $emulator17
py -3.14 -S -B -u archive17.py "$first17/archives" evidence
py -3.14 -S -B -u archive17.py "$first17/archives/windows" screening --pilot "$first17/focus17"
py -3.14 -S -B -u archive17.py "$first17/archives/repeat" screening --pilot "$second/final"
~~~

## Check the cost of moving surviving terrain spans

The separate [transfer screen](riseprobe17.py) starts from a verified C17b recovery and uses the same candidate disc. All four probes share one measured pair of recompiled control programs. The script checks their SHA-256 values against the release. To reproduce this historical test, first use the portable rebuild driver from Git commit `abce452da2c4d98b22483df4688fcad6d17cbd5c` in a separate root. That creates the verified C17b inputs under its final directory. Return to this directory for the commands below, with `$root` pointing to the C17b recovery. Use a fresh probe directory and stop any other optical experiment first.

~~~powershell
. ./environment17.ps1 -Root $root -TransferProbe -Pcsx2Dir $emulator17
py -3.14 -S -B -u riseprobe17.py "$root/final" prepare samples costs validate pixels
py -3.14 -S -B -u riseprobe17.py "$root/final" --growth prepare samples costs validate pixels
py -3.14 -S -B -u riseprobe17.py "$root/final" --inline prepare samples costs validate pixels
py -3.14 -S -B -u riseprobe17.py "$root/final" --indexed prepare samples costs validate pixels
py -3.14 -S -B -u transfers17.py
py -3.14 -S -B -u confirm_move17.py acquire indexed
py -3.14 -S -B -u confirm_move17.py verify indexed
~~~

[The additional move path](rise17.py) delays writes when the old source is at a lower offset. It copies in reverse order before emitting changed triangles. It checks bank, count, pass, shape, geometry and colour validity and disallows crossing source ranges. The first experiment schedules both directions on sustained pressure frames. The second keeps the normal single traversal unless the indexed prefix will submit more triangles than the preceding update. The third controls the inlining of the six helpers that appeared as new out-of-line calls in the second EE build. The [fourth variant](ticket17.py) keeps the inputs it just visited when computing the prefix that will fit, including the first split rank of each neighbour. It uses those records to avoid a second traversal when the limit is active. It must still admit the contact cell even if all its triangles are hidden. All four keep the previous surface and shader outputs as the target.

The [repetition](confirm_move17.py) uses seven new pairs from the second pass at nominal virtual clocks. It repeats the same routes with fresh controls, alternating the two executables. It checks all four short speed and layer combinations and the two NW terrain speeds plus NW40 with the actor and settlements. Keep the two passes separate from qualification.

[The independent check](transfers17.py) binds the generated programs to their timed runs and replays the emitted XYZ in the northwest proof window. [The colour check](shadeproof17.py) uses the source atlas and actual capped grids. The GS comparisons cover the two pressure transitions at the same camera and actor states. Screen timing uses separate guests with no framebuffer capture. The decision threshold in the local log was a reduction of at least one fifth in the pooled number of matched terrain updates over 10 ms in NW20 and NW40, or a 0.4 ms lower pooled P99 there. A candidate also needs compatible memory, image, geometry and performance elsewhere. All trials include the original wait conditions.

The gate receipt distributed here omits the firmware digest. Retain the original standalone record and configuration locally when comparing guest profiles.

## Check native screenshot completion

PCSX2 can return from the last F8 request while it is still writing the file. [The shutdown check](shots17.py) releases the last targeted key after the last PAD sample and waits up to ten seconds before terminating that private emulator. It verifies the IEND trailer, CRC and decoded pixels. To check a previous run use `py -3.14 -S -B shots17.py "$root/final/results" "$root/final/results/tables/nativeCheck17.json"`. Preserve any incomplete files with the original raw logs. Exclude them from the viewer. Camera-aligned GS captures in the paired measurements use a different recording path.

## Repeat from a final export

For the additional clean check export this directory with LF bytes at the final commit, use the five archives with the portable script and a fresh root, and compare both manifests before booting either disc. The final controller flight for the queued disc uses host pacing throughout the long route. Keep the final hash and evidence alongside the export to avoid a self-reference.

~~~powershell
$last = 'F:/H17last'
./rebuild17.ps1 -Root $last -Owner $owner -Portable -Pcsx2Dir "$last/no-emulator"
. ./environment17.ps1 -Root $last -Pcsx2Dir $emulator17
py -3.14 -S -B -u disc17.py
py -3.14 -S -B -u padcheck17.py "$last/final"
py -3.14 -S -B -u archive17.py "$last/archives/control" screening --pilot "$last/final"
. ./environment17.ps1 -Root "$last/playq" -BaseDirectory "$last/base" -Pcsx2Dir $emulator17
$env:H17_BAKE = Join-Path $last 'dane'
py -3.14 -S -B -u playq17.py
py -3.14 -S -B -u disc17.py --realtime
py -3.14 -S -B -u qcheck17.py paced-long
py -3.14 -S -B -u archive17.py "$last/archives/queued" screening --pilot "$last/playq/final"
~~~

For the last run, use `paced-long17.json` and `paced-long17.csv` in the PLAY-Q tables directory. The driver checks the paced emulator profile and the ordinary disc boot separately. The stage 16 receipt reports fast travel only for its own `minC` build. The new verifier counts it directly for PLAY-Q from nonzero movement on valid PAD samples outside the preparation panel. It cross-checks the flying, walking and return counts and the position extrema on that same population. A stationary sample can have a slightly larger X after a final movement. Use the complete controller log for the bounds of all sampled positions.

The rebuild invokes `environment17.ps1` in a child script scope. The process environment is shared while the PowerShell parameter `$Root` remains the top-level recovery directory. An earlier dot-sourced call rebound it to `playq` and failed the shared bake path assertion after the main release had passed. Keep the two sibling builds on the same verified `dane` directory. When switching environments interactively, use a variable distinct from `$Root` as shown above.

For a quick CLI check, run `py -3.14 -S -B -u disc17.py --help` in the active environment before launching an emulator. Python 3.14 checks percent substitutions when an option is registered. An earlier help string prevented even an ordinary launch from reaching the emulator. The pacing option now uses plain text.
