"""Replay the archived ordinary PAD route, sampling only PCSX2's native output."""
import os
import inspect
from pathlib import Path
import shutil
import sys
import time

# The archived script itself starts the PS2 program from the DVD, then drives its
# own Qt window. Hotkeys sent here have no dependency on guest readback memory.
STAGE = Path(os.environ["H16_INPUT"])
sys.path.insert(0, str(STAGE))
import input15
from lab15 import WORK, RESULTS, save, digest, load


class NativeShots(input15.Keyboard):
    shots = []

    def __init__(self):
        super().__init__()
        self.down = None
        self.last = -1000

    def apply(self, pid, k, screen, release, keys=None):
        super().apply(pid, k, screen, release, keys)
        scan = self.api.MapVirtualKeyW(0x77, 0)
        if self.down and time.monotonic() - self.down[1] > .065:
            self.api.PostMessageW(self.down[0], 0x101, 0x77, 1 | (scan << 16) | (3 << 30))
            self.down = None
        gap = 100 if k < 1500 else (420 if k < 4000 or k > 27900 else 2100)
        if self.windows and not self.down and k - self.last >= gap:
            target = self.windows[0][0]
            posted = self.api.PostMessageW(target, 0x100, 0x77, 1 | (scan << 16))
            self.down = (target, time.monotonic())
            self.last = k
            self.shots.append([k, time.time(), bool(posted)])


def run(arm="minB"):
    assert arm in ("minB", "minC")
    # Keep the original route, feedback loop and deadlines intact. Only the
    # program and evidence paths differ between the two independent discs.
    code = inspect.getsource(input15.run)
    assert code.count("minB") == 3 and code.count("controller15.json") == 1
    record = "controller15.json" if arm == "minB" else "controller16.json"
    code = code.replace("minB", arm).replace("controller15.json", record)
    driver = dict(vars(input15), Keyboard=NativeShots)
    exec(compile(code, "<optical PAD driver>", "exec"), driver)
    driver["run"]()
    c = load(RESULTS / record)
    assert not c["hostfs"] and not c["override"]
    game = Path(c["logPath"]).parent
    dest = RESULTS / "native"
    dest.mkdir(exist_ok=True)
    shutil.copyfile(game / "emulog.txt", dest / "emulog.txt")
    files = sorted((game / "data/PCSX2/Snapshots").rglob("*.png"), key=lambda p: p.stat().st_mtime_ns)
    shots = []
    for i, p in enumerate(files):
        name = f"pad-{i:02d}.png"
        shutil.copyfile(p, dest / name)
        shots.append(dict(name=name, sha256=digest(p), saved=p.stat().st_mtime))
    save(dest / "captures.json", dict(requested=NativeShots.shots, saved=shots))
    print("Ordinary route complete", c["complete"], "native images", len(shots), flush=True)
    if arm == "minC":
        from confirm16 import standalone
        receipt = standalone(RESULTS, arm)
        assert receipt["disc"] == digest(WORK / "candidate.iso")
        save(RESULTS / "standalone16.json", receipt)


if __name__ == "__main__":
    run(*sys.argv[1:])
