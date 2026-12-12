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
