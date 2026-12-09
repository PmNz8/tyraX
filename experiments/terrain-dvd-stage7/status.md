# Stage 7 status

The control boots, seven image captures, fault injection, resident payload and the full-route diagnostic library have run. The first game build exposed a generated identifier error and early include ordering. The first extended probe build exposed a scope insertion error. Both were fixed before measurement. An early offline solve reached the central capture before its receipt existed. The later solve used the completed boot.

The full first matrix, corrected interactions and seven-view comparisons have run. R123 preserves the images but exceeds the reserved memory target. P123 oscillates on the extended host hold and R123P3 loses the previously passing held view. The remaining renderer trial specifically reduces Baked memory by 512 KiB. Resume with the environment in the README.

```powershell
& $python -B campaign.py $work R123L-T1-light-1-1 R123L-T1-zero-1-1 R123L-T2-light-1-1 R123L-central-film-1-1 R123L-legacy-film-1-1
```
