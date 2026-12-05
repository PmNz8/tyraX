"""Recover the logical game assets from the verified Stage 3 ISO and its own file map."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath


def restore(game, out):
    layout = json.loads((game / "layout.json").read_bytes())
    image = (game / "Skalna-Dolina-etap3.iso").read_bytes()
    if hashlib.sha256(image).hexdigest() != layout["sha256"]:
        raise ValueError("Stage 3 ISO digest differs from its layout.")
    def contents(name):
        entry = layout["files"][name]
        start = entry["lba"] * 2048
        data = image[start:start + entry["size"]]
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(name)
        return data
    expected = {key for key in layout["files"] if "/" in key}
    seen = set()
    for line in contents("TYRAFS.MAP").decode("ascii").splitlines():
        logical, extent = line.split("\t")
        dest = PureWindowsPath(logical)
        name = PureWindowsPath(extent).as_posix()
        if dest.anchor or ".." in dest.parts or not dest.parts or name not in expected or dest in seen:
            raise ValueError(line)
        expected.remove(name)
        seen.add(dest)
        path = out.joinpath(*dest.parts)
        data = contents(name)
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f"Different content at {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    if expected:
        raise ValueError(f"Unmapped game assets: {sorted(expected)}")
    print(f"{len(seen)} verified assets restored from the optical file map.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    restore(args.game, args.out)
