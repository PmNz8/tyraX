# Historical route capacity validation

This report validates the deterministic PR4 finalization fixture at expanded terrain-bank capacities 128, 256 and 320. The guest follows the same fixed simulation route at 30 and 60 Hz: 120/240 stationary prewarm frames followed by two 36-second laps (2,160/4,320 gameplay rows). Every completed frame is retained in the raw CSV files.

The ordinary 128/256/320 cases use the cache opt-out state (`bag.cacheWholeBody=false`). A separate Cfix320 replay-cache experiment is reported independently below; it must not be interpreted as the ordinary 320 capacity result.

The 128-row source is the recorded B finalization run from `.tyrax-tools/s2-gameplay`. The 256 and 320 private copies use the identical fixture, field data, engine and route configuration, changing only `expandedBufferSlots`. PCSX2 uses the Software Renderer with VSync/host-refresh pacing disabled and isolated portable profiles.

## Route and trajectory integrity

The pose/route comparison covers phase, simulation frame, segment, lap/step, position, simulation time, heading and yaw. Geometry comparison covers triangles, terrain signature, far-submitted extent, geometry/field/strip byte counts and all LOD counts; `aux_bytes` is deliberately excluded because it is pool/cache bookkeeping rather than submitted terrain geometry.

| Case | Rate | Rows | Static prewarm | Gameplay | Warm lap | Pose/route vs 128 | LOD vs 128 | Geometry all frames vs 128 |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| 128 banks | 30 Hz | 2280 | 120 | 2160 | 1080 | baseline | baseline | baseline |
| 256 banks | 30 Hz | 2280 | 120 | 2160 | 1080 | yes | yes | yes |
| 320 banks | 30 Hz | 2280 | 120 | 2160 | 1080 | yes | yes | yes |
| 128 banks | 60 Hz | 4560 | 240 | 4320 | 2160 | baseline | baseline | baseline |
| 256 banks | 60 Hz | 4560 | 240 | 4320 | 2160 | yes | yes | yes |
| 320 banks | 60 Hz | 4560 | 240 | 4320 | 2160 | yes | yes | yes |

All ordinary cases have contiguous gameplay simulation frames, both laps, and a complete stationary prewarm. The 30 Hz and 60 Hz routes also agree at matching simulation times: every second 60 Hz gameplay row has the same pose/heading as the 30 Hz route for 128, 256 and 320 banks.

## Warm second-lap timing (ordinary cache opt-out)

Values are guest milliseconds (`ticks / 294,912`). Each tuple is mean / P95 / P99 / maximum. Period is the complete frame-to-frame interval; frame is measured frame work plus end/alignment. Percentiles use the existing post-integration interpolated convention.

| Case | Rate | Frame mean / P95 / P99 / max (ms) | Period mean / P95 / P99 / max (ms) | >16.67 ms period | >33.33 ms period |
| --- | ---: | ---: | ---: | ---: | ---: |
| 128 banks | 30 Hz | 3.762 / 6.628 / 9.218 / 11.870 | 3.803 / 6.666 / 9.256 / 11.908 | 0 | 0 |
| 256 banks | 30 Hz | 3.735 / 6.437 / 8.445 / 11.077 | 3.780 / 6.476 / 8.484 / 11.115 | 0 | 0 |
| 320 banks | 30 Hz | 3.733 / 6.409 / 8.399 / 10.838 | 3.777 / 6.447 / 8.437 / 10.876 | 0 | 0 |
| 128 banks | 60 Hz | 3.553 / 6.126 / 8.240 / 10.488 | 3.594 / 6.164 / 8.278 / 10.527 | 0 | 0 |
| 256 banks | 60 Hz | 3.530 / 6.021 / 7.674 / 9.221 | 3.573 / 6.059 / 7.712 / 9.259 | 0 | 0 |
| 320 banks | 60 Hz | 3.530 / 6.020 / 7.634 / 9.236 | 3.573 / 6.058 / 7.677 / 9.274 | 0 | 0 |

No warm second-lap period exceeded either 16.67 ms or 33.33 ms in these deterministic routes. This is emulator evidence from the named PCSX2 configuration, not a physical-console guarantee.

## Isolated prewarm and first gameplay frame

