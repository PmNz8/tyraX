"""Replay selected Merlin inputs. No historical game rebuild or terrain qualification."""
import argparse
from pathlib import Path
import sys
import build23


def paths(project):
    return [project / ("Etap"+str(n)) / ("Wydanie_Kamera" if n==20 else "Wydanie")
            for n in range(18,23)]


def cases(rt, ca, old):
    for key, route, opts, part in rt.cases(ca.MOVES,False):
        if part==3:
            yield key,route,opts
    yield "low-bend",*old.CACHE["low-bend"]


def run(a):
    rush,talon,kestrel,cirrus,merlin=paths(a.project)
    sys.path[:0]=[str(root/"src") for root in (merlin,cirrus,kestrel,talon)]
    import fly19, routes21 as rt, routes22 as old, campaign20 as ca
    fly19.NAME=build23.NAME
    runtime=fly19.runtime
    def unattended(*args):
        exe,data=runtime(*args)
        path=data/"PCSX2/inis/PCSX2.ini"
        cfg=fly19.cfg()
        cfg.read(path,encoding="utf-8-sig")
        cfg["Hotkeys"].update(TogglePause="",OpenPauseMenu="")
        cfg["SPU2/Output"]["Backend"]="Null"
        with path.open("w",encoding="utf-8") as file:
            cfg.write(file)
        return exe,data
    fly19.runtime=unattended
    if a.paced:
        spawn=fly19.process
        def realtime(exe,data,path,args):
            return spawn(exe,data,path,[x for x in args if x!="-unlimited"])
        fly19.process=realtime

    def job(key,cfg,keys=""):
        if a.only and key not in a.only:
            return
        dest=a.area/"runs"/a.arm/key
        if (dest/"H6.done").exists():
            assert (dest/"H6.cfg").read_text().strip()==cfg and (dest/"H23.bin").is_file()
            if keys:
                assert (dest/"T19.cfg").read_text().strip()==keys.strip()
            return
        fly19.run(a.area,rush,a.ini,a.arm,key,cfg,keys,a.image)
        if not (dest/"H23.bin").is_file() or "H23 ready=1" not in (dest/"emulog.txt").read_text(errors="replace"):
            raise RuntimeError(f"No audio on {key}")

    if a.revisit or a.paced:
        # The isolated wait was at command 1434. Stop shortly afterwards,
        # preserving the original controller input, optical prefix and ELF.
        route,opts=old.CACHE["low-bend"]
        job("paced-prefix" if a.paced else "wait-prefix","29 7168 1 1536 0 0 1 3 10 0",ca.script(route,**opts))
        return
    if a.probe:
        tests=[("packet",[(42,),(148,1),(57,2),(39,)],{})]
    else:
        tests=cases(rt,ca,old)
    for key,route,opts in tests:
        job(key,f"29 7168 1 {ca.duration(route)+110} 0 0 1 3 10 0",ca.script(route,**opts))
    if not a.probe:
        for key,cfg in rt.HISTORY.items():
            if not key.endswith("-ground"):
                job(key,cfg)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("project","area","ini","image"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("arm")
    p.add_argument("--probe",action="store_true")
    p.add_argument("--revisit",action="store_true")
    p.add_argument("--paced",action="store_true",help="Same prefix with normal emulator pacing")
    p.add_argument("--only",nargs="+")
    run(p.parse_args())
