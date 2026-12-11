"""Verify the independently rebuilt optical release and the packaged raw camera replay."""
from lab12 import *
import re

def verify(rebuilt):
    rebuilt=Path(rebuilt)
    ref=load(RESULTS/"release.json")
    disc=load(rebuilt/"candidate.json");elf=rebuilt/"builds/play/H6.elf"
    assert digest(elf)==disc["files"]["TYRAX.ELF"]["sha256"]==ref["elf"]
    assert digest(rebuilt/"candidate.iso")==disc["sha256"]==ref["iso"]
    assert disc==load(WORK/"candidate.json")
    boot=rebuilt/"results/play/disc";run=load(boot/"run.json")
    log=(boot/"guest.txt").read_text()
    assert run["flags"]==["-batch","-nogui","-nofullscreen","-fastboot","-unlimited"] and not run["hostfs"]
    assert "H6 play frame=900" in log and "H6 mounted DVD" in log and run["disc"]==disc["sha256"]
    name="pivot_10_1_3"
    observer=rebuilt/"review/observer/B"/(name+".json")
    original=RESULTS/"observer/B"/observer.name
    assert digest(original)==digest(observer)
    q=load(observer)
    assert q["geometric"]["passed"]==q["controlled"]==180
    clocks={}
    for arm,folder in [("A",WORK/"runs/release11/disc"),("B",WORK/"runs/play/disc"),("replay",rebuilt/"runs/play/disc")]:
        logs=(folder/"emulog.txt").read_text(errors="replace").splitlines()
        clocks[arm]=[s for s in logs if any(flag in s for flag in
            ("H10 mainToFlip=","H9 reveal frame=","H6 play frame=900 ","H6 mounted DVD"))]
        assert len(clocks[arm])==4
    save(RESULTS/"replay.json",dict(elf=ref["elf"],iso=ref["iso"],isoBytes=disc["bytes"],
        source=load(rebuilt/"builds/play/rebuilt.json")["sourceCommit"],discBoot=run,guest=clocks,
        observer=digest(observer),originalObserver=digest(original),raw=q["input"],steps=q["controlled"],
        geometry=q["geometric"]["passed"],phase=q["credit"]["passed"],pages=disc["files"]["PAGES.BIN"]["sha256"]))
if __name__=="__main__":verify(sys.argv[1])