The stationary prewarm is reported separately from gameplay. The first gameplay row is the first row after that prewarm, before the route has moved away from its starting point. This prevents cold initialization, prewarm, and steady-state timing from being conflated.

| Case | Rate | Static rows | Static frame P95 / max (ms) | Static period P95 / max (ms) | First frame (ms) | First period (ms) | First terrain (ms) | First LOD0..6 | First buffer (B) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| bank128 | 30 Hz | 120 | 1.103 / 14.857 | 1.135 / 15.801 | 1.075 | 1.109 | 0.438 | 2,3,3,3,3,7,23 | 271552 |
| bank128 | 60 Hz | 240 | 1.103 / 14.857 | 1.136 / 15.801 | 1.074 | 1.108 | 0.438 | 2,3,3,3,3,7,23 | 271552 |
| bank256 | 30 Hz | 120 | 1.103 / 14.887 | 1.135 / 15.827 | 1.075 | 1.109 | 0.438 | 2,3,3,3,3,7,23 | 272064 |
| bank256 | 60 Hz | 240 | 1.103 / 14.887 | 1.135 / 15.827 | 1.074 | 1.108 | 0.438 | 2,3,3,3,3,7,23 | 272064 |
| bank320 | 30 Hz | 120 | 1.102 / 14.886 | 1.134 / 15.827 | 1.075 | 1.108 | 0.438 | 2,3,3,3,3,7,23 | 272320 |
| bank320 | 60 Hz | 240 | 1.103 / 14.886 | 1.136 / 15.827 | 1.075 | 1.109 | 0.438 | 2,3,3,3,3,7,23 | 272320 |
| cfix320 | 30 Hz | 120 | 1.117 / 14.883 | 1.155 / 15.818 | 1.097 | 1.130 | 0.446 | 2,3,3,3,3,7,23 | 272320 |
| cfix320 | 60 Hz | 240 | 1.125 / 14.822 | 1.157 / 15.756 | 1.111 | 1.144 | 0.460 | 2,3,3,3,3,7,23 | 272320 |

The first gameplay frame has the same selected LOD and submitted geometry across ordinary 128/256/320. The larger bank changes the available pool bookkeeping, not the route's actual terrain geometry.

## Visible-set and capacity observations

The stationary stand is at `x=-300, z=-80, height offset=16`. The historical route reaches 123 visible patches, so it does not saturate a 128-bank pool; it is a reproducible route regression, not the near-limit view. The independent refined wide-view scan tested 13,696 poses and found a larger 271-patch default-quality view, which is the relevant stress evidence for selecting a production bound.

| Case | Rate | Static visible patches | Route maximum visible patches (LOD0..LOD6) | Max triangles | Max expanded buffer (B) | Max used EE RAM (B) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 banks | 30 Hz | 44 | 123 (29,18,20,14,11,16,15) | 14400 | 788992 | 21045528 |
| 256 banks | 30 Hz | 44 | 123 (29,18,20,14,11,16,15) | 14400 | 1577984 | 22129416 |
| 320 banks | 30 Hz | 44 | 123 (29,18,20,14,11,16,15) | 14400 | 1646000 | 22212024 |
| 128 banks | 60 Hz | 44 | 123 (29,18,20,14,11,16,15) | 14400 | 788992 | 20934200 |
| 256 banks | 60 Hz | 44 | 123 (29,18,20,14,11,16,15) | 14400 | 1325424 | 21667032 |
| 320 banks | 60 Hz | 44 | 123 (29,18,20,14,11,16,15) | 14400 | 1325680 | 21667544 |

The ordinary 30 Hz high-water expanded-buffer values are 788,992 B (128), 1,577,984 B (256) and 1,646,000 B (320). The 60 Hz route observes 788,992 B, 1,325,424 B and 1,325,680 B respectively because that exact trajectory does not require the full configured bank count at once; these are observed high-water values, not configured capacities.

## Geometry equality

- 30 Hz ordinary 128/256/320: `yes` across ['128', '256', '320']; no mismatch samples.
- 30 Hz ordinary 320 vs Cfix320: `yes` for all 2280 rows; pose/route and LOD counts also `yes` / `yes`.
- 60 Hz ordinary 128/256/320: `yes` across ['128', '256', '320']; no mismatch samples.
- 60 Hz ordinary 320 vs Cfix320: `yes` for all 4560 rows; pose/route and LOD counts also `yes` / `yes`.

