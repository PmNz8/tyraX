# Stage 6 timing contract

Fixed before inspecting new quality. One simulation, terrain update and render per index.
Use the 294,912,000 Hz EE counter. Check the NTSC interval against 12 guest vertical
blanks before pose zero. Use **4,920,115 ticks** per field (59.94 Hz), identical across
boots, provided the measured mean agrees within 0.1%. Record the actual display mode.
A1 uses two fields, A2 one. The fallback for a strict A1 failure is three fields for all
arms in the failed comparison. No time-based sample skipping. A delay above 0.10 ms
moves the remaining schedule forward by the excess, while every original absolute
deadline stays in the log. This avoids bursts. The guest waits without calling game code.

Strict A1 requires all 1,210 pose timestamps within 0.10 ms of their original
deadlines, identical camera words, and no skipped index or epoch. Capture the completed
real target for pose 1188 at +27 ms for two fields, +42 ms for three. Require read start
within 0.10 ms of that absolute target, a common buffer/pose association and read
completion spread at most 0.50 ms. Readback must finish before the next deadline.
A2 captures as soon as the target completes. Report the resulting distortion separately.
A flip timestamp denotes handoff to GS display logic, not the physical scanout.

Default B1 uses the achieved A1 period and the original restart approach (40 m/s
index curve). B2 follows that approach to the turn inclusive and repeats the turn
input for the next seven iterations without publishing. Do not warm, invalidate,
change the TTL or advance terrain during a pacing wait. All gates retain their
original units. A0 and the unmodified Stage 5 build receipts remain separate.
