# Streaming Flight benchmark baseline

These tables summarize two cold boots per build on the mixed course. The
screenshots show the original 75-vertex scalar reference and the combined
99-vertex/VU0 build at the same two stationary cameras. The combined build
sets the defaults for `streaming-flight`.

## Compared builds

- **Reference**: source at `c306cec81c83`, the 4096 m default-horizon
  `baseline-h4096.patch`, 75 vertices per VU1 packet, and the original scalar
  EE packing loop.
- **Combined**: the same world, route, tight local AABB and planner/capacity
  changes, with the VU0 gather packer and 99 vertices per packet. The measured
  build was made by applying `fast.patch` followed by `fast-to-99.patch` from
  the packet-packing trial.

The promoted source corresponds to the combined arm in these files:

| Concern | Promoted source |
| --- | --- |
| 4096 m horizon | [`inc/height_flight.hpp`](../../inc/height_flight.hpp) |
| 99-vertex strip layout and tight AABB traversal | [`src/height_flight.cpp`](../../src/height_flight.cpp) |
| VU0 gather-packer ABI | [`inc/height_flight_vu.hpp`](../../inc/height_flight_vu.hpp) |
| VU0 gather-packer implementation | [`src/height_flight_vu.cpp`](../../src/height_flight_vu.cpp) |

The older reference remains useful as a performance and image control. The
source-history boundary is `c306cec81c83` for the terrain planner/AABB work,
`934d1000` for the measured packet variants, and `f5d22996` for the combined
99-vertex/VU0-packer trial.

### Recreate the 75-vertex control

The tracked [reference-75-scalar.patch](reference-75-scalar.patch) is a
reverse diff from the promoted default to the scalar 75-vertex arm. It leaves
the promoted 4096 m horizon, tight AABB and planner/capacity changes intact,
which is the configuration used by the measurements above. Apply it only in a
disposable checkout or a throw-away generated project:

```powershell
git apply --check examples/streaming-flight/results/baseline/reference-75-scalar.patch
git apply examples/streaming-flight/results/baseline/reference-75-scalar.patch
```

The original `f5d22996` tree used a 1536 m source default; the benchmark
reference additionally applied `baseline-h4096.patch`. Therefore the reverse
patch intentionally does not rewrite `inc/height_flight.hpp`. The three
packing files become byte-identical to their `f5d22996` versions while the
default horizon remains 4096 m for a fair AABB/LOD comparison.

## Mixed-course measurements

Both arms were cold-booted twice. Each run recorded 5,760 frame intervals over
96 guest seconds at 60 Hz with the 8 MiB reservation, `outer=1024` m and
`horizon=4096` m. Work time is emulated PS2 work in milliseconds; the deadline
is 16.667 ms.

| Run | Build | Mean work | P99 work | Deadline misses | Mean pack stage |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Reference | 16.27647 ms | 35.25090 ms | 2,888 | 0.49182 ms |
| 1 | Combined | 15.62795 ms | 34.53340 ms | 2,761 | 0.27332 ms |
| 2 | Reference | 16.32909 ms | 35.32140 ms | 2,881 | 0.49056 ms |
| 2 | Combined | 15.58386 ms | 34.22510 ms | 2,751 | 0.27221 ms |

Across the two runs, the combined arm averaged 15.60591 ms versus 16.30278
ms for the reference: 0.69688 ms (4.28%) less work. The image comparison found
no differing pixels in the 2,082,644-pixel high and low stationary captures
after masking the live HUD rectangles.

The high-flight control was also measured. On the first 160 m/s pass, the
reference was 7.55804 ms mean / 10.62320 ms P99 and the combined arm was 7.24806
ms / 10.26730 ms; neither missed the 16.667 ms deadline. On the stationary
hillside, the corresponding means/P99s were 5.19380/5.47570 ms and
4.88048/5.16090 ms.

## Captures

The images below are the exact stationary samples used by the comparison:

| View | Reference | Combined |
| --- | --- | --- |
| High | ![Reference high view](reference-high.webp) | ![Combined high view](combined-high.webp) |
| Low | ![Reference low view](reference-low.webp) | ![Combined low view](combined-low.webp) |

The source capture manifest recorded these fingerprints:

| Build | ISO SHA-256 | ELF SHA-256 |
| --- | --- | --- |
| Reference | `178c4dc40182d41970a0061311ee4572c1349bba03f9631f5849625d81a638ca` | `4915683c00118d0b6b6efd1cfa4b914089588933279e79cfeaeb0ec47cd34933` |
| Combined | `3fd21623abfdac468be94af0857d6d150548cddd3233fd2e243936a0cf06b575` | `c13e77a6591514f5448c62b60f44f69bf3d0ad471bb385c794584b2185d7a359` |

## Reproduction

`run-config.json` records the route and emulator settings. The commands below
accept externally built reference and combined ISOs and matching unstripped
`.elf.sym` files. They use explicit emulator, `nm` and symbol paths so a
fresh checkout does not depend on this machine's scratch layout. Run them from
the repository root; replace every angle-bracket placeholder.

```powershell
$python = 'python'
$record = 'examples/streaming-flight/tests/record.py'
$pcsx2 = '<path-to-pcsx2-qt.exe>'
$nm = '<path-to-mips64r5900el-ps2-elf-nm.exe>'
$referenceIso = '<path-to-reference.iso>'
$referenceElf = '<path-to-reference.elf.sym>'
$combinedIso = '<path-to-combined.iso>'
$combinedElf = '<path-to-combined.elf.sym>'
$out = 'examples/streaming-flight/results/baseline/runs'
$port = 28968
$common = @('--mode', '1', '--rate', '60', '--seconds', '96', '--reserve',
  '--outer', '1024', '--horizon', '4096')

& $python $record $referenceIso "$out/reference-1" --emulator $pcsx2 --nm $nm `
  --elf $referenceElf --port $port --timeout 420 @common
& $python $record $referenceIso "$out/reference-2" --emulator $pcsx2 --nm $nm `
  --elf $referenceElf --port $port --timeout 420 @common
& $python $record $combinedIso "$out/combined-1" --emulator $pcsx2 --nm $nm `
  --elf $combinedElf --port $port --timeout 540 @common
& $python $record $combinedIso "$out/combined-2" --emulator $pcsx2 --nm $nm `
  --elf $combinedElf --port $port --timeout 540 @common
```

The standard-library-only `summarize.py` prints the mean, P99, maximum and
deadline misses from each resulting `frames.csv`:

```powershell
python examples/streaming-flight/results/baseline/summarize.py `
  examples/streaming-flight/results/baseline/runs/reference-1
python examples/streaming-flight/results/baseline/summarize.py `
  examples/streaming-flight/results/baseline/runs/combined-1
```

The original PCSX2 condition was 2.8.2, Vulkan on Intel UHD 730, stock EE
clock, zero cycle skip, MTVU off, Instant VU1 off, fast CDVD off and VSync off.
The results are emulator measurements only; they do not establish physical
console timing.
