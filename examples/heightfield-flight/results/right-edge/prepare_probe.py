"""Prepare a standalone PS2 render regression using the playable sample's sources."""
import argparse
from pathlib import Path
import shutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="a new build directory")
    parser.add_argument("--density", choices=(3, 4), type=int, default=4,
                        help="split distance in quarters")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    sample = here.parents[1]
    target = args.destination
    target.mkdir(parents=True, exist_ok=False)
    for folder in ("src", "inc", "res"):
        shutil.copytree(sample / folder, target / folder)
    shutil.copyfile(here / "probe.cpp", target / "src/main.cpp")
    shutil.copyfile(here / "probe.mk", target / "Makefile")
    (target / "bin").mkdir()
    if args.density == 3:
        (target / "bin/three-quarters").touch()


if __name__ == "__main__":
    main()
