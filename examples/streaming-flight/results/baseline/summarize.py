"""Print the basic timing fields from one streaming-flight frames.csv."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path


TICKS_PER_MS = 294_912.0
DEADLINE_MS = 1000.0 / 60.0


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("frames.csv contains no timing rows")
    # Match NumPy's inverted_cdf method used by the archival analyzer:
    # nearest-rank quantiles, rather than linear interpolation.
    return ordered[max(0, math.ceil(len(ordered) * fraction) - 1)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="record.py output directory")
    args = parser.parse_args()
    path = args.run / "frames.csv"
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    # previous_full_work is the work completed for the following row. The
    # recorder's first row is the route setup sample and is not an interval.
    work = [float(row["previous_full_work"]) / TICKS_PER_MS for row in rows[1:]]
    # Stage counters belong to the frame that just finished, so use the
    # preceding rows. This matches the recorder's interval alignment.
    pack = [float(row["pack_ticks"]) / TICKS_PER_MS for row in rows[:-1]]
    print(f"frames={len(work)}")
    print(f"mean_ms={sum(work) / len(work):.5f}")
    print(f"p99_ms={percentile(work, .99):.5f}")
    print(f"max_ms={max(work):.5f}")
    print(f"deadline_misses={sum(value > DEADLINE_MS for value in work)}")
    print(f"mean_pack_ms={sum(pack) / len(pack):.5f}")


if __name__ == "__main__":
    main()
