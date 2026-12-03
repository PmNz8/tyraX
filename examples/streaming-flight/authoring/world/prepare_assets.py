#!/usr/bin/env python3
"""Prepare exact streaming-flight runtime assets from the canonical PNG tiles."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from PIL import Image


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
TILES = HERE / "tiles"
DEFAULT_ROUTE = HERE.parent / "route.json"
SIDE = 16_384
TILE_ROWS = 2_048
RAW_BYTES = SIDE * SIDE * 2
HISTORIC_PNG = (253_026_383, "b00a60a9c00421b2bfbb53b06df23fec9c0fc54e5cc79e26d72098bb3217c43f")

EXPECTED = {
    "terrain-00.png": (15_154_629, "4aef746f97343005527301ff9b51fddb2bef7e0f64f2270526b159e575e549b1"),
    "terrain-01.png": (15_386_860, "96f3b945adbb3d3cdacafef6c8248f0f9986eddc80be6081b59554a7e5457a12"),
    "terrain-02.png": (15_212_419, "f0761e1c52cb0ecf0d6c87944994193dc1e0b436844c1635ebb878b4332ad5e9"),
    "terrain-03.png": (14_369_703, "96235b0e1fbe44521b765851068a0665116ff059f2c49a2a298bfb3ee8edb360"),
    "terrain-04.png": (15_715_886, "76a6a1235d0eeac9f7fc4aa6e565a04e5839e200eddb02266666e855c47c0b33"),
    "terrain-05.png": (15_097_301, "14f942e41ac12c31f85caf1b962eb8ce131bc0d5a73e5b7cc44775c560163c54"),
    "terrain-06.png": (13_941_247, "7c206db355d3ba2ea0e3a9e6524498b3f5e34da95523e4737d385c02795bd1f6"),
    "terrain-07.png": (13_711_691, "a269554d460bd6889214336a1b4cb9545373c6c83a6544a66540ff5b493dbbfd"),
    "terrain.u16.raw": (RAW_BYTES, "8dfb999b34e03d63289699ff7fb45c21118c845ac07b4e7680135912c721f8b0"),
    "pages.bin": (421_920_768, "48aa8ba6648d96d98245e2fe0ffcf4cd16bfdd03b91a2301fcf8039cf9c69924"),
    "root.bin": (100_918, "27aabc33659d221ece0eba3e55913ca6ff89d1045303f8dc9b0389efb9510afd"),
    "route.bin": (24_992, "ce906eca4bf5b3ce3dd53adc6be8bc4d0a448c4033ee66f519f8c16ce88ed27d"),
    "route.json": (1561, "30ed95f71999f6b2bb762be392715e61c44674c883fc2b0904daab1592453d38"),
}
TILE_NAMES = tuple(f"terrain-{index:02d}.png" for index in range(SIDE // TILE_ROWS))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify(path: Path, name: str) -> str:
    expected_size, expected_hash = EXPECTED[name]
    actual_size, actual_hash = path.stat().st_size, sha256(path)
    if (actual_size, actual_hash) != (expected_size, expected_hash):
        raise RuntimeError(
            f"{name} does not match the baseline: {actual_size} bytes/{actual_hash}; "
            f"expected {expected_size} bytes/{expected_hash}"
        )
    return actual_hash


def run(script: Path, *args: Path | str) -> None:
    subprocess.run(
        [sys.executable, str(script), *(str(arg) for arg in args)],
        cwd=REPO,
        check=True,
    )


def decode_tiles(raw: Path) -> dict[str, str]:
    """Decode bands north-to-south into one canonical little-endian raster."""
    Image.MAX_IMAGE_PIXELS = None
    hashes = {}
    with raw.open("wb") as output:
        for name in TILE_NAMES:
            tile_path = TILES / name
            hashes[name] = verify(tile_path, name)
            with Image.open(tile_path) as image:
                if image.mode != "I;16" or image.size != (SIDE, TILE_ROWS):
                    raise RuntimeError(f"{name} is not a 16384x2048 16-bit grayscale PNG")
                # Pillow's I;16 mode is explicitly little-endian.  Keeping
                # the tile bytes untouched also avoids a second full-tile
                # native-endian buffer on every platform.
                output.write(image.tobytes())
    verify(raw, "terrain.u16.raw")
    return hashes


def write_provenance(output: Path, raw_hash: str, tile_hashes: dict[str, str], elapsed: float) -> None:
    record = {
        "format": "tyrax.streaming-heightmap-raw",
        "version": 2,
        "source_tiles": [
            {
                "file": f"examples/streaming-flight/authoring/world/tiles/{name}",
                "bytes": EXPECTED[name][0],
                "sha256": digest,
                "row_range": [index * TILE_ROWS, (index + 1) * TILE_ROWS],
            }
            for index, (name, digest) in enumerate(tile_hashes.items())
        ],
        "historic_monolithic_png": {
            "bytes": HISTORIC_PNG[0],
            "sha256": HISTORIC_PNG[1],
            "note": "Historical source hash; the monolithic PNG is not tracked.",
        },
        "raw_file": "terrain.u16.raw",
        "raw_bytes": RAW_BYTES,
        "raw_sha256": raw_hash,
        "raster": {
            "size": [SIDE, SIDE],
            "type": "uint16",
            "byte_order": "little-endian",
            "registration": "pixel area",
            "cell_size_m": [0.5, 0.5],
            "origin_m": [-4096.0, -4096.0],
            "row_axis": "+Z (south)",
            "edge_rule": "runtime vertex queries clamp index 16384 to source index 16383",
        },
        "vertical_datum": {
            "offset_m": 120.0,
            "scale_m_per_count": 0.012817578393224996,
            "formula": "Y = 120.0 + uint16 * (840.0 / 65535.0)",
        },
        "elapsed_s": round(elapsed, 3),
    }
    (output / "raw-provenance.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def prepare(output: Path, route_source: Path, keep_raw: bool) -> dict:
    output = output.resolve()
    route_source = route_source.resolve(strict=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    verify(route_source, "route.json")
    existing = {path.name for path in output.iterdir() if path.is_file()}
    allowed = {"pages.bin", "root.bin", "route.bin", "route.json", "world-pack.json", "validation.json", "raw-provenance.json", "terrain.u16.raw"}
    if not existing.issubset(allowed):
        raise RuntimeError(f"Refusing to overwrite unrelated files in {output}: {sorted(existing)}")

    page_script = HERE.parent / "pages" / "bake_world.py"
    route_script = HERE.parent / "make_route.py"
    verify_script = REPO / "examples" / "streaming-flight" / "tests" / "verify_world.py"
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="streaming-flight-raw-", dir=output.parent) as temp:
        raw = Path(temp) / "terrain.u16.raw"
        tile_hashes = decode_tiles(raw)
        raw_hash = EXPECTED["terrain.u16.raw"][1]
        write_provenance(output, raw_hash, tile_hashes, time.monotonic() - started)
        run(page_script, raw, output)
        run(route_script, raw, route_source, output / "route.bin")
        run(verify_script, raw, output, "--out", output / "validation.json")
        verify(output / "pages.bin", "pages.bin")
        verify(output / "root.bin", "root.bin")
        verify(output / "route.bin", "route.bin")
        route = json.loads((output / "route.json").read_text(encoding="utf-8"))
        if route.get("sha256") != EXPECTED["route.bin"][1]:
            raise RuntimeError("route.json does not describe the canonical route.bin")
        pack = json.loads((output / "world-pack.json").read_text(encoding="utf-8"))
        if pack.get("source_sha256") != raw_hash or pack.get("files") != {
            "root.bin": EXPECTED["root.bin"][1],
            "pages.bin": EXPECTED["pages.bin"][1],
        }:
            raise RuntimeError("world-pack.json does not describe the canonical page bake")
        validation = json.loads((output / "validation.json").read_text(encoding="utf-8"))
        if validation.get("max_error_u16") != 0:
            raise RuntimeError("world validation reported a non-zero sample error")
        raw_copy = output / "terrain.u16.raw"
        if keep_raw:
            shutil.copyfile(raw, raw_copy)
        elif raw_copy.exists():
            raw_copy.unlink()

    return {
        "tile_count": len(TILE_NAMES),
        "raw_sha256": raw_hash,
        "pages_sha256": EXPECTED["pages.bin"][1],
        "root_sha256": EXPECTED["root.bin"][1],
        "route_sha256": EXPECTED["route.bin"][1],
        "output": str(output),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="asset directory to create or refresh")
    parser.add_argument("--route", type=Path, default=DEFAULT_ROUTE, help="checked-in route marker JSON")
    parser.add_argument("--keep-raw", action="store_true", help="retain the 512 MiB intermediate raw raster")
    args = parser.parse_args()
    print(json.dumps(prepare(args.output, args.route, args.keep_raw), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