The raw frame tables therefore show no geometry divergence from changing 128 to 256 or 320, and no geometry divergence from enabling the Cfix replay-cache policy.

## Cfix320 replay-cache experiment

Cfix320 is an isolated proposed variant, not the ordinary 320 result. Its private source sets `tile.bag.cacheWholeBody` only when `unchangedDraws == ReplayDelay`, with `ReplayDelay = 8`; `unchangedDraws` is reset to zero immediately when the eye/LOD selection changes or streams are rewritten. The route fixture was otherwise unchanged. Both rates completed the full cold prewarm plus two laps, and the cross-rate trajectory check passed.

| Case | Rate | Rows | Warm frame mean / P95 / P99 / max (ms) | Warm period mean / P95 / P99 / max (ms) | Max buffer (B) | Max EE RAM (B) | Geometry vs ordinary 320 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Cfix320 | 30 Hz | 2280 | 3.735 / 6.433 / 8.411 / 10.873 | 3.780 / 6.472 / 8.450 / 10.911 | 1646000 | 22287336 | yes |
| Cfix320 | 60 Hz | 4560 | 3.532 / 6.041 / 7.704 / 9.251 | 3.575 / 6.081 / 7.744 / 9.290 | 1325680 | 21742824 | yes |

On this route the Cfix rows have the same geometry, LOD counts and trajectory as ordinary 320. The timing distributions are close and should be treated as a functional replay-policy check, not as a statistically isolated performance claim; the route does not include a controlled camera-only stationary benchmark beyond its prewarm.

## Reproducer

The fixture and analysis conventions are tied to these repository files:

- `examples/terrain-benchmark/post-integration/height/run_repro.py` and `examples/terrain-benchmark/post-integration/height/analyze.py`: fixed-route generation and percentile conventions.
- `examples/terrain-benchmark/audit/run.py`: isolated PCSX2 `-elf` launch and profile configuration.
- `.tyrax-tools/reg-routes/run_final_route.py`: private two-rate runner; `--variant plain` runs ordinary banks and `--variant cfix` runs Cfix320.
- `.tyrax-tools/reg-routes/analyze_final_route.py`, `write_provenance.py` and `write_route_report.py`: raw CSV analysis, provenance and this report.
- `.tyrax-tools/reg-root/add_replay.py`: adapter that applies the exact eight-unchanged-frame Cfix policy to the instrumented private copy.

From the repository root, after the private copies are prepared and built:

```text
python .tyrax-tools/reg-routes/run_final_route.py --arms 320 --variant plain
python .tyrax-tools/reg-routes/run_final_route.py --arms 320 --variant cfix
python .tyrax-tools/reg-routes/analyze_final_route.py
python .tyrax-tools/reg-routes/write_provenance.py
python .tyrax-tools/reg-routes/write_route_report.py
```

Each route runner rejects an incomplete `done.txt`/row count and retains the complete CSV, phase summary and PCSX2 log. The 128 source remains the historical B capture; 256/320 and Cfix320 are private copies of that same fixture.

### Repeating the route in the optical DS4 game

The [optical route](../optical-route/README.md) runs the same trajectory in the complete DS4 game. It uses a different game loop and timing boundary from the standalone harness above. The public fixture includes the [test patch](../optical-route/route-60.patch), [all completed rows](../optical-route/completed.csv.gz), [phase counts](../optical-route/periods.csv) and [disc hashes](../optical-route/builds.json).

Restore the owned DS4 project and prepare the posed, uninstrumented arm at the desired capacity using the [camera fixture instructions](../camera/README.md). Place the resulting project in a new directory under the checkout. For example, if it is in `work/heightfield-ds4`, run this from the checkout root:

```text
git apply --directory=work/heightfield-ds4 examples/heightfield-flight/results/regression/optical-route/route-60.patch
```

