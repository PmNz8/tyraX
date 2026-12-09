"""Frozen Stage 7 design. One serial invocation for collection or verified resumption."""
import argparse
from pathlib import Path
import subprocess
import sys
from compose7 import HERE, portable

R="R123"
P="P123"
RP=R+P
SAFE=R+"P3"
LIMITED=R+"L"
REPLAY="R123-cold-trace-1-1"
SCALE=["B",RP,SAFE,"R123P13",R,LIMITED]
FILMS=["B",R,SAFE,LIMITED]


def design():
    cases=[]
    def add(arm,routes,mode="light",numbers=(1,)):
        for boot in numbers:
            cases.extend(f"{arm}-{route}-{mode}-1-{boot}" for route in routes.split())
    add("B","quick")
    for mode in ("trace","resident"):add("B","T2 cold",mode)
    add("B","T1 T2 circuit")
    add("B","T9","trace")
    add("B","central legacy","film")
    add("B","freeze T1 T2 circuit","probe")
    for arm in ("R1","R2","R12"):add(arm,"freeze","probe")
    add("R12","T2 T1","probe")
    add(R,"cold","trace")
    for arm in ("R12",R):add(arm,"T2 T1")
    for arm in ("P1","P2","P3",P,"P13"):add(arm,"T2")
    add("P3","T1")
    add("B","T1 T2 circuit",numbers=(2,))
    add("B","T320 T340",numbers=(1,2))
    add("B","T1 T2",numbers=(3,))
    add(P,"T1")
    add(RP,"T1 T2")
    for arm in (P,R,RP):add(arm,"T1 T2",numbers=(2,))
    add(RP,"T2 T1","probe")
    for arm in ("BX","R12X",R+"X"):add(arm,"dwell","probe")
    add("P3","T1 T2",numbers=(2,))
    add(SAFE,"T1 T2",numbers=(1,2))
    add(SAFE,"T2 T1","probe")
    for arm in (R,SAFE):add(arm,"central legacy","film")
    add(R,"T1 T2",numbers=(3,))
    add(R,"T320 T340 circuit",numbers=(1,2))
    for arm in ("B",R):add(arm,"circuit T1 T2","zero")
    add(R,"T9","trace")
    add(R,"T1 T2 circuit","probe")
    # The first R123 T1 paired footprint exceeds 8 MiB. Retest the
    # reduced cap with S5 and with the surviving P3 preparation trial.
    add(LIMITED,"T1 T2",numbers=(1,2,3))
    add(LIMITED,"T320 T340 circuit",numbers=(1,2))
    add(LIMITED,"T1 T2 circuit","zero")
    add(LIMITED,"central legacy","film")
    add(LIMITED,"T9","trace")
    add(LIMITED+"X","dwell","probe")
    add(LIMITED,"T1 T2 circuit","probe")
    add(LIMITED+"P3","T1 T2",numbers=(1,2))
    assert len(set(cases))==len(cases)==110
    return cases


def command(script,work,*args):
    subprocess.run([sys.executable,"-B",str(HERE/script),str(work),*args],check=True,cwd=HERE)


def decode(work,labels,resume=False):
    from read7 import analyze
    import attribution,delivery,audit7
    for label in labels:
        arm,route,mode,fields,boot=label.split("-")
        case=work/"runs"/label/route
        summary=case/"decoded"/"summary.json"
        if not resume or not summary.exists():analyze(case)
        if mode=="probe" and (not resume or not (case/"decoded/attribution.json").exists()):
            attribution.analyze(case)
        if mode!="zero" and (not resume or not (case/"decoded/checks.json").exists()):
            delivery.analyze(work,case)
            audit7.analyze(case)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    p.add_argument("--resume",action="store_true",help="also retain finished offline reductions in an unchanged work tree")
    p.add_argument("--offline",action="store_true",help="only reduce previously collected runs")
    p.add_argument("--replay",action="store_true",help="only collect and analyze the short changed build")
    args=p.parse_args()
    work=args.work.resolve()
    cases=[REPLAY] if args.replay else design()
    if not args.offline:command("campaign.py",work,*cases)
    decode(work,cases,args.resume)
    if not args.replay:
        from audit7 import freeze
        freeze(work)
        command("memory7.py",work,"B",R,LIMITED)
        missing=[a for a in SCALE if not args.resume or not (work/"scale"/a/"holds.json").exists()]
        if missing:command("scale7.py",work,*missing)
        if not args.resume or not (work/"quality/quality.json").exists() or set(portable.read(work/"quality/quality.json"))!=set(FILMS):
            command("quality.py",work,*FILMS)
        print("Reduced",len(cases),"boots. Use publish7.py with an independent short replay to make the package.")
