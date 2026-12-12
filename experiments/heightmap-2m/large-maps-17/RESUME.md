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

The compact results ZIP is used only for comparing reference receipts. The complete kit supplies the build inputs. The optical check boots the regular DVD without HostFS or an ELF substitution. The subsequent telemetry runs use the timed ELF and read the terrain from that same DVD. The launcher removes host throttling while preserving the nominal EE and GS settings, the guest frame limiter and the final fence. Compare guest service times, not wall-clock emulation speed.

## Full selected release

Use the stage 17 directory with LF source bytes. The [release manifest](results/release.json) identifies the measured game source by Git commit, generated units, program inputs, memory layouts, full optical extents and offline data. The [clean driver](rebuild17.ps1) runs without PCSX2. It also reproduces C16b from the pinned archived material and original FP32 inputs. The owner directory contains exactly the five named ZIP inputs checked by [recover24.py](recover24.py). They include the Python packages, compiler, linked library, map, private art and support tools. Keep these owner files private.

On Windows with Python 3.14 x64, the Python launcher, an AVX2 host and a short fresh path, run the following from the LF stage directory. Leave about 40 GB available for regeneration, more for raw captures.

~~~powershell
$root = 'E:/H17-clean'
$owner = 'F:/CD/PS2_ALT/Etap17/Wydanie/odtworzenie'
./rebuild17.ps1 -Root $root -Owner $owner -Portable
~~~

Omit `-Portable` inside the repository to check Git ancestry and compare the upstream export with the pinned checkout again. For that mode choose the original stage 16 owner directory so the independent copy of the map is available next to it. Portable recovery has only the signed-off ZIP inputs and does not rely on Git or on the external duplicate. The hash of the verification result is in `final/results/seal17.json`. [The verifier](seal17.py) re-reads both the DVD file and each embedded extent. The authoring tools, field, palettes, indices and all four packed page files reside under `dane`. Generated EE sources and compiler outputs are in `final/build` and deployable programs in `final/builds`. The playing disc is `final/candidate.iso`. A launch of the bare ELF without the matching DVD has no terrain data source.

## Optical verification

The machine must have the owner's PCSX2 installation and BIOS. The BIOS and captured profiles are excluded from the repository. Use a new work root for a new campaign. In another shell the following commands restore the environment and exercise the release. The optical jobs run serially. The observers can run concurrently in separate shells with the same environment.

~~~powershell
. ./environment17.ps1 -Root $root -Pcsx2Dir 'F:/CD/PS2_ALT/.tyrax-tools/PCSX2'
py -3.14 -S -B -u disc17.py
py -3.14 -S -B -u matrix17.py plan
py -3.14 -S -B -u matrix17.py
py -3.14 -S -B -u observe17.py
py -3.14 -S -B -u observe17.py --bind
py -3.14 -S -B -u shadeproof17.py proof17 verifyX verifyLight
py -3.14 -S -B -u contact17.py
py -3.14 -S -B -u cost17.py
py -3.14 -S -B -u cost17.py --quality
py -3.14 -S -B -u ledger17.py
py -3.14 -S -B -u trace17.py
~~~

The [matrix](matrix17.py) reuses the stage 16 route definitions. Groups can be supplied separately. Completed receipts are skipped. The disc driver sends ordinary inputs only to the new PCSX2 process. Every run with a trace uses an isolated profile, the matching optical image and an instrumented ELF. HostFS carries configuration, counters and proof data. It supplies no streaming payload. Service starts at the beginning of each guest update and ends after the frame fence and release, before the blocking flip. Run the detailed witnesses separately from timing. The [ray observer](observe17.py) uses the original FP32 source, a fresh stage-local cache and a separate post-cap topology pass. Keep the two optical controls for the same speed. Do not select the faster run.

With Windows PowerShell 5 the archived compiler emits diagnostics on standard error even on success. The clean driver preserves them as text when redirecting output and checks each native exit code. This also allows the full command to be logged in one file.

A second directory exposed absolute names in the stripped PS2 binaries. The first independent PLAY differed by 128 bytes in size even though all generated units matched. The builder now maps the GCC assertion prefix to the diagnostic spelling from the measured build with `-fmacro-prefix-map`. This option changes the literal strings only. It never uses the original folder as an input or a destination. The unmodified compiler, SDK and source hashes are still checked. Two tests from a third path reproduced the measured PLAY and the unmodified-renderer regional control byte for byte. The complete comparison includes all seventeen programs, data hashes and four optical images.
