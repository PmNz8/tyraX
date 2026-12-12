"""Verify the independently built B15, ordinary DVD gameplay and EE controls."""
import re
import sys
import gate16 as gate

sys.path.insert(0, str(gate.KIT / "large-maps-15"))
import lab15 as lab
import timing14


def standalone(folder, arm="minB"):
    c = gate.read(folder / ("controller15.json" if arm == "minB" else "controller16.json"))
    boot = gate.read(folder / arm / "disc/run.json")
    log = (folder / "native/emulog.txt").read_text(errors="replace")
    images = gate.read(folder / "native/captures.json")
    assert c["complete"] and not c["hostfs"] and not c["override"]
    assert not boot["hostfs"] and "-elf" not in boot["flags"] and "-elf" not in c["command"]
    assert c["disc"] == boot["disc"] and c["elf"] == boot["elf"]
    assert c["log"] == gate.digest(folder / "native/emulog.txt")
    assert "H6 FAIL" not in log and "H9 reveal" in log
    assert r"ELF Loading: cdrom0:\TYRAX.ELF;1" in log and "H6 boot route=0 " in log
    mounted = int(re.search(r"H6 mounted DVD type=\d+ pages=(\d+)", log)[1])
    assert mounted == gate.read(folder.parent / "candidate.json")["files"]["PAGES.BIN"]["lba"]
    assert "H6 play frame=900 " in (folder / arm / "disc/guest.txt").read_text(errors="replace")
    for item in images["saved"]:
        assert gate.digest(folder / "native" / item["name"]) == item["sha256"]
    clips = re.findall(r"H9 clip=(\d+) pose=(\d+) phase=\S+ actor=568 props=(\d+)", log)
    data = [s for s in c["samples"] if s["ok"] and not s["panel"]]
    moving = [s for s in data if s["moved"] > 0]
    playback = dict(
        profile=boot["profile"], bios=boot["bios"], pcsx2=boot["application"], bootFlags=boot["flags"],
        hostfs=boot["hostfs"], override=c["override"], disc=c["disc"], elf=c["elf"], pageLBA=mounted,
        clips=sorted({int(x[0]) for x in clips}), poses=sorted({int(x[1]) for x in clips}),
        propPeak=max(int(x[2]) for x in clips), shots=len(images["saved"]), padSamples=len(data),
        steps=max(s["k"] for s in data), pagePeak=max(s["pages"] for s in data),
        busyPages=len({s["busy"] for s in moving if s["busy"] != lab.NONE}),
        walkSamples=sum(not s["fly"] for s in moving), flySamples=sum(s["fly"] for s in moving),
        peakHeight=max(s["h"] for s in moving), maxX=max(s["pos"][0] for s in moving),
        minZ=min(s["pos"][1] for s in moving), returnSamples=sum(s["phase"] == "return" for s in moving),
        stalls=c["stalls"], log=c["log"])
    for key in ("propPeak", "shots", "walkSamples", "flySamples", "returnSamples", "busyPages"):
        assert playback[key] > 0, (key, playback)
    assert len(playback["poses"]) > 1 and len(playback["clips"]) > 1
    assert playback["maxX"] > 32500 and playback["minZ"] < 7700
    if arm == "minC":
        playback["fastSamples"] = sum(s["fast"] != 0 for s in moving)
        assert playback["fastSamples"] and playback["propPeak"] > 16
    return playback


def verify():
    receipt = gate.read(gate.BASE / "reproduction.json")
    ordinary = standalone(lab.RESULTS)
    assert ordinary["profile"] == receipt["profile"]
    assert ordinary["disc"] == receipt["disc"]["sha256"] and ordinary["elf"] == receipt["minB"]
    tests = {}
    for speed in (20, 40):
        label = f"speed{speed}-q1_10_1_3"
        folder = lab.RESULTS / "B15" / label
        info = lab.load(folder / "run.json")
        assert info["profile"] == receipt["profile"] and info["elf"] == receipt["B15"]
        assert info["disc"] == ordinary["disc"] and "-elf" in info["flags"]
        t = timing14.reduce("B15", label)
        m, _, rows = lab.read(folder)
        shown = timing14.populations(rows, m["prepare"])["visible"]
        assert any(r["submitted"] for r in shown) and all(r["actors"] == 568 for r in shown)
        tests[label] = dict(service=t["groups"]["visible"]["service"], resident=t["pages"],
                            peakBuildings=max(r["submitted"] for r in shown),
                            issued=sum(r["start"] != lab.NONE for r in rows),
                            installed=sum(r["done"] != lab.NONE for r in rows),
                            distance=t["metres"], raw=t["source"], config=info["config"])
    result = dict(rebuild=receipt, ordinary=ordinary, timed=tests)
    gate.save(gate.BASE / "gate.json", result)
    if "publish" in sys.argv:
        gate.save(gate.HERE / "results/gate.json", result)
    print("B15 passed", ordinary, tests, flush=True)


if __name__ == "__main__":
    verify()
