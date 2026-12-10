# Same cuts and policy screen

All costs use guest milliseconds. A subtotal includes Bake, Pack, Begin, UV, Send, drain and GS synchronization with deregistration. Forced media loads, recorded inputs and hashes are outside those brackets. The full runtime below measures the entire service.

## Frozen surface and camera

| Guest | Population | N | Bake | Pack | Begin | UV | Send | Drain | GS | Subtotal | P95 | P99 | Max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed | all | 1415 | 1.4691 | 2.8420 | 0.0611 | 0.3454 | 1.4603 | 0.0039 | 0.1740 | 6.3557 | 8.0666 | 9.5646 | 12.8562 |
| fixed | arrival | 70 | 2.9444 | 2.0978 | 0.0574 | 0.2679 | 1.2151 | 0.0044 | 0.2329 | 6.8199 | 8.8037 | 9.7764 | 9.8095 |
| fixed | creating | 120 | 3.4532 | 2.1018 | 0.0699 | 0.2627 | 1.1961 | 0.0045 | 0.2028 | 7.2911 | 9.8112 | 10.3184 | 10.5272 |
| fixed | dense | 282 | 0.6801 | 2.7747 | 0.0562 | 0.4074 | 1.6956 | 0.0030 | 0.1463 | 5.7634 | 6.0665 | 6.3013 | 6.3682 |
| fixed | moving | 72 | 3.7704 | 1.9284 | 0.0813 | 0.2345 | 1.0339 | 0.0054 | 0.1457 | 7.1997 | 9.5511 | 9.7792 | 9.7800 |
| fixed | peak | 1 | 5.2149 | 2.4139 | 0.0948 | 0.3677 | 1.6175 | 0.0006 | 0.0694 | 9.7789 | 9.7789 | 9.7789 | 9.7789 |
| row | all | 1415 | 1.4657 | 2.5837 | 0.0611 | 0.3453 | 1.4604 | 0.0039 | 0.2072 | 6.1273 | 7.8329 | 9.3259 | 13.2826 |
| row | arrival | 70 | 2.9415 | 1.9057 | 0.0574 | 0.2681 | 1.2155 | 0.0044 | 0.2851 | 6.6776 | 8.6368 | 9.7954 | 10.0689 |
| row | creating | 120 | 3.4506 | 1.9104 | 0.0699 | 0.2628 | 1.1964 | 0.0045 | 0.2457 | 7.1403 | 9.6859 | 10.1775 | 10.2482 |
| row | dense | 282 | 0.6762 | 2.4776 | 0.0562 | 0.4074 | 1.6957 | 0.0030 | 0.1694 | 5.4855 | 5.7848 | 5.9539 | 6.1152 |
| row | moving | 72 | 3.7675 | 1.7599 | 0.0813 | 0.2345 | 1.0338 | 0.0054 | 0.1758 | 7.0583 | 9.2989 | 9.6107 | 9.6353 |
| row | peak | 1 | 5.2118 | 2.1303 | 0.0948 | 0.3677 | 1.6175 | 0.0006 | 0.2126 | 9.6353 | 9.6353 | 9.6353 | 9.6353 |
| parent | all | 1415 | 1.4603 | 2.7858 | 0.0610 | 0.3453 | 1.4577 | 0.0039 | 0.1875 | 6.3015 | 8.0136 | 9.5321 | 11.6012 |
| parent | arrival | 70 | 2.9377 | 2.0467 | 0.0573 | 0.2679 | 1.2131 | 0.0044 | 0.2509 | 6.7781 | 8.8277 | 9.6073 | 9.7641 |
| parent | creating | 120 | 3.4461 | 2.0497 | 0.0698 | 0.2627 | 1.1941 | 0.0045 | 0.2150 | 7.2419 | 9.6645 | 10.3589 | 10.4136 |
| parent | dense | 282 | 0.6703 | 2.7127 | 0.0562 | 0.4074 | 1.6927 | 0.0030 | 0.1580 | 5.7002 | 6.0243 | 6.1107 | 6.2755 |
| parent | moving | 72 | 3.7629 | 1.8791 | 0.0812 | 0.2344 | 1.0322 | 0.0054 | 0.1658 | 7.1610 | 9.5298 | 9.7455 | 9.7768 |
| parent | peak | 1 | 5.2057 | 2.3605 | 0.0947 | 0.3677 | 1.6148 | 0.0006 | 0.1328 | 9.7768 | 9.7768 | 9.7768 | 9.7768 |
| blend | all | 1415 | 1.2279 | 2.8410 | 0.0611 | 0.3453 | 1.4576 | 0.0039 | 0.1960 | 6.1328 | 7.7014 | 8.4895 | 13.6296 |
| blend | arrival | 70 | 2.4460 | 2.0967 | 0.0574 | 0.2679 | 1.2133 | 0.0044 | 0.2715 | 6.3572 | 8.4670 | 9.6367 | 9.9525 |
| blend | creating | 120 | 2.8329 | 2.1008 | 0.0699 | 0.2627 | 1.1943 | 0.0045 | 0.2318 | 6.6969 | 9.1091 | 9.4669 | 9.9525 |
| blend | dense | 282 | 0.6604 | 2.7737 | 0.0562 | 0.4074 | 1.6925 | 0.0030 | 0.1593 | 5.7525 | 6.0465 | 6.1602 | 6.2774 |
| blend | moving | 72 | 2.7121 | 1.9278 | 0.0813 | 0.2345 | 1.0320 | 0.0054 | 0.1821 | 6.1753 | 8.1572 | 8.2564 | 8.2962 |
| blend | peak | 1 | 3.7012 | 2.4131 | 0.0948 | 0.3677 | 1.6148 | 0.0006 | 0.1040 | 8.2962 | 8.2962 | 8.2962 | 8.2962 |
| longer | all | 1415 | 1.4692 | 2.8419 | 0.0611 | 0.3453 | 1.3017 | 0.0088 | 0.1824 | 6.2104 | 7.9413 | 9.4047 | 16.3895 |
| longer | arrival | 70 | 2.9441 | 2.0978 | 0.0574 | 0.2679 | 1.1033 | 0.0084 | 0.2363 | 6.7153 | 8.7351 | 9.4496 | 9.5474 |
| longer | creating | 120 | 3.4531 | 2.1019 | 0.0699 | 0.2627 | 1.0829 | 0.0080 | 0.2126 | 7.1912 | 9.6104 | 10.1310 | 10.3547 |
| longer | dense | 282 | 0.6801 | 2.7747 | 0.0562 | 0.4074 | 1.4961 | 0.0089 | 0.1490 | 5.5725 | 5.8784 | 5.9927 | 6.3311 |
| longer | moving | 72 | 3.7705 | 1.9284 | 0.0813 | 0.2345 | 0.9554 | 0.0098 | 0.1809 | 7.1609 | 9.4188 | 9.5749 | 9.5764 |
| longer | peak | 1 | 5.2149 | 2.4139 | 0.0948 | 0.3677 | 1.3923 | 0.0068 | 0.0838 | 9.5743 | 9.5743 | 9.5743 | 9.5743 |
| combined | all | 1415 | 1.2271 | 2.5442 | 0.0611 | 0.3453 | 1.3015 | 0.0088 | 0.2024 | 5.6905 | 7.2007 | 8.0514 | 16.8823 |
| combined | arrival | 70 | 2.4445 | 1.8739 | 0.0574 | 0.2679 | 1.1033 | 0.0084 | 0.2538 | 6.0092 | 8.0145 | 8.8080 | 8.9870 |
| combined | creating | 120 | 2.8311 | 1.8777 | 0.0699 | 0.2627 | 1.0829 | 0.0080 | 0.2394 | 6.3717 | 8.4907 | 8.8286 | 8.9870 |
| combined | dense | 282 | 0.6599 | 2.4308 | 0.0563 | 0.4074 | 1.4959 | 0.0089 | 0.1688 | 5.2280 | 5.5622 | 5.7439 | 5.8749 |
| combined | moving | 72 | 2.7096 | 1.7301 | 0.0813 | 0.2345 | 0.9553 | 0.0098 | 0.1988 | 5.9194 | 7.6189 | 7.8569 | 7.9121 |
| combined | peak | 1 | 3.6976 | 2.0929 | 0.0949 | 0.3677 | 1.3922 | 0.0068 | 0.1822 | 7.8343 | 7.8343 | 7.8343 | 7.8343 |

