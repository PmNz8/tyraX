"""Resolve nested endFrame times without adding a child to its parent a second time."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import struct
from statistics import median

from read6 import MS, decode, portable, read_csv, write_csv

KINDS = ("Replay Bounds BoxLookup BoxNew BoxRecalc BoxReplace BakedLookup RetainedLookup "
         "BakedAllocate BakeBlock BakeCommit BuildPartial BuildClip Patch Object Packet Send "
         "DrawNow Whole Runs Submit Flush Writeback Complete SequenceWait FenceWait "
         "DmaWait GifWait Cleanup EndRecord DrainWait Flip").split()
FIELDS = ("iteration bank sequence recordSeq commands bags commandHash markers boxPackages "
          "bakedBuilds bakedHits retainedBuilds retainedHits refreshes stampHits packets "
          "vifQwords nativeQwords batches transfers launches lastWaited gsSequence "
          "begin end preReplay preSends").split()
KEYS = "frame tick cache action pos count size box content program prim depth colors sts normals variant".split()
GROUPS = {
    "boxes": "BoxLookup BoxNew BoxRecalc BoxReplace",
    "bake": "BakedAllocate BakeBlock BakeCommit BuildPartial BuildClip Patch",
    "lookup": "BakedLookup RetainedLookup",
    "packets": "Object Packet Send Submit Flush Writeback EndRecord",
    "replayOther": "DrawNow Replay Bounds Whole Runs",
    "waits": "SequenceWait FenceWait DmaWait GifWait DrainWait",
    "present": "Flip",
    "other": "Cleanup Complete",
}
assert sorted(KINDS) == sorted(" ".join(GROUPS.values()).split())


def timeline(case):
    return [{k:int(v) for k,v in r.items()} for r in read_csv(case / "decoded/timeline.csv.gz")]


def analyze(case):
    raw = (case / "guest/payload.bin").read_bytes()
    _, qsize, extra, _ = struct.unpack_from("<4I", raw, len(raw)-16)
    at = qsize + extra
    magic, size, stride, es, count, lost, level, overflow = struct.unpack_from("<8I", raw, at)
    assert magic == 0x36525042 and size == len(raw)-at-16 and (stride,es)==(492,64)
    assert not (lost or overflow or level) and count <= 8192
    data = case / "decoded"
    rows = timeline(case)
    turn = len(rows)-8
    draw = read_csv(data / "keys.csv.gz")
    n, events, mask = decode.read(case / "stream")
    assert n == len(rows)
    ledger = []
    previous, seen = {}, set()
    for i in range(count):
        fields = struct.unpack_from("<16I", raw, at+32+stride*12+es*i)
        e = dict(zip(KEYS, fields))
        f = e["frame"]
        current = rows[f]
        e["guestTick"] = current["set"] + (e["tick"]-current["rawSet"]) % 2**32
        assert e["guestTick"] <= current["ended"]
        key = (e["cache"], *fields[4:])
        stream = (e["cache"], e["pos"])
        action = e["action"]
        reason = {2:"key change",3:"expiry",4:"eviction",5:"hit",6:"refresh"}.get(action)
        if action == 1:
            last = previous.get(key)
            reason = ("TTL" if last and last["action"]==3 else "evicted" if last and last["action"]==4
                      else "new key at known address" if stream in seen else "first address")
        e.update(reason=reason, lastUse="", lastUseTick="", expires="", expiresTick="")
        # All three caches load 250 on a touch and decrement once at the end
        # of the same renderer frame. Resolve the last use at renderer-frame
        # granularity from the observed expiry, never by assuming a wall TTL.
        if action == 3 or reason == "TTL":
            expiry = e if action == 3 else previous[key]
            used = expiry["frame"]-249
            if used >= 0:
                e.update(lastUse=used, lastUseTick=rows[used]["set"],
                         expires=expiry["frame"], expiresTick=expiry["guestTick"])
        previous[key] = e
        seen.add(stream)
        ledger.append(e)
    write_csv(data / "cache.csv.gz", ledger)
    spans, fields, details = [], [], []
    for j in range(12):
        start = at+32+stride*j
        r = dict(zip(FIELDS, struct.unpack_from("<27I", raw, start), strict=True))
        f = r["iteration"]
        assert f == turn-4+j
        row = rows[f]
        assert row["sequence"] == r["sequence"] and r["gsSequence"] == rows[f-1]["sequence"]
        assert row["presentGeneration"] == rows[f-1]["recording"] and r["batches"] == 1
        assert r["bank"] == (row["recording"] & 1)
        assert not r["preReplay"] and not r["preSends"]
        r.update(recording=row["recording"], presented=row["presentGeneration"], context=row["context"],
                 triangles=row["clock_stride1"], packages=row["clock_stride2"], records=row["q_records"])
        fields.append(r)
        own = {}
        for k, kind in enumerate(KINDS):
            calls, inclusive, exclusive = struct.unpack_from("<3I", raw, start+108+12*k)
            assert exclusive <= inclusive <= row["clock_end"], (f,kind,inclusive,exclusive)
            spans.append(dict(iteration=f, scope=kind, calls=calls, inclusiveTicks=inclusive, selfTicks=exclusive))
            own[kind] = exclusive
        ms = {g:sum(own[k] for k in names.split())/MS for g,names in GROUPS.items()}
        ms["residual"] = (row["clock_end"]-sum(own.values()))/MS
        assert ms["residual"] >= 0
        ms["raw"] = row["clock_end"]/MS
        ms["replayInclusive"] = spans[-len(KINDS)]["inclusiveTicks"]/MS
        ms["stallInclusive"] = row["stall"]/MS
        ms["work"] = row["work"]/MS
        ms["period"] = row["period"]/MS
        keys = [tuple(int(v) for k,v in a.items() if k != "iteration") for a in draw if int(a["iteration"]) == f]
        signature = tuple(row[k] for k in ("x","y","z","atX","atY","atZ","q_drawHash","q_records",
                                            "clock_stride1","clock_stride2","revision"))
        signature += (tuple(mask(f,2)),tuple(mask(f,3)),tuple(keys),
                      r["commands"],r["bags"],r["markers"],r["commandHash"])
        types = {str(c):dict(Counter(e["reason"] for e in ledger if e["frame"] == f and e["cache"] == c))
                 for c in (1,2,3)}
        details.append(dict(iteration=f, ms=ms, cache=types, stamps=r["stampHits"],
                            signature=hashlib.sha256(repr(signature).encode()).hexdigest()))
    write_csv(data / "spans.csv.gz", spans)
    write_csv(data / "commands.csv.gz", fields)
    cold = details[4]
    warm = details[5:]
    identical = all(d["signature"] == cold["signature"] for d in warm)
    if case.parent.name.startswith("B2"):
        assert identical
        assert not any(rows[f]["q_cutHash"] or any(e[0]==4 for e in events[f]) for f in range(turn+1,n))
    summary = dict(storage=size, changes=count, dropped=lost, overflow=overflow,
                   sameInput=identical, turn=fields[4], cold=cold, next=details[5],
                   warmMedian={k:median(r["ms"][k] for r in warm) for k in cold["ms"]}, window=details)
    portable.write(data / "components.json", summary)
    print(case.parent.name, "same", identical, "turn", cold["ms"], "keys", cold["cache"],
          "warm", summary["warmMedian"]["raw"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    work = p.parse_args().work.resolve()
    for file in sorted((work / "runs").glob("B*probe*/*/decoded/timing.json")):
        analyze(file.parents[1])
