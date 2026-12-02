#!/usr/bin/env python3
"""Summarize disjoint REGPHASE records from TyraX emulator logs."""

from __future__ import annotations

import re
import statistics
import sys
from pathlib import Path


PATTERN = re.compile(
    r"REGPHASE\s+upd=(?P<upd>[0-9.]+)\s+"
    r"scene=(?P<scene>[0-9.]+)\s+"
    r"tail=(?P<tail>[0-9.]+)\s+"
    r"end=(?P<end_observed>[0-9.]+)\s+"
    r"sum=(?P<sum>[0-9.]+)"
)
FIELDS = ("upd", "scene", "tail", "end_observed", "sum")


def read_records(path: Path) -> list[dict[str, float]]:
    records: list[dict[str, float]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = PATTERN.search(line)
        if match:
            records.append({field: float(match.group(field)) for field in FIELDS})
    return records


def main() -> int:
    if len(sys.argv) < 2:
        print(f"usage: {Path(sys.argv[0]).name} LOG [LOG ...]", file=sys.stderr)
        return 2

    for name in sys.argv[1:]:
        path = Path(name)
        records = read_records(path)
        if not records:
            print(f"{path}: no REGPHASE records")
            continue

        tail = records[-20:]
        means = {
            field: statistics.fmean(row[field] for row in tail) for field in FIELDS
        }
        print(
            f"{path}: records={len(records)} latest={len(tail)} "
            + " ".join(f"{field}={means[field]:.3f}" for field in FIELDS)
        )


if __name__ == "__main__":
    raise SystemExit(main())
