# Stage 7 status

The control boots, seven image captures, fault injection, resident payload and the full-route diagnostic library have run. The first game build exposed a generated identifier error and early include ordering. The first extended probe build exposed a scope insertion error. Both were fixed before measurement. An early offline solve reached the central capture before its receipt existed. The later solve used the completed boot.

Resume the measurement scripts from this directory with the environment in the README.

```powershell
& $python -B campaign.py $work B-T1-probe-1-1 B-T2-probe-1-1 B-circuit-probe-1-1
```
