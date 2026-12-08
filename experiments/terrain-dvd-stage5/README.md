# Stage 5 DVD terrain planner pilot

This experiment follows the planner from a stationary surface into 480 frames of flight, and from disc boot to the legacy reversal at frame 1188. Its baseline is the publication commit `161efdc45e34ca39b1637fd2746aa00615eeba08` from PR #6. It descends from the frozen producer `775d87c9ff4035815e4fcbcd79c0be9b144552c6`. The control and experimental overlays are materialized separately. Keeping this directory beside `terrain-dvd` preserves the Stage 4 runner's checksum of its original producer tree.

Use the Windows prerequisites and environment variables in the [Stage 4 setup guide](../terrain-dvd/stage4/PORTABLE.md). The reference SDK uses EE GCC 15.2.0. PCSX2 2.8.2 runs the ISO9660 disc with HostFS disabled and a locally configured BIOS. The frozen manifest pins 137 files, both terrain packs, the EE compiler and the emulator. [Original manifest](../terrain-dvd/stage4/fixtures/inputs.json)

```powershell
$work = "F:\CD\PS2_TEST\stage5-runs"
$s4 = ".\experiments\terrain-dvd\stage4\portable.py"
$s5 = ".\experiments\terrain-dvd-stage5"
py -3 -B $s4 prepare --work $work
py -3 -B $s4 controls --work $work
py -3 -B $s4 smoke --work $work
py -3 -B "$s5\pilot.py" --work $work --boot 1
py -3 -B "$s5\pilot.py" --work $work --boot 1 --arm S4 S4-sync-assessment --measure journal
py -3 -B "$s5\restart.py" $work
foreach ($arm in "S2b64", "S4", "S4-sync-assessment") {
    py -3 -B "$s5\restart.py" $work "$work\pilot5\$arm\history\boot-1\restart"
    py -3 -B "$s5\depth.py" $work "$work\pilot5\$arm\gs\boot-1\legacy" --cxx $env:CXX
}
foreach ($arm in "S4", "S4-sync-assessment") {
    py -3 -B "$s5\read_journal.py" "$work\pilot5\$arm\journal\boot-1\restart" "$work\pilot5\$arm\journal\boot-1\legacy"
}
```

Run emulator commands serially. Each boot number has its own output directory. Reusing the same number verifies and reuses a complete capture. Increment it for an independent cold boot. The matched S2b64 and S4 timing guests must reproduce the published stripped ELF hashes before the runner builds an extended guest. The usual 64 slots, 3 MiB arena, admission limit of 15,000 visible triangles, geometry service budget, FOV of 60 degrees and 448 × 448 camera apply to every arm.

* **History** records desired, ready, published, drawn and queued masks, stream events, cuts and clock rows. Both rich routes start at reset. The paced extended route follows the frame-indexed approach, holds through f1919, and continues at 40 m/s from f1920. Legacy runs through f1209. Use the independent spatial targets and the drawn surface to identify deliveries. The restart oracle reuses the first 1500 frozen rows, extends the same stationary target to f1919 and solves the additional 480 poses from the native height table.
* **GS** runs legacy on the software GS, saves the framebuffer, actual camera, published cut and draw list in one capture, and compares that frame's geometry to native A. The depth analysis verifies the RGB hash, the draw masks and the camera pose. It measures the near band and coverage outside the two-pixel boundaries of both silhouettes.
* **Clock** uses the Stage 4 PLC4 trailer. Planner milliseconds equal `(q_select + q_prepare - pl_service) / 294912`. This includes selection, physical approval, final checks and publication. The subtraction removes the timed geometry and I/O service inside preparation. Work uses `clock_loop` on legacy and `clock_loop - clock_stall` on the paced route. Raw end-of-frame and present-wait ticks remain separate.
* **Journal** records evaluation identity, query kind, target, donor, phase, cursor, deadline, distinct abandonment reasons, completed denials and top-ranked or oldest candidates. A separate 12,288-event buffer protects the original rich stream. Its dropped count includes the unused tail when the guest mailbox cannot fit every diagnostic event. The decoder reports both drop counts. Each transaction event retains its node, lease generation and source bytes. The EE timer measures actual guest work. The original host stub returns zero and cannot validate EE deadlines.

The synchronous diagnostic removes the eight-atom gate, the 95,500-tick gate and the 211,000-tick planner deadline from the same loop. It retains the ownership test and all validation. Its loop guard reports guest error 95 if an evaluation exceeds the maximum number of structural steps times one full lease sweep per step. The clock, rich, journal and film guests have separate optical histories and receipts.

## Candidate and confirmation

S5 adds one rejection test to ordinary split queries. It counts the minimum number of simultaneous slot identities needed to finish the split. Every distinct coarser prerequisite adds three published leaves. Each finer edge neighbour needs its old and new mask at the hand-off. Four children and any separately pinned root also require slots. The test visits the target perimeter and one prerequisite of each coarser neighbour, deduplicating up to eight IDs on the stack. A count over 64 proves that the split cannot fit even with resident source data. A smaller count proceeds through the existing exact checker. Funding queries model their donor first and retain the original checks. All three EE slice limits remain in force. [Slot calculation](slot_bound.inc)

```powershell
py -3 -B "$s5\pilot.py" --work $work --boot 1 --arm S5 --measure history gs clock journal
py -3 -B "$s5\check_bound.py" $work --cxx $env:CXX
py -3 -B "$s5\pilot.py" --work $work --boot 2 --arm S2b64 S5 --measure history gs clock
foreach ($arm in "S2b64", "S5") {
    foreach ($boot in 1, 2) {
        py -3 -B "$s5\restart.py" $work "$work\pilot5\$arm\history\boot-$boot\restart"
        py -3 -B "$s5\depth.py" $work "$work\pilot5\$arm\gs\boot-$boot\legacy" --cxx $env:CXX
    }
}
foreach ($arm in "S4", "S4-sync-assessment", "S5") {
    py -3 -B "$s5\restart.py" $work "$work\pilot5\$arm\journal\boot-1\restart"
    py -3 -B "$s5\read_journal.py" "$work\pilot5\$arm\journal\boot-1\restart" "$work\pilot5\$arm\journal\boot-1\legacy"
}
```

In a fresh checkout, set the same tool variables, point `$fresh` at an empty directory outside the clone and run the following command. It verifies all 137 original inputs, rebuilds the S4 timing control and the S5 guest, and boots the S5 disc for 180 frames. Compare the stripped S5 ELF with the history/clock pilot. PCSX2 saves its own receipt and the number of completed optical reads.

```powershell
py -3 -B ".\experiments\terrain-dvd-stage5\pilot.py" --work $fresh --arm S5 --measure smoke
```
