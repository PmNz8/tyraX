# Reproducing the boundary study

Start from PR 20 and the released stage 12 private analysis kit. Use its PS2DEV, standalone optical image, master FP32, pages, scene and anchors as in [the stage 12 restore procedure](../large-maps-12/RESUME.md). Set `H2ROOT`, `H2WORK`, `H2SRC`, `H2HOST`, `H9_MEDIA`, `H9_RESULTS`, `H2ISO` and the emulator and SDK variables before invoking Python 3.14 x64. Keep the same nominal PCSX2 profile.

Put the measured stage 12 builds B, play, proof and terrain12 under `$H2WORK/builds` as A12, play12, proofA12 and terrainA12, preserving each ELF, build.json and map.json. Run `py -3.14 lab13.py pin`. The control preflight is `py -3.14 lab13.py play12:disc A12:border-q_10_1_3:speed40-check_10_1_3`.

`build13.py ARM:STRATEGY:LOGGER:RENDER` starts with each source byte in the archival manifest. Strategy 0 retains the A12 algorithm and adds only diagnostic routes. Strategy 1 removes the obsolete predicted split cap and retains the actual triangle limit. Strategy 2 additionally uses the interior altitude/view allocation at the boundary. Logger 0 is minimal, 1 records timings and 2 validates the emitted stream. Render 1 uses the full private scene. Ordinary pad controls, radius, M1, DMA and GS fences follow A12.

A boundary label contains the site, speed, repeat, policy, camera and parts, for example `west-40-1_10_1_3`. Use `lab13.py` for the losslessly encoded extended traces. Every frame retains all queue, cut, phase and timing values. Diagnostic compression runs after the measured service ends. For old routes the format is byte-for-byte compatible.

Run `screen13.py east 0 1 2` and `screen13.py open 0 1 2` for the frozen reference rays and open sites. Strategy 3 also centres steep elevated views on their projected ground footprint inside one root tile of a finite edge. `observe13.py ARM:LABEL[:LABEL...]` reconstructs each recorded publication, counts empty reference images separately and keeps the raw hit numerator, denominator and optical source identities.

The final trial uses strategy 11. It has the geometry of strategy 8, a 40% centre-ray displacement on high steep views, and an 80-split floor in the footprint calculation. The first overflowing cover also enters the exact prefix-cost index. In the previous west run, all 24 non-GS service overruns occurred on the first overflow after a fitting cover. Use `matrix13.py short terrain long world open holdout` for the serial nominal campaign and `matrix13.py repeat=SIDE,CORNER hard=SITE memory=SIDE,CORNER witness=SIDE,CORNER film=SIDE,CORNER` for follow-up measurement. `matched13.py`, `audit13.py`, `stream13.py` and `dvd13.py` reproduce the fixed-camera, timing, media and normal disc-input checks.

The private analysis archive includes `odtworzenie.zip` and per-run receipts, raw compressed traces and actual GS excerpts. Extract the inner ZIP into a new directory. Set `H2HOST` to its `host`, `H9_MEDIA` to its `media`, `H2SRC` to the verified master/pages directory and `H9_RESULTS` to a new `results` directory under `H2WORK`. From the extracted `large-maps-13`, run the following commands with the prerequisites in the stage 12 guide.

~~~powershell
py -3.14 -B ../large-maps-12/restore12.py play "$env:H2WORK/builds/play" --source ./results
py -3.14 -B ../large-maps-6/disc6.py $env:H2SRC "$env:H2WORK/writer" "$env:H2WORK/builds/play/H6.elf" "$env:H2WORK/candidate.iso"
$env:H2ISO = "$env:H2WORK/candidate.iso"
py -3.14 -B lab13.py play:disc
py -3.14 -B dvd13.py
~~~

`raysources13.py ARM LABEL` joins each missing reference hit in the original eight frames to exact split identities, phase, DVD requests, current residency, past installation and eviction. `films13.py` exports short excerpts from time-stamped GS readbacks. `package13.py` archives the measured source files by SHA-256 and checks every member of the private evidence package.

`stream13.py endpoints` compares all unique DVD boundary pages at every level with the master. `sampler13.py` compiles the original point sampler and checks the four exact endpoint combinations, neighbouring fractional samples, page boundaries and clamped out-of-world requests. Use `offline13.py geometry stream scene movement` for the post-run independent reductions.

`incidents13.py` retains each over-budget step, long presentation interval and align over 2 ms with the preceding/following candidate steps and a control match. It records when the poses differ. The raw traces retain timings for every phase and all optical decisions.

`results/schedule13.json` orders the emulator receipts by host start and finish. The independent manual-input DVD check also has a wall-clock interval, covering the emulator or the entire input driver.

`entrycost13.py` sums every timed phase spent behind the entry panel, splitting superseded requests. Its visible work totals include the VIF1 submission sequence, terrain bags, nodes and submitted triangles. The optional packet-hook and qword counters are inactive in the nominal ELF.

`deliver13.py` joins these reductions into the boundary CSV and the qualification summary. The public `results/runtime.diff` is the production C++ difference between the pinned A12 and B13 headers. The private evidence archive carries the complete per-update records, replay runtime and GS material.

`replay13.py prepare` seals and extracts the runtime to a fresh directory, rebuilds the two measured ELFs and compares every byte of the mastered DVD. `replay13.py run` boots the disc, performs a normal pad flight to the east side and repeats the independent original border observation on the rebuilt diagnostic ELF using the same optical image.

The DVD input driver binds to the titled TYRAX.ELF render window after reveal and waits for the guest to acknowledge 40 m/s. The private evidence includes a first-attempt receipt in which the initial Qt startup window received the input.

The entry receipt uses the guest time from `main` for the first 500.5 ms deadline and the new request time for each later relocation. It records both bracketing presentations, the 30th update, the independent numerator and denominator, phase progress and actual publication.

`eastreturn13.py build run report` repeats the 6,464 m circuit from (32608, 7488), flying into the interior and back. Its diagnostic driver changes only the journey coordinates, headings and return dwell. The last 256 stationary cuts are fully recorded. The local reread test requires the same page ID on an actual optical installation close to this border on both visits and a recorded eviction before reversal.

`decision13.py` compares repeated service misses at equal world pose and isolates those with align waits at most 0.25 ms in both passes. Its memory limits are fixed byte ceilings. Its long-return examples require an actual eviction before the first reversal and another optical transfer of that ID after the turn.

The private `results/films13/*.rgba.gz` files retain the exact 448 × 448 RGBA buffers for every frame in the delivered excerpts, in the order of the recorded step indices. The adjacent JSON includes the SHA-256 of both the compressed file and the original RGBA bytes.

`dragon13.py` compares the animated flying vertices with the actual emitted surface and the screen rectangle in the two paired northwest passes. It records negative clearance and out-of-frame steps individually.
