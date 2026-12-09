"""Unpack one stable PINE message. Never join separate clock, film or terrain boots."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys

import numpy as np
from PIL import Image

from compose import portable
DVD = portable.EXPERIMENT
sys.path[:0] = [str(DVD / "stage3"), str(DVD / "stage2runtime")]
import audit_stream
import decode

MS = 294912
FIELD = 4920115
HEAD = ("events dropped slots live sequence activePage tag0 tag1 read span pageSequence "
        "bootTicks initTicks initRaw clockOrigin video mode buffers " +
        " ".join(f"field{i}" for i in range(12)) +
        " calibrationEnd step count turn flags rowSize traceBytes extraBytes reserved "
        "gsAddress width height psm pixels readGeneration readContext "
        "eventSize headerSize rowCount maxGap wraps storage keyCount overflow").split()
TIMES = "due wait set beforeEnd ended flipIn flipOut readStart readEnd done".split()
WORDS = ("iteration pose epoch rawSet x y z atX atY atZ recording context address pipelined "
         "sequence presentContext presentAddress flips previousReal limiter loop stall "
         "choice parent donor beneficiary revision activePage pageSequence job").split()
PLANNER = "hits misses invalidations evictions steps queries fallback maxOperation service initial topology view resource refresh reused".split()
SLOT = "state id mask generation start blocks done loaded stamp box held published".split()
DRAW = "iteration id mask generation slot stamp box pos color records package material".split()


def write_csv(path, rows):
    with gzip.open(path, "wt", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with gzip.open(path, "rt", newline="") as f:
        return list(csv.DictReader(f))


def distribution(rows):
    return dict(zip(("median", "p95", "p99", "max"), map(float, np.percentile(rows, [50, 95, 99, 100]))))


def unpack(case):
    path = case / "guest/payload.bin"
    receipt = portable.read(path.with_name("run.json"))
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == receipt["payload_sha256"]
    assert receipt["passed"] and not receipt["hostfs"] and receipt["pine_entry"]["matches_elf"]
    assert not receipt["mailbox_words"][4] and not receipt["mailbox_words"][8]
    magic, qsize, extra, size = struct.unpack_from("<4I", raw, len(raw)-16)
    assert magic == 0x36584451
    head = dict(zip(HEAD, struct.unpack_from("<54I", raw, qsize), strict=True))
    assert head["traceBytes"] == qsize and head["extraBytes"] >= extra and head["pixels"] == size
    assert qsize + head["extraBytes"] + size + 16 == len(raw)
    assert not size or head["extraBytes"] == extra
    stride = head["rowSize"]
    assert head["headerSize"] == 216 and stride in (264, 280) and head["eventSize"] == 24
    planner = PLANNER.copy()
    if stride == 280:
        planner[8:8] = ["atoms", "deferred", "abandoned", "continued"]
    assert head["step"] > 0 and not head["dropped"] and not head["overflow"] and head["slots"] == 64
    n = head["rowCount"]
    assert 0 < n == head["count"] <= 1210 and head["maxGap"] < 2**31
    offset = qsize + 216
    def words(keys, count, start):
        fmt = struct.Struct("<" + str(len(keys)) + "I")
        return [dict(zip(keys, fmt.unpack_from(raw, start + i*fmt.size))) for i in range(count)]
    slots = words(SLOT, 64, offset)
    startup = words("tick kind id generation birth detail".split(), head["events"], offset+64*48)
    offset += 64*48 + 256*24
    ticks = struct.unpack_from("<24576I", raw, offset)
    offset += 24576*4
    rows = []
    cameras = bytearray()
    for i in range(n):
        pos = offset + i*stride
        t = struct.unpack_from("<10Q30I" + str(len(planner)) + "I", raw, pos)
        r = dict(zip(TIMES + WORDS + ["pl_" + k for k in planner], t, strict=True))
        cameras.extend(raw[pos+96:pos+120])
        assert r["iteration"] == r["epoch"] == i and r["pose"] == (min(i, head["turn"]) if head["flags"] >= 20 else i)
        assert not r["limiter"] and r["pipelined"] == 1
        assert r["wait"] <= r["set"] <= r["beforeEnd"] < r["ended"] < r["done"]
        assert r["due"] == (rows[0]["due"] if i else r["due"]) + i*head["step"]
        assert (r["set"] + head["clockOrigin"]) % 2**32 == r["rawSet"]
        if i:
            prev = rows[-1]
            assert r["recording"] == prev["recording"]+1 and r["sequence"] > prev["sequence"]
            assert r["context"] != prev["context"] and r["address"] != prev["address"]
        # The capture drains the current target after endFrame. Usually endFrame
        # only presents the prior submission. The last flip stamp wins when two occur.
        count = int(i > 0 and not rows[-1]["readStart"]) + int(bool(r["readStart"]))
        assert r["flips"] == count, (i, r["flips"], count)
        r["presentPose"] = -1
        r["presentGeneration"] = -1
        if count:
            owner = r if r["readStart"] else rows[-1]
            assert r["previousReal"] == r["presentAddress"] == owner["address"]
            assert r["presentContext"] == owner["context"] and r["flipIn"] < r["flipOut"]
            r["presentPose"] = owner["pose"]
            r["presentGeneration"] = owner["recording"]
        r["late"] = r["set"] - r["due"]
        r["paceWait"] = r["set"] - r["wait"]
        r["work"] = r["loop"] - r["paceWait"]  # no VSync throttle, retain the flip cost
        r["period"] = 0 if not i else r["set"] - rows[-1]["set"]
        rows.append(r)
    keys = words(DRAW, head["keyCount"], offset + 1210*stride)
    original = case / "stream"
    guest = original / "guest"
    guest.mkdir(parents=True, exist_ok=True)
    (guest / "payload.bin").write_bytes(raw[:qsize])
    for name in ("STAGE2.CFG", "QTEST.CFG"):
        shutil.copyfile(case / name, original / name)
    portable.write(guest / "run.json", dict(receipt, parentPayload=receipt["payload_sha256"],
                                             payload_sha256=portable.sha(guest / "payload.bin")))
    sys.path.insert(0, str(case.parents[2] / "inputs/kit/disc"))
    import analyze_block_v1
    analyze_block_v1.analyze(guest / "payload.bin")
    light = "-light-" in case.parent.name
    if not light:
        audit_stream.analyze(original, DVD / "regular/regular_patterns.hpp")
    q = read_csv(guest / "frames.csv.gz")
    qh = portable.read(guest / "pilot-summary.json")["header"]
    assert not qh["dropped"] and not qh["lostMemory"] and qh["slots"] == 64 and qh["arenaBytes"] == 3 << 20
    assert qh["rows"] == len(q) == n and qh["bootTicks"] == head["initTicks"]
    if light:
        total, events, masks = n, [[] for _ in range(n)], None
        assert struct.unpack_from("<3I", raw, 64+236*n) == (0x34434c50,76,n)
    else:
        total, events, masks = decode.read(original)
    assert n == total
    out = case / "decoded"
    out.mkdir(exist_ok=True)
    versions = {}
    shots, eventlog = [], []
    for i, (r, sample) in enumerate(zip(rows, q)):
        r.update({k: int(v) for k, v in sample.items() if not k.startswith("mem_")})
        assert r["clock_loop"] == r["loop"] and r["clock_stall"] == r["stall"]
        r["planner"] = r["q_select"] + r["q_prepare"] - r["pl_service"]
        r["endPeriodLessPacing"] = r["clock_period"] - r["paceWait"] if i else 0
        assert r["planner"] >= 0
        for j, (kind, a, b, c, d) in enumerate(events[i]):
            if kind in (4, 10):
                versions[a] = (d & 15, b)
            raw_tick = ticks[len(eventlog)]
            stamp = r["set"] + (raw_tick - r["rawSet"]) % 2**32
            assert r["set"] <= stamp <= r["ended"]
            # S2b already uses 60 for a diagnostic candidate variant. The new
            # accepted transaction marker immediately precedes its reservations.
            tag = ""
            if kind == 60:
                following = events[i][j+1:j+2]
                tag = "admit" if following and following[0][0] == 1 and following[0][4]>>4 == a else "candidate"
            eventlog.append(dict(i=i, kind=kind, id=a, gen=b, birth=c, detail=d, tick=stamp, tag=tag))
        if head["turn"] - 4 <= i < head["turn"] + 8:
            drawn = [k for k in keys if k["iteration"] == i]
            if not light:
                assert sorted(k["id"] for k in drawn) == masks(i, 3)
                assert all(versions[k["id"]] == (k["mask"], k["generation"]) for k in drawn)
            assert sum(k["records"] for k in drawn) == r["q_records"]
        if r["readStart"]:
            assert i == head["turn"] and head["readGeneration"] == r["recording"]
            assert r["ended"] <= r["flipOut"] <= r["readStart"] < r["readEnd"]
            assert r["presentAddress"] == head["gsAddress"] == r["address"]
            assert head["readContext"] == r["context"] and size == 448*448*4 and not head["psm"]
            rgb = np.frombuffer(raw, "u1", count=size, offset=qsize+extra).reshape(448, 448, 4)[:, :, :3]
            Image.fromarray(rgb).save(out / f"legacy-{i}.png")
            shots.append(dict(frame=i, pose=struct.unpack_from("<6f", cameras, i*24),
                              records=r["q_records"], cut={j: versions[j][0] for j in masks(i, 2)},
                              draw={j: versions[j][0] for j in masks(i, 3)},
                              rgbSHA256=hashlib.sha256(rgb.tobytes()).hexdigest()))
    assert bool(size) == (len(shots) == 1) == (head["flags"] < 10)
    if shots:
        portable.write(out / "legacy.json", shots)
    write_csv(out / "timeline.csv.gz", rows)
    write_csv(out / "keys.csv.gz", keys)
    if eventlog:
        write_csv(out / "events.csv.gz", eventlog)
    portable.write(out / "startup.json", dict(header=head, slots=slots, events=startup))
    measured = np.mean([head[f"field{i}"] for i in range(12)])
    assert abs(measured / FIELD - 1) < .001 and (head["video"], head["mode"], head["buffers"]) == (1, 1, 2)
    turn = rows[head["turn"]]
    result = dict(poses=n, cameraSHA256=hashlib.sha256(cameras).hexdigest(), ticksPerField=float(measured),
                  fieldMs=measured/MS, stepMs=head["step"]/MS, wraps=head["wraps"], maxGapMs=head["maxGap"]/MS,
                  startMs=rows[0]["due"]/MS, elapsedMs=(rows[-1]["set"]-rows[0]["set"])/MS,
                  origin=head["clockOrigin"], finalSlipMs=rows[-1]["late"]/MS,
                  speedFraction=(rows[-1]["due"]-rows[0]["due"])/(rows[-1]["set"]-rows[0]["set"]),
                  lateCount=sum(r["late"] > .1*MS for r in rows),
                  firstLate=next((i for i,r in enumerate(rows) if r["late"] > .1*MS), None),
                  longPeriods=[i for i,r in enumerate(rows) if r["period"] > head["step"]+.1*MS],
                  overBudget=sum(r["work"]>10*MS for r in rows[1:]), timeMs={},
                  turn={k:turn[k] / MS for k in ("late", "planner", "work", "period", "clock_end", "stall")},
                  turnTriangles=turn["clock_stride1"], turnPackages=turn["clock_stride2"],
                  turnRecording=turn["recording"], turnSequence=turn["sequence"],
                  turnAgeMs=(turn["set"]-rows[0]["due"])/MS, traceEvents=len(eventlog))
    for k in ("work", "planner", "period", "clock_end", "stall", "late", "paceWait", "endPeriodLessPacing"):
        result["timeMs"][k] = distribution([r[k]/MS for r in rows[1:]])
    if size:
        read = result["capture"] = {k: (turn[k]-turn["due"])/MS for k in ("readStart", "readEnd", "flipOut")}
        read["withinNext"] = turn["readEnd"] < turn["due"]+head["step"]
        read["pose"] = turn["presentPose"]
    portable.write(out / "timing.json", result)
    print(case.parent.name, result["firstLate"], result["finalSlipMs"], result["turn"], result.get("capture"))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("patterns", nargs="*", default=["A*", "B*"])
    a = p.parse_args()
    for pattern in a.patterns:
        for path in sorted((a.work.resolve() / "runs").glob(pattern + "/*/guest/payload.bin")):
            unpack(path.parents[1])