Dense means at least 4,700 triangles, no fresh grids and up to eight changed phases. Moving requires at least 30 changed phases and no new grids. Creating needs four or more new grids. Arrival requires a new grid and an installation, which may concern different nodes. Peak is the pressure update 264. These overlapping subsets include preparation. Every row matched both full stream CRCs, triangle count and prefix. Counters is a separate instrumented executable excluded from timing.

## Descriptive fits on matched inputs

| Component | N | R² | RMSE-ms | Intercept-ms | Slopes-µs-per-unit |
|---|---|---|---|---|---|
| bake | 1415 | 0.9957 | 0.0722 | 0.0268 | active 3.22913, new 150.48187, updatedPoints 0.59774 |
| pack | 1020 | 0.9569 | 0.1302 | -0.1237 | vertices 0.10291, leafTests -4.04823, visitedNodes 6.19406, fallbackCells 5.95732, seamTriangles -2.21606 |
| uv | 1415 | 1.0000 | 0.0007 | 0.0002 | vertices 0.02798 |
| send | 2830 | 0.9865 | 0.0482 | 0.1232 | vertices 0.07393, vifSubmissions 25.72919 |

The dependent variables are uninstrumented. The additional validation build observes identical cuts and supplies point counts, tile visits and command counts. Pack excludes the different low-cap algorithm. Leaf tests count visits to the visibility filter. Fallback cells count its explicit cell loop. Send pools the two bag spans, uses actual VIF sequence deltas and includes renderer classification, command generation and internal waits. A submission can cover multiple packages. Predictors correlate. Intercepts are extrapolations and individual slopes are associations, including negative values. See [fits](scaling.json).

