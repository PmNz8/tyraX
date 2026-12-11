# Boundary qualification

The restored A12 release booted directly from DVD with HostFS disabled and reached frame 900. On the measured timing ELF the historical east border passed geometric G95 in 462 of 951 visible updates. Its last 256 updates missed the threshold. In eight fixed, fully supplied camera snapshots the original recorded plans ranged from 87.38% to 100%. Removing the conservative split-count cap raised all eight to at least 99.818%.

The uncapped DVD trial passed all 940 shown east-border updates. On the west route its repeated overflow pack cost 12.89 ms on average during the first stationary phase. Reusing the exact projected prefix cost index, applying the finite local footprint allocation and using the first-overflow index reduced the final full-scene west mean service time to 7.021 ms over 3,380 updates. This measurement recorded zero service overruns above 1001/60 ms. The candidate kept the original radius, page pool, M1 updates, object bank and GPU fences.

The stage 13 candidate source is `96e22b72`. Its nominal timing ELF is `831d7a462d906d4f44fdf73b96f42327340d1814a9f4625852e988ac98500e59`. The uninstrumented playable ELF is `cbeb618ac744f19c652922ac4836031a691588dbb36d57a3359bcb461899995a` and the mastered DVD is `11a7748584692b219457e87f3b2a434dc50384b3570b7f87fef55d84c5eb707a`. The nominal profile SHA-256 is `28a11a48331ae8434bd8edbb5e1fe96f5a82ef07ad4d4b6391dd47d7aedc105b`.

All eight paired boundary routes have optical captures. Full-frame independent observation, the timing repeats, minimal memory and package reproduction determine the release decision. A12 remains the release reference during qualification.
