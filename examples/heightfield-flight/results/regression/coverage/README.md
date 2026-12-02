# Cfix coverage regressions

This directory contains small visual/count controls run against the current Cfix example sources in `.tyrax-tools/worktrees/pr4/examples/heightfield-flight`, the frozen PR3 mesh sample, and the validated production engine copy in `.tyrax-tools/reg-routes/engine-final`. No PR3 files were changed.

## Mixed ordinary object and terrain

The current Cfix generated flight game was built twice with the same camera and frame-89 capture: once with the ordinary scene and once with the private visible box inserted before the explicit terrain submission. Both images are complete 448 × 448 captures from the same Software Renderer profile.

| Check | Result |
| --- | ---: |
| Standard/mixed framebuffer size | 448 × 448 |
| Total pixels changed by the ordinary object and HUD | 15,605 |
| Changed pixels outside both HUD regions | 4,263 |
| Changed pixels in the foreground band (y=64..99) | 2,824 |
| Terrain triangles in both logs | 11,008 |
| Mixed marker | `MIXED_OBJECT index=1 type=box` |
| Mixed terrain pool counters | `cache_miss=121 native=121 morph=77 pack=93` |

The 4,263-pixel outside-HUD count is the decisive object check; the 15,605 total also includes the dynamic HUD. The ordinary object is visible while the terrain still reports the same selected geometry and cache work. The complete captures are `mixed-standard.png` and `mixed-object-terrain.png`; their source manifests retain the two ELF hashes and diagnostic lines.

## Frozen PR3 control

The unchanged frozen PR3 source at `8894e2123d86018f38580e84908826a30a3dce4d` was rebuilt against the same `engine-final` archive and booted in PCSX2 Software GS. It reached Tyra/VU1 initialization and produced the reset view with the expected HUD values: **TRIS 4,572 = LOD0 2,048 + LOD1 1,120 + LOD2 1,404**. The full window capture is retained privately; `pr3-control.png` is a compact 448 × 278 render thumbnail without the PCSX2 notification overlay. `pr3-control.guest.log` and `pr3-control.json` record the boot and hashes.

The probe renders the fixed frame-40 camera at the original 448 × 448 GS framebuffer and checks the fixture's geometric ground samples against the clear colour:

| Density | Expected ground samples | Missing clear-colour samples | Result |
| ---: | ---: | ---: | --- |
| 0.75× | 51 | 0 | PASS |
| 1× | 49 | 0 | PASS |

This check is deliberately limited to the 51/49 right-edge samples. It does not duplicate the separate 192/16 stress run or the full 640 × 480 image captures. No PR3 files were changed.

## Reproduction

The [original probe generator](../../right-edge/prepare_probe.py) builds the two camera fixtures by accepting `--density 3` or `--density 4`. The [sample checker](../../right-edge/check.py) can verify the retained displayed buffers directly. From this directory run:

```text
python ../../right-edge/check.py cfix-right-edge-0.75x-displayed.ppm --density 3
python ../../right-edge/check.py cfix-right-edge-1x-displayed.ppm --density 4
```

The private probe projects are built from the Cfix source tree with:

```powershell
& .\build.ps1 -EngineRoot F:\CD\PS2_TEST\.tyrax-tools\reg-routes\engine-final `
  -Ps2dev F:\CD\PS2_TEST\.tyrax-tools\data\tyra-editor\toolchain\ps2dev `
  -MsysRoot F:\CD\PS2_TEST\.tyrax-tools\msys64
```

Run the isolated Software Renderer probes and regenerate this directory with:

```powershell
python .tyrax-tools\reg-routes\run_cfix_edge_coverage.py
```

The additional private controls were run with:

```powershell
python .tyrax-tools\reg-routes\run_mixed_current.py
python .tyrax-tools\reg-routes\run_pr3_control.py
```

The runner uses PCSX2 Renderer 13, Host Filesystem enabled, VSync and host-refresh synchronisation disabled, PINE disabled, and `vu1Instant=false`. All emulator profiles are private and are terminated after the probe marker is observed.

## Artifacts

- `cfix-right-edge-0.75x-displayed.ppm` and `cfix-right-edge-1x-displayed.ppm`: displayed framebuffer dumps checked by the regression.
- `cfix-right-edge-0.75x-other.ppm` and `cfix-right-edge-1x-other.ppm`: second framebuffer reads from the same probe.
- `mixed-standard.png` and `mixed-object-terrain.png`: ordinary-scene and mixed-scene controls.
- `pr3-control.png`: compact frozen PR3 render control; `pr3-control.guest.log` is the guest boot log.
- `coverage-manifest.json`: source, fixture, ELF, engine, PCSX2 and profile hashes plus all results.

The validated ELF SHA-256 is `817F7A3E0757C770DC3B5D78134A950CC3F433BE37D295FC7047282B089E9B89`. The engine hashes are recorded in the manifest (`Makefile.base` `02B8E1B14E63123B5D978271A016A280A06F03AC78ABCB9871D0AF84972F56C9`; `libtyra.a` `D41587884ECA97B3B5FBC628ADFC6AFD2B45D52476187FFDA5474BA22F4F79C1`).

The result is PCSX2 evidence only; it does not establish physical-console compatibility.
