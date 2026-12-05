# Flight controller and calibration

The optional survey uses QTEST speed code 120 or 140 to schedule a 20 or 40 m/s horizontal path at 60 simulation ticks/s. It climbs from 32 to 132 m AGL, makes a smooth semicircle, reverses abruptly, descends to 24 m, holds for nine seconds and restarts. The physical speed of the ascending or descending 3D trajectory also includes its vertical component. Ordinary codes 20/40 keep the comparable Stage 1 straight-line path.

The opt-in frozen-fixture overlay preserves the original player entity, pad bindings, view angles and axis deadzones. A full input now moves at 20 metres per simulation second or 40 while holding Sprint (R2). The correction uses the native 3D flight direction including vertical controls, limits simultaneous inputs to the selected speed, and scales movement by the actual game timestep. Historical benchmark cameras enter a separate path. Cross ascends, Square descends, the left stick moves and the right stick turns.

The calibration drives the ordinary PCSX2 pad through the isolated render window. Read-only PINE samples the game clock and the actual player coordinates. It checks three-second straight segments, diagonal input, climb, descent, heading change and release. A separate calibration build with TYRAX_FLIGHT_UNPACED=1 disables the guest limiter. Each boot receipt identifies the actual executable and image. Set TYRAX_WINDOW_PAD_DIR to the parent of the preserved window_pad.py and pass calibrate.py to the Stage 1 disc runner with --control-test and the matching unstripped symbols.

# Pad verification

The read-only PINE calibration records every motion interval and the change in travel direction after right-stick input. If the first turn produces less than two degrees, it preserves that angle and measures a second, longer turn with separate before/after movements. Both attempts remain in the receipt.
