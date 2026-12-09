# H2 backup and host research

[Draft PR 8](https://github.com/PmNz8/tyraX/pull/8) preserves the [complete Stage 4 delivery](https://github.com/PmNz8/tyraX/tree/c832580a9f3cfa66977aa6e0c0528c6d1ce505aa/experiments/heightmap-2m/stage4) at c832580a9f3cfa66977aa6e0c0528c6d1ce505aa. The draft targets codex/h2-stage3. Auto-merge is off. Leave this and the historical [Compact PR 7](https://github.com/PmNz8/tyraX/pull/7) frozen. The earlier 6c11fc80 freeze identifies the renderer before qualification.

The clean head, PR SHA and all eleven remote results blobs matched on 2026-12-09. [Inventory](backup.json) records the Git IDs and SHA-256 values. The [Stage 4 manifest](../stage4/results/manifest.json) identifies the measured links_bounds project, generated sources, library, ELF, benchmark and manual discs, raw captures and analysis dependencies. Follow [verify and play](../stage4/README.md#verify-and-play) or [offline replay](../stage4/README.md#offline-reduction). The [earlier recovery](../stage2/RESUME.md) covers the inputs, player, generator and pinned engine.

New work is isolated on codex/h2-large-maps-pc in experiments/heightmap-2m/large-maps-1. It starts at the delivery SHA. Keep all large rasters and temporary files outside the checkout. See the [experiment instructions](README.md) for reproduction.
