# Stage 7 status

The control boots, seven image captures, fault injection, resident payload and the full-route diagnostic library have run. The first game build exposed a generated identifier error and early include ordering. The first extended probe build exposed a scope insertion error. Both were fixed before measurement. An early offline solve reached the central capture before its receipt existed. The later solve used the completed boot.

The renderer and planner screens have run. The T2 screen selected P123 for integration and the T1 and T2 light renderer runs selected R123. Repeat the controls and run the combined matrix from this directory with the environment in the README.

```powershell
& $python -B campaign.py $work P123-T1-light-1-1 R123P123-T1-light-1-1 R123P123-T2-light-1-1
```
