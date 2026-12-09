# Stage 7 status

**Campaign complete.** The 110 primary PCSX2 boots, one short clean R123 replay, seven views per evaluated image arm, paired RAM controls, injected failure, 120 host scale cases and 12 long holds are recorded. The [report](report.md) keeps R123L experimental. S5 remains the control. There is no pending boot or merge.

The first generated game source had an identifier and include-order error. The first detailed probe had a scope insertion error. Both were fixed before measurement. One offline solve started before the central capture was ready. A temporary progress watcher also failed on a missing entry. The completed receipts were processed successfully afterwards. The 2 MiB renderer exceeded the reserved RAM budget, P123 oscillated on a host hold and R123P3 lost the passing held view. The 512 KiB reduction and the follow-up with P3 are included.

To resume a retained campaign with unchanged inputs, set the [README environment](README.md#windows-setup) and run the verified command in this directory.

```powershell
& $python -B all7.py $work --resume
```

To rebuild only the package from the main and clean directories, choose a new output directory.

```powershell
& $python -B publish7.py $work $fresh "$work\publication-next"
```
