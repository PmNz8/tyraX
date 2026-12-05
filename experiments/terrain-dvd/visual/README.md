# Resident cut and clipping controls

The visual fixture is a diagnostic-only overlay for the two frozen Stage 2 game translation units. The measured and playable Q executables have separate hashes. The fixture preloads nodes 0 through 20 of corrected E32 from the real DVD files. It publishes the root's four children through the normal complete-quartet operation, then optionally subdivides selected children. The final 32nd frame has a known mixed cut. The diagnostic uses normal StaPip clipping, material, shading and GS depth settings in every arm.

A `QPOSE.CFG` sidecar selects draw-time CPU plane culling, a four-bit child split mask and six IEEE FP32 camera coordinates encoded as hexadecimal words. Both arms use identical camera bits and node geometry. Turning off CPU draw culling submits the complete published set. The selector and renderer's internal BBox, package and triangle clipping settings are unaffected. Each captured payload includes the actual published and submitted node masks, the list-record count, camera bits and raw GS framebuffer. A private PINE mailbox reads the completed block from EE memory.

The capture waits for the renderer, obtains its previous real framebuffer, and uses PS2SDK's `ps2_screenshot` in 16-line bands at the framebuffer's actual GS address and pixel format. It flushes the DMA destination cache after each transfer. The host decodes these native rows into a 448 × 448 PNG. Every run receipt identifies the SW renderer, ISO hash, embedded ELF, catalog, geometry hashes and live ELF entry bytes. HostFS stays disabled. Optional benchmark output attempts on the read-only disc are separate from the successful PINE readbacks.

In the experiment work directory, the reproduction commands are:

```sh
python visual/make_visual_overlay.py source/experiments/terrain-dvd visual/overlay
python buildkit/build_q.py --project s2 --out visual/build --src visual/overlay --repo "$TYRAX_A"
python visual/visual_suite.py --work . --repo "$TYRAX_A" --build visual/build --out visual/results --prune-isos
python visual/coverage.py --results visual/results --pack pack/E32 --raster exports/software_depth.dll
```

The standalone host rasterizer source is supplied with the export evidence. Compile it as a shared library for the host, using its unmangled `render` entry. The software camera uses the archived native projection convention including 512/448 aspect and 0.1 m near distance. The classifier separates this fixture's green-tinted ground from its blue sky. It compares a packed-triangle CPU depth raster to the guest's RGB classification and measures near-plane straddles, distance, top contour and enclosed non-ground regions. This comparison includes rasterization differences and the stock renderer's own clipping. The exact ON/OFF comparison isolates only conservative CPU draw culling.

The configured 0.1 m projection plane, the 0.25 m camera-depth trial from Stage 3 and the effective native clipper threshold are reported independently. `M4x4::perspective` maps positive camera depth to pre-divide Z as `beta - alpha*d`, with `alpha=(far+near)/(far-near)` and `beta=2*far*near/(far-near)`. The fixture sets `clipMargin=-(near+0.15)` and the stock clip code tests `clipNearZ=near+clipMargin`, approximately -0.15 in clip space. The corresponding camera depth is `(beta-clipNearZ)/alpha`, approximately 0.35 m at the recorded projection settings. This distinction matters most for NEAR_CLIP.

The coarse and mixed EDGE controls have the same camera. EDGE splits the near-left quadrant and EDGE_VISIBLE splits the forward-right quadrant. The latter is compared to EDGE_COARSE to measure a visible quartet publication. The three cuts each have their own ON/OFF control. The off-axis RIDGE, camera-inside, four-chunk junction, archived NEAR, additional near-plane close-up and wholly out-of-view case exercise different bound and clipping relationships. The diagnostic verifies the published and submitted cut by mask before comparing any pixels.

## End of the DVD package

The separate EOF probe waits for the real root startup, requests the last catalog node through the regular slot, shader expansion, CD/DVD and CRC paths, then publishes a small result block. It records both actual final-page byte count and file LBA, the slot generation, decoded CRC, read calls, retries, terminal readiness, and whether the resident root still covers the map. A second ISO flips one bit of a finite position float in the last payload. Two further images exercise bad catalog magic and a non-sector-complete geometry file at startup. The read-only harness independently hashes each embedded extent.

```sh
python visual/make_eof_overlay.py source/experiments/terrain-dvd visual/overlay-eof
python buildkit/build_q.py --project s2 --out visual/build-eof --src visual/overlay-eof --repo "$TYRAX_A"
python visual/eof_suite.py --work . --repo "$TYRAX_A" --build visual/build-eof --out visual/eof
```

## Horizon reconstruction

`horizon.py` checks the ready, published and submitted node sets from every actual guest frame in the rich 512 m and whole-map runs. It verifies independently that every distinct published cut has no ancestor overlap and covers all 1,048,576 m², and that actual draw masks reproduce the guest's submitted bag and record counts. At thirteen camera samples per arm it reconstructs the nearest surface from the submitted packed triangles. It also rasterizes the full 2 m source. Radius and hit distance are horizontal X/Z distances. The scope-area calculation integrates circle/rectangle intersections, including clipped map edges and tangent rectangles. The result distinguishes full requested area, conservative before-frustum area, drawn footprint outside the radius and sampled nearest hits beyond the radius. These reconstructed hit distances come from actual EE submission membership and a host depth raster. The GS visual controls have their own measurements.

Use the frozen `route-windows.csv.gz` for the moving route. Archived native `s2-poses.csv` provides the observed pose at frames 1188 and 1980. A structured run plan for the two guest images is supplied with the horizon results. The disc runner should receive absolute paths for its output locations.

```sh
python visual/horizon.py --work . --runs PATH_TO_RICH_RUNS --out horizon --raster exports/software_depth.dll --poses PATH_TO_A_SIGNATURE_RUNS
```
