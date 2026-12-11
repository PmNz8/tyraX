"""Catalogue the interrupted constant-lead campaign separately from final qualification."""
from lab15 import *
from package13 import copyfile
import subprocess
from collections import Counter

def run():
    old=OUT/"praca";src=old/"results";dest=RESULTS/"screening15"
    env=dict(os.environ,H2WORK=str(old),H9_RESULTS=str(src))
    subprocess.run([sys.executable,"-B",D/"package15.py","record"],cwd=D,env=env,check=True)
    for name in ("source.zip","SOURCES.json","selection15.json","screen-stop15.json","rebuild15.json"):
        copyfile(src/name,dest/name)
    runs=[];uncollected=[]
    for p in (old/"runs").glob("*/*/run.json"):
        a,l=p.parent.parts[-2:];resolved=src/a/l/"host.json"
        rec=load(p)
        if resolved.exists():
            h=load(resolved);runs.append(dict(arm=a,label=l,start=h["start"],finish=h["finish"],elf=rec["elf"],iso=rec["disc"],profile=rec["profile"]))
        else:
            uncollected.append(dict(arm=a,label=l,elf=rec["elf"],iso=rec["disc"],guestComplete=(p.parent/"elf/H6.done").exists()))
            for n in ("emulog.txt","run.json","host.json"):
                if (p.parent/n).is_file():copyfile(p.parent/n,dest/"uncollected"/a/l/n)
    flat=src/"standalone/first-attempt/controller15.json"
    pad=load(flat);exposed=Counter(s["phase"] for s in pad["samples"])
    status=dict(complete=pad["complete"],samples=len(pad["samples"]),phases=dict(exposed),stalls=pad["stalls"],disc=pad["disc"],elf=pad["elf"],start=pad["start"],finish=pad["finish"])
    stop=load(src/"screen-stop15.json")
    save(dest/"observations.json",dict(runs=sorted(runs,key=lambda r:r["start"]),uncollected=uncollected,standalone=status,
                                      stop=stop,selected="pitch55",withdrawn="constant lead55",diagnosticMedia="screening ISO only"))
    for a,l in (("A14x","interiorband-q1_10_1_3"),("bx15","interiorband-q1_10_1_3"),("pitchX","interiorband-tune_10_1_3"),("lateX","interiorband-tune_10_1_3")):
        for folder in ("motion-dense15","motion-wide15"):
            copyfile(src/folder/a/(l+".json"),dest/folder/a/(l+".json"))
    for name in ("nw-40-profile_10_1_0",):
        for a in ("profA","profB"):
            if (src/a/name/"run.json").exists():shutil.copytree(src/a/name,dest/a/name,dirs_exist_ok=True)

if __name__=="__main__":run()
