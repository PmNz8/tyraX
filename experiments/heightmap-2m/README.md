# Resident heightfield experiment

H2 starts at PR #5 (34718723955d2e0590358758b1278b694764690b). The checked-in HEIGHT.BIN contains 513 by 513 little-endian floats in metres, row-major from (-512,-512), columns east (+X), rows +Z. See [the verified manifest](inputs/map.json). To repeat extraction use Python 3.14 with NumPy and run `py -3.14 extract.py PATH_TO_STAGE4_INPUTS.tar.xz`. The pinned archive is in experiments/terrain-dvd/stage4/fixtures at 11db1fc65fd18f7ae529dd27fbc3a1230e95a95a. Extraction checks all samples against the text and the five orientation anchors.

## Layout and first profile

The runtime directory adapts examples/streaming-flight at the pinned base. It retains separate tile surfaces, VU0 packing, 99-record packages, VU1 submission, deferred preparation and the eight-frame transition. The Q fixture supplies the ordinary scene, clock, camera and collision storage. Each 64 m bound includes all native samples and the overlapping root cell corners. Convex interpolation on the aligned grids cannot leave that interval. Coverage counts four quadrants per patch (the original counter used the mask value 15).

|LOD|spacing m|patch m|parent split/merge m|distance morph m|
|--:|--:|--:|--:|--:|
|0|2|16|12|7.8–12|
|1|4|32|20|13–20|
|2|8|64|36|23.4–36|
|3|16|128|72|46.8–72|
|4|32|256|144|93.6–144|
|5|64|512|288|187.2–288|
|6|128|1024|root|none|

The original radii have no separate exit hysteresis. The scale is steps/4 for both columns on the right. Initial limits are 384 logical tiles, 320 expanded banks, 192 ordinary children plus near reserve and 177000 preparation ticks. No artificial memory reservation.