## One complete historical flight per screen

| Arm | Mean | P95 | P99 | Max | Over | Percent | Streak | Mean-tri | Turn-mean | Turn-P95 | Geom-passes | Max-gap | Min-percent | Geom375 | Old375 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| engine | 7.1130 | 8.1607 | 8.5825 | 8.9801 | 0 | 0.0000 | 0 | 4506.3038 | 6.8423 | 8.1597 | 760 | 28 | 92.2310 | 92.4480 | 84.8960 |
| belt | 7.2274 | 8.3655 | 8.8348 | 9.8719 | 0 | 0.0000 | 0 | 4549.1975 | 8.0620 | 9.0055 | 787 | 6 | 89.5830 | 96.7010 | 51.9530 |
| predict | 7.2561 | 8.5131 | 8.9675 | 9.6967 | 0 | 0.0000 | 0 | 4571.5200 | 8.3867 | 9.2157 | 800 | 0 | 95.1820 | 96.9620 | 77.3000 |
| steer | 7.3073 | 8.5241 | 8.9874 | 9.6728 | 0 | 0.0000 | 0 | 4607.5600 | 8.3014 | 9.0777 | 800 | 0 | 97.3960 | 99.1320 | 85.5470 |
| short | 7.2842 | 8.4348 | 8.8476 | 9.1616 | 0 | 0.0000 | 0 | 4582.4975 | 8.0215 | 8.8602 | 800 | 0 | 97.5690 | 99.2190 | 86.0240 |
