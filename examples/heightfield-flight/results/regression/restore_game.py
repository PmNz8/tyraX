"""Recreate the input game for the camera experiment in a new directory."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="checkout of the original game revision")
    parser.add_argument("editor", type=Path, help="matching TyraX editor")
    parser.add_argument("destination", type=Path, help="new heightfield-first or heightfield-ds4 directory")
    args = parser.parse_args()
    editor = args.editor.resolve(strict=True)
    target = args.destination.resolve()
    inputs = json.loads((HERE / "fixture-projects.json").read_bytes())[target.name]
    projects = json.loads((HERE / "source-manifest.json").read_bytes())["projects"]
    expected = next(p for p in projects if p["project"] == target.name)
    subprocess.run([sys.executable, args.checkout / "examples/heightfield-flight/create_project.py",
                    target, "--editor", editor], check=True)
    filename = next(target.glob("*.tyra"))
    manifest = json.loads(filename.read_bytes())
    manifest.update(inputs["project"], settings=expected["config"])
    write_json(filename, manifest)
    player, = (target / "objects").glob("*.json")
    player.unlink()
    write_json(target / "objects" / (inputs["player"]["id"] + ".json"), inputs["player"])
    subprocess.run([editor, "--refresh-gen", target], check=True)
    subprocess.run([editor, "--bake-model-ao", target, "--texbake"], check=True)
    patch = "ds4-local.patch" if target.name == "heightfield-ds4" else "historical-controls.patch"
    # git apply resolves paths against an enclosing worktree. Give it a new root
    # so this reproducer also works when the destination is inside a checkout.
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp)
        paths = ("src/height_flight.cpp", "inc/height_flight.hpp", "src/terrain_game.cpp")
        for name in paths:
            (staging / name).parent.mkdir(exist_ok=True)
            shutil.copyfile(target / name, staging / name)
        subprocess.run(["git", "apply", "--no-index", HERE / patch], cwd=staging, check=True)
        for name in paths:
            data = (staging / name).read_bytes()
            lf = data.replace(b"\r\n", b"\n")
            for candidate in (data, lf, lf.replace(b"\n", b"\r\n")):
                if hashlib.sha256(candidate).hexdigest() == expected["sources"][name]:
                    (target / name).write_bytes(candidate)
                    break
    for folder, hashes in (("", expected["sources"]), ("res", expected["resources"])):
        for name, digest in hashes.items():
            path = target / folder / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"{path} differs from the measured input project")


if __name__ == "__main__":
    main()
