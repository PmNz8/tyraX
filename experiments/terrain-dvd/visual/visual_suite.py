"""Boot same-cut SW-renderer controls and compare exact PS2SDK framebuffer readbacks."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np
from PIL import Image


def dump(path, obj):
    path.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")


def fixed_surface(work,node,x,z):
    index=(work/"pack/E32/QINDEX.BIN").read_bytes()
    fields=struct.unpack_from("<13f7I",index,32+80*node)
    with (work/"pack/E32/QGEOM.BIN").open("rb") as f:
        f.seek(fields[14])
        tr=np.frombuffer(f.read(fields[15]),"<f4").astype(float).reshape(-1,3,4)
    a,b,c=tr[:,0],tr[:,1],tr[:,2]
    ux,uz=b[:,0]-a[:,0],b[:,2]-a[:,2]
    vx,vz=c[:,0]-a[:,0],c[:,2]-a[:,2]
    px,pz=x-a[:,0],z-a[:,2]
    den=ux*vz-uz*vx
    u=(px*vz-pz*vx)/den;v=(ux*pz-uz*px)/den
    ix=np.flatnonzero((u>=-1e-8)&(v>=-1e-8)&(u+v<=1.00000001))
    if not len(ix): raise ValueError(f"{node}: no surface under {x},{z}")
    j=ix[0]
    return float(a[j,1]+u[j]*(b[j,1]-a[j,1])+v[j]*(c[j,1]-a[j,1]))


def cameras(work):
    with (work/"reference_native/comparison/camera-plan.csv").open() as f:
        native={r["fixture"]:[float(r[x]) for x in ("eye_x","eye_y","eye_z","at_x","at_y","at_z")]
                for r in csv.DictReader(f) if r["cycle_frame"]=="0"}
    # Upper-X/Z node 4 -> children 17..20. Lower-X/Z node 1 -> children 5..8.
    h=fixed_surface(work,8,-16,-44.75)
    ridge=fixed_surface(work,17,185,210)
    centre=fixed_surface(work,8,-2,-2)
    return dict(OUT=([540,120,0,550,120,0],1),EDGE=(native["EDGE"],1),
                EDGE_COARSE=(native["EDGE"],0),
                EDGE_VISIBLE=(native["EDGE"],2),
                NEAR=(native["NEAR"],1),NEAR_SURFACE=([-16,h+.02,-44.75,-6,h-.05,-45.5],1),
                NEAR_CLIP=([-16,h+.12,-44.75,-15.88,h-.88,-44.73],1),
                INSIDE=([-20,h+3,-44,-10,h+5,-45],1),
                RIDGE=([185,ridge+5,210,176,ridge+2,208],8),
                CORNER=([-2,centre+8,-2,1,centre+4,2],1))


def read_payload(path):
    blob=path.read_bytes()
    magic,w,h,psm,bpp,epoch,pub,draw,records,splits,*pose=struct.unpack_from("<16I",blob)
    if magic!=0x31534956 or len(blob)!=64+w*h*bpp: raise ValueError("invalid framebuffer receipt")
    if psm==2:
        p=np.frombuffer(blob[64:],"<u2").reshape(h,w)
        rgb=np.stack([((p>>k)&31)<<3 for k in (0,5,10)],axis=-1).astype("B")
    else:
        rgb=np.frombuffer(blob[64:],"B").reshape(h,w,bpp)[:,:,:3].copy()
    return rgb,dict(width=w,height=h,psm=psm,frame=epoch,published=pub,submitted=draw,records=records,
                    splitMask=splits,poseBits=pose,RGB_SHA256=hashlib.sha256(rgb.tobytes()).hexdigest())


def main(args):
    work=args.work.resolve()
    pack=work/"pack/E32"
    assets=work/"reference_native/game/measured"
    build=args.build.resolve()
    out=args.out.resolve();out.mkdir(exist_ok=True,parents=True)
    sys.path.insert(0,str(work/"disc"))
    import build_disc
    # Reuse the same writer binary for the matrix. Every actual image still goes through
    # the deterministic layout and independent extent verification in build_disc.
    tools=out/"tools";tools.mkdir(exist_ok=True)
    writer=build_disc.compile_writer(args.repo.resolve(),tools)
    build_disc.compile_writer=lambda *a: writer
    for label,(pose,splits) in cameras(work).items():
        if args.case and label not in args.case: continue
        rows={}
        for mode in (0,1):
            name=("ON","OFF")[mode]
            where=out/label/name;where.mkdir(exist_ok=True,parents=True)
            image=where/"capture.iso"
            words=struct.unpack("<6I",struct.pack("<6f",*pose))
            (where/"QPOSE.CFG").write_text(f"{mode} {splits} "+" ".join(f"{n:08x}" for n in words)+"\n",encoding="ascii")
            (where/"QTEST.CFG").write_text("2 15000 2000 21 0 0 0 0 0\n",encoding="ascii")
            (where/"STAGE2.CFG").write_text("256 96 1 1 1 32 1 0 -1 700 -1 -1 1 -1 0 0 2048\n",encoding="ascii")
            args_build=argparse.Namespace(repo=args.repo,elf=build/"bin/t2m.elf",assets=assets,output=image,
                index=pack/"QINDEX.BIN",geometry=pack/"QGEOM.BIN",
                root_file=[name+"="+str(where/name) for name in ("QPOSE.CFG","QTEST.CFG","STAGE2.CFG")])
            if not (where/"run/payload.bin").exists():
                build_disc.build(args_build)
                cmd=[sys.executable,str(work/"disc/run_disc.py"),"--iso",str(image),"--out",str(where/"run"),
                     "--host-tools",str(work/"reference_native/repro"),"--cache",str(args.repo/"build-terrain-2m/emulator"),
                     "--renderer","software","--mailbox","qvisual_mailbox","--symbols",str(build/"bin/t2m.elf.sym"),
                     "--timeout","120","--unlimited","--verify-entry"]
                subprocess.run(cmd,check=True)
            rgb,row=read_payload(where/"run/payload.bin")
            expected=sum(1<<n for n in range(1,5) if not splits&(1<<(n-1)))+sum(
                1<<(4*n+1+j) for n in range(1,5) if splits&(1<<(n-1)) for j in range(4))
            assert row["published"]==expected and row["poseBits"]==list(words)
            assert row["submitted"] & ~expected == 0 and (not mode or row["submitted"]==expected)
            Image.fromarray(rgb).save(where/"frame.png")
            dump(where/"geometry.json",row)
            rows[name]=(rgb,row)
            if args.prune_isos and image.exists(): image.unlink() # output generated by this script in this run directory
        on,a=rows["ON"];off,b=rows["OFF"]
        err=np.abs(on.astype(int)-off.astype(int))
        report=dict(label=label,published=a["published"],onSubmitted=a["submitted"],offSubmitted=b["submitted"],
            onRecords=a["records"],offRecords=b["records"],width=on.shape[1],height=on.shape[0],
            differingPixels=int((err>0).any(axis=-1).sum()),maximumChannelDifference=int(err.max()),
            meanAbsoluteChannelDifference=float(err.mean()),sameRGB=a["RGB_SHA256"]==b["RGB_SHA256"])
        dump(out/label/"comparison.json",report)
        print(label,report,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("work","repo","build","out"):p.add_argument("--"+a,type=Path,required=True)
    p.add_argument("--case",action="append")
    p.add_argument("--prune-isos",action="store_true")
    main(p.parse_args())
