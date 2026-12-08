"""Compare all completed S5 decisions against the original exact checker on host fixtures."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

DVD = Path(__file__).resolve().parents[1] / "terrain-dvd"


def main(work, cxx):
    results = work / "pilot5/host"
    overlay, = (work / "stage5-overlays").glob("S5-extended-*")
    host = results / "fixture"
    index = work / "inputs/R16/QINDEX.BIN"

    def run(script, *args):
        subprocess.run([sys.executable, "-B", str(DVD / script), *map(str, args)], check=True)

    common = ("--overlay", overlay, "--index", index, "--cxx", cxx)
    run("stage3/host.py", *common, "--out", host, "--witness",
        work / "inputs/stage3/stability/Q2/witness.json")
    run("stage4/cache_tests.py", *common, "--host", host, "--out", results / "cache")
    run("stage4/host_checks.py", *common, "--host", host, "--out", results / "decisions",
        "--control", work / "overlay-S2b", "--fixture", DVD / "stage3/host_fixture.cpp")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--cxx", type=Path, default=os.environ.get("CXX"))
    args = parser.parse_args()
    main(args.work.resolve(), args.cxx.resolve())
