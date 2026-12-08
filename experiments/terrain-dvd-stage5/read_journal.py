"""Decode the diagnostic event stream, preserving allocation and query identities."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "terrain-dvd/stage3"))
from decode import read

QUERY = ("split", "merge", "waiting", "funding")
PHASE = ("donor", "split", "recovery")
DEFER = ("otherOwner", "atomCount", "atomTicks", "planDeadline")
REV = ("wrap", "cut", "allocation", "fault", "configuration", "occupied", "held", "drawFence", "victimOrder")
REASON = ("shape", "visible", "slots", "arena", "data", "recoverySafety")


def bits(value, names):
    return [name for i, name in enumerate(names) if value & (1 << i)]


def key(target, packed):
    return dict(query=QUERY[packed & 7], target=target, source=packed >> 3)


def decode(run):
    payload = (run / "guest/payload.bin").read_bytes()
    receipt = json.loads((run / "guest/run.json").read_text())
    assert receipt["passed"] and not receipt["hostfs"]
    assert hashlib.sha256(payload).hexdigest() == receipt["payload_sha256"]
    header = struct.unpack_from("<16I", payload)
    trailer = struct.unpack_from("<8I", payload, 64+header[2]*header[3])
    assert trailer[0] == 0x31544451 and trailer[3] == 0
    n, events, _ = read(run)
    records = []
    evals = {}
    for frame in range(n):
        for kind, a, b, c, d in events[frame]:
            if kind < 70:
                continue
            if kind == 70:
                evals[a] = key(b, c)
                row = dict(event="begin", evaluation=a, revision=d, **evals[a])
            elif kind in (71, 74):
                row = dict(event="resume" if kind == 71 else "partial", evaluation=a,
                           phase=PHASE[b & 7], cursor=(b >> 3) & 511, steps=(b >> 12) & 255,
                           reached=bool(b >> 20), atoms=c, ticks=d, **evals.get(a, {}))
            elif kind == 72:
                row = dict(event="complete", evaluation=a, refusal=bits(b, REASON), overflow=bool(b & 256),
                           atoms=c, ticks=d, **evals.get(a, {}))
            elif kind == 73:
                row = dict(event="defer", owner=c, why=bits(d, DEFER), **key(a, b))
            elif kind == 75:
                row = dict(event="abandon", evaluation=a, why=bits(b, ("revision", "unseen")),
                           atoms=c, ticks=d, **evals.get(a, {}))
            elif kind == 76:
                row = dict(event="revision", before=a, changed=bits(b, REV), changedLeases=c, cutRevision=d)
            elif kind == 77:
                row = dict(event="decision", evaluation=c, refusal=bits(d, REASON), fallback=bool(d & 256),
                           **key(a, b))
            elif kind == 78:
                row = dict(event="rank", target=a, plannerBirth=b, place=c & 0x7fffffff, visible=bool(c >> 31),
                           score=struct.unpack("<f", struct.pack("<I", d))[0])
            elif kind == 79:
                row = dict(event="frame", epoch=a, activeParent=None if b==0xffffffff else b,
                           queuedVariants=c, resourceRevision=d)
            elif kind == 80:
                row = dict(event="admit", parent=a, operation=("none","split","merge")[b],
                           beneficiary=None if c==0xffffffff else c, donor=None if d==0xffffffff else d)
            elif kind == 81:
                row = dict(event="reserve", node=a, generation=b, state=("empty","queued","expanding","ready","failed")[c],
                           residentSourceBytes=d)
            elif kind == 82:
                row = dict(event="slotBound", leaves=c, limit=d, **key(a, b))
            else:
                raise ValueError(f"Unknown event {kind}")
            records.append(dict(frame=frame, **row))
    out = run / "journal"
    out.mkdir(exist_ok=True)
    with gzip.open(out / "events.jsonl.gz", "wt", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, separators=(",", ":"))+"\n")
    summary = dict(source=receipt["payload_sha256"], boundedEntries=12288,
                   baseDropped=trailer[3], diagnosticDropped=trailer[7],
                   firstFrame=records[0]["frame"], lastFrame=records[-1]["frame"],
                   events=Counter(r["event"] for r in records),
                   deferred=Counter("|".join(r["why"]) for r in records if r["event"]=="defer"),
                   lostAtoms=sum(r["atoms"] for r in records if r["event"]=="abandon"),
                   lostTicks=sum(r["ticks"] for r in records if r["event"]=="abandon"),
                   revisionComponents=Counter("|".join(r["changed"]) for r in records if r["event"]=="revision"))
    (out / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(run, summary)
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, nargs="+")
    for capture in parser.parse_args().capture:
        decode(capture)