For 30 Hz set `targetHz` to 30 and replace every 4560-row bound with 2280 in the patched file. For the final 320 arm include the stable replay change. Rebuild, export the ISO and cold-boot it. Read the 13 words per row of `flightTable` via PCSX2 PINE when `flightDone` reaches the row count. The optical fixture specifies the pose and LOD hashes used to match the two laps.

## Reproducibility hashes

PCSX2 executable: `982C7C62600A999CF15A25C18349426166C785E7867B2FCC5018D733245B71A3` (15257088 bytes).
PCSX2 normalized conditions: `757FF57B92AC7ED49AFB3547B5E0557018D837C3C3AAB2972BF5508A1A774484`.

| Case | ELF SHA-256 | Route CSV SHA-256 |
| --- | --- | --- |
| bank128 @ 30 Hz | `1DBF73715A4A348C17116E1572F67FDA607EB6A499A25D2FA0F0F997DB95AA31` | `4766A17DFE0F8BDCD70CD8EB87E6B23074A3B2C9BD68317BA73343ECA9BCC841` |
| bank128 @ 60 Hz | `1DBF73715A4A348C17116E1572F67FDA607EB6A499A25D2FA0F0F997DB95AA31` | `500887676E9E198BCDEEB90C811A8A4B8573691E02E368D3E3981BA3ECF9E2D0` |
| bank256 @ 30 Hz | `79E61737D3D41F8A1D23C5D358004198598D7596D2A955439EA67D31519DB6E7` | `171B092CE4CF235BCB3D7B2A256A7CAB481FDF8F305F8B5013A2C0C7B74B76BE` |
| bank256 @ 60 Hz | `79E61737D3D41F8A1D23C5D358004198598D7596D2A955439EA67D31519DB6E7` | `264F506E262A5A93F4EE010AAACBE0E88E9C36BEA9D4AB98B8B386F29352B14B` |
| bank320 @ 30 Hz | `B4987E45BC8AE9FB89825812A4681EF3D605018F573CFBA95F88588311D2B5BA` | `2632FCB77F5E4805D7D265D4618890C1687F8F5E73A3E4C7855D363E9C6BEE03` |
| bank320 @ 60 Hz | `B4987E45BC8AE9FB89825812A4681EF3D605018F573CFBA95F88588311D2B5BA` | `530A60EB6C3DDE7BC83ECEBDD8080FEDF4A7CA38DDB05377430AA3CD1DA4F795` |
| cfix320 @ 30 Hz | `0EAAC895E6F7B7C7A91F07FECD53C686E5AE105DBC3490B14865209522A12A29` | `44C5AEE9FAF3E74DC92E432ACC886FF5F23BB1B7F7809F6CA6D1D6D921988DB3` |
| cfix320 @ 60 Hz | `0EAAC895E6F7B7C7A91F07FECD53C686E5AE105DBC3490B14865209522A12A29` | `27619D2E0D99DB903B718CD7C94E798D5B13C5A8DDD3255B0185239F73A8989F` |

| Engine file | SHA-256 |
| --- | --- |
| `Makefile.base` | `02B8E1B14E63123B5D978271A016A280A06F03AC78ABCB9871D0AF84972F56C9` |
| `libtyra.a` | `D41587884ECA97B3B5FBC628ADFC6AFD2B45D52476187FFDA5474BA22F4F79C1` |

The full absolute paths, sizes, per-profile INI hashes, source hashes and route configurations are in `route-capacity-provenance.json`.

## Files

- `bank128-30hz-route.csv`, `bank128-60hz-route.csv`: historical B timing routes.
- `bank256-30hz-route.csv`, `bank256-60hz-route.csv`: ordinary 256-bank routes.
- `bank320-30hz-route.csv`, `bank320-60hz-route.csv`: ordinary 320-bank comparison routes.
- `cfix320-30hz-route.csv`, `cfix320-60hz-route.csv`: proposed Cfix320 replay-cache routes.
- `*-phase-summary.txt`: guest initialization, prewarm and gameplay phase totals.
- `*-pcsx2.log`: isolated emulator logs for the private runs.
- `route-capacity-summary.json` and `route-capacity-summary.txt`: machine-readable and readable analysis output.
- `route-capacity-provenance.json`: SHA-256/size record for inputs, ELFs, route CSVs, source files, engine files and PCSX2 conditions.
