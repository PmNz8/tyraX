#!/usr/bin/env python3
"""Convert the final Hesiod PNG to the canonical little-endian raw raster.

This script intentionally does not choose the DVD page container.  The runtime
page packer owns that format, cache policy, and 67x67 halo representation.  A
single raw file remains the source of truth for every LOD and page layout.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from array import array
from pathlib import Path

from PIL import Image


EXPECTED_SIZE = (16384, 16384)
Image.MAX_IMAGE_PIXELS = None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def convert(png_path: Path, raw_path: Path, provenance_path: Path) -> dict:
    started = time.monotonic()
    with Image.open(png_path) as image:
        if image.mode != "I;16":
            raise ValueError(f"expected 16-bit grayscale PNG, got {image.mode}")
        if image.size != EXPECTED_SIZE:
            raise ValueError(f"expected {EXPECTED_SIZE[0]}x{EXPECTED_SIZE[1]}, got {image.size}")
        width, height = image.size
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        with raw_path.open("wb") as output:
            for y in range(height):
                row = image.crop((0, y, width, y + 1)).tobytes()
                values = array("H")
                values.frombytes(row)
                if sys.byteorder != "little":
                    values.byteswap()
                output.write(values.tobytes())

    record = {
        "format": "tyrax.streaming-heightmap-raw",
        "version": 1,
        "source_png": str(png_path),
        "source_png_sha256": sha256_file(png_path),
        "raw_file": str(raw_path),
        "raw_sha256": sha256_file(raw_path),
        "raster": {
            "size": [width, height],
            "type": "uint16",
            "byte_order": "little-endian",
            "registration": "pixel area",
            "cell_size_m": [0.5, 0.5],
            "origin_m": [-4096.0, -4096.0],
            "row_axis": "+Z (south)",
            "edge_rule": "runtime vertex queries clamp index 16384 to source index 16383"
        },
        "vertical_datum": {
            "offset_m": 120.0,
            "scale_m_per_count": 0.012817578393224995,
            "formula": "Y = 120.0 + uint16 * (840.0 / 65535.0)"
        },
        "elapsed_s": round(time.monotonic() - started, 3)
    }
    provenance_path.parent.mkdir(parents=True, exist_ok=True)
    provenance_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--png", type=Path, required=True)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--provenance", type=Path, required=True)
    args = parser.parse_args()
    record = convert(args.png, args.raw, args.provenance)
    print(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
