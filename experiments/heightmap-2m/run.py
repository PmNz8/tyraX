"""Run independent ISOs. A complete guest receipt is the resume boundary."""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
from build import HERE,sha,write

ROUTES=dict(T1=(9780,0),T2=(2400,40),T320=(1500,20),T340=(1500,40),circuit=(10980,77),
            central=(1700,0),legacy=(1984,0),quick=(240,0),flight=(420,20),lap=(3660,77),low=(420,77),turn=(1230,0),play=(0,0),bad=(8,0))
MAIN=[f"{name}-{i+1}" for name,n in zip(ROUTES,[3,3,2,2,2]) for i in range(n)]
EXTRA=["zero-"+s for s in ["T1","T2","circuit"]]+["central","legacy","low","turn","m0-low","m0-turn","trace-low","trace-turn","bad","play"]
def run(w,cases,steps,logical,banks,label,r1):
    kit=w/"inputs/kit"
    sys.path.insert(0,str(kit/"disc"))
    import build_disc as iso
    root=w/("object-build" if label=="object" else "probe-build" if label=="probe" else "H2-R1" if r1 else "H2-final")
    elf=root/"H2.elf"
    build=json.loads((root/"build.json").read_text())
    assert sha(elf)==build["elf"]
    assert sha(Path(os.environ["TYRAX_PCSX2"]))=="982c7c62600a999cf15a25c18349426166c785e7867b2fcc5018d733245b71a3"
    writer=w/"writer";writer.mkdir(exist_ok=True)
    exe=writer/"writer.exe"
    if not exe.exists():exe=iso.compile_writer(w/"q",writer)
    iso.compile_writer=lambda *args:exe
    for case in cases:
        name=next(k for k in ROUTES if k in case.split("-"))
        count,speed=ROUTES[name]
        profile=9 if case.startswith("zero-") else int(case.startswith("m0-"))
        film=name in ("legacy","central")
        dest=w/"runs"/label/case
        dest.mkdir(exist_ok=True,parents=True)
        cfg=dict(steps=steps,logical=logical,banks=banks,case=case,elf=sha(elf),frames=count)
        receipt=dest/"case.json"
        if receipt.exists() and json.loads(receipt.read_text())!=cfg:raise ValueError("occupied: "+str(dest))
        write(receipt,json.dumps(cfg,indent=2))
        guest=dest/"guest"
        image=dest/"H2.iso"
        print(time.strftime("%H:%M:%S"),label,case,flush=True)
        if not image.exists():
            source=HERE/"inputs/HEIGHT.BIN"
            assert sha(source)==json.loads((source.parent/"map.json").read_text())["sha256"]
            if name=="bad":
                data=bytearray(source.read_bytes());data[-1]^=1
                source=dest/"bad.bin";source.write_bytes(data)
            roots=["HEIGHT.BIN="+str(source)]
            settings={"H2.CFG":f"{profile} {steps} {logical} {banks} {131 if film else 111 if "trace" in case else 11} {speed}"}
            if count:settings["STAGE2.CFG"]=f"256 96 1 {int(name!='central')} 1 {count} 1 -1 -1 700 -1 -1 1 -1 0 0 2048"
            for key,val in settings.items():
                write(dest/key,val+"\n");roots.append(key+"="+str(dest/key))
            iso.build(argparse.Namespace(repo=w/"q",elf=elf,assets=kit/"reference_native/game/measured",index=None,geometry=None,output=image,root_file=roots))
        report=guest/"run.json"
        if not report.exists() or not json.loads(report.read_text()).get("passed"):
            cmd=[sys.executable,"-B",kit/"disc/run_disc.py","--iso",image,"--out",guest,"--host-tools",kit/"reference_native/repro",
                 "--cache",w/"emulator","--mailbox","qfilm_mailbox","--symbols",elf.with_suffix(".elf.sym"),"--verify-entry",
                 "--max-bytes",str(18<<20),"--timeout",str(max(60,count//3)),"--unlimited","--renderer","software"]
            if name in ("bad","play"):cmd+=["--sample-words","22","--seconds","6"]
            subprocess.run(cmd,check=True)
        info=json.loads(report.read_text())
        assert info["passed"] and info["pine_entry"]["matches_elf"] and not info["hostfs"]
        assert info["embedded_elf"]["sha256"]==cfg["elf"] and info["image_sha256"]==sha(image)
        if name in ("bad","play"):
            a=info["mailbox_sample_words"]
            assert (a[1]==2 and a[4]==11) if name=="bad" else (a[1]==0 and a[11]>1 and a[20])
        else:
            assert sha(guest/"payload.bin")==info["payload_sha256"] and info["mailbox_words"][11]==count
        print("verified",case,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("work",type=Path);p.add_argument("cases",nargs="+")
    p.add_argument("--steps",type=int,default=16);p.add_argument("--logical",type=int,default=384)
    p.add_argument("--banks",type=int,default=320);p.add_argument("--label",default="H2");p.add_argument("--r1",action="store_true")
    a=p.parse_args()
    run(a.work.resolve(),MAIN+EXTRA if a.cases==["all"] else a.cases,a.steps,a.logical,a.banks,a.label,a.r1)
