#!/usr/bin/env python3
"""Measure detail retained by a lower-resolution bake.

The comparison is diagnostic only: all runtime LODs must still be derived
from the final 16384 raster.  A BOX reduction gives a conservative cross-scale
check without presenting a resized 4096 raster as source detail.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", type=Path, required=True)
    parser.add_argument("--coarse", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    with Image.open(args.full) as full, Image.open(args.coarse) as coarse:
        if full.mode != "I;16" or coarse.mode != "I;16":
            raise ValueError(f"expected I;16 images, got {full.mode} and {coarse.mode}")
        if full.width != coarse.width * 4 or full.height != coarse.height * 4:
            raise ValueError("expected a 4x resolution ratio")
        reduced = full.resize(coarse.size, Image.Resampling.BOX)
        actual = coarse.load()
        predicted = reduced.load()
        histogram = [0] * 65536
        total = 0
        maximum = 0
        count = coarse.width * coarse.height
        for y in range(coarse.height):
            for x in range(coarse.width):
                delta = abs(int(predicted[x, y]) - int(actual[x, y]))
                histogram[delta] += 1
                total += delta
                maximum = max(maximum, delta)

    remaining = count
    p95 = 0
    for delta, amount in enumerate(histogram):
        remaining -= amount
        if remaining <= count * 0.05:
            p95 = delta
            break
    result = {
        "full": str(args.full),
        "coarse": str(args.coarse),
        "full_resolution": [full.width, full.height],
        "coarse_resolution": [coarse.width, coarse.height],
        "reduction": "4x BOX",
        "samples": count,
        "mean_abs_count_error": total / count,
        "p95_abs_count_error": p95,
        "max_abs_count_error": maximum,
        "mean_abs_height_error_m": (total / count) * (840.0 / 65535.0),
        "p95_abs_height_error_m": p95 * (840.0 / 65535.0),
        "max_abs_height_error_m": maximum * (840.0 / 65535.0),
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
