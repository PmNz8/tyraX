"""Seven frozen views. Compare submitted, bounded target, triangle-only and dense coverage."""
import hashlib
import inspect
import os
from pathlib import Path
import struct
import subprocess
import sys
import textwrap

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from read7 import CAM, COST, portable, unpack
from targets7 import solve, load_targets
import depth
import cut_oracle


def helpers(work):
    kit=work/"inputs/kit"
    path=work/"helpers";path.mkdir(exist_ok=True)
    compiler=Path(os.environ["CXX"])
    os.environ["PATH"]=str(compiler.parent)+os.pathsep+os.environ.get("PATH","")
    subprocess.run([sys.executable,"-B",str(kit/"offline/scripts/build_helpers.py"),
                    str(kit/"reference_native/repro/camera"),str(path),"--compiler",str(compiler)],check=True)
    sys.path[:0]=[str(kit/"offline/scripts"),str(kit/"visual")]
    from compare_cameras import Depth, FY
    cam=Depth(path);cam.focal=FY
    return cam


def compare(work,arms):
    cam=helpers(work)
    from compare_cameras import view
    from coverage import inner
    kit=work/"inputs/kit"
    heights=np.fromfile(kit/"reference_native/game/measured/t2m.elf",offset=3472824,count=513**2,dtype="<f4").reshape(513,513)
    refs={int(tag.split("-")[-1]):(tag,pose,ref) for tag,pose,_,ref,_ in depth.cases(kit,heights,None,[1092])
          if tag.startswith(("L96-","A-"))}
    terrain=work/"inputs/R16"
    pack=depth.Package((terrain/"QINDEX.BIN").read_bytes(),(terrain/"QGEOM.BIN").read_bytes())
    oracle=cut_oracle.Oracle(pack)
    # Diagnostic branch only. Retain the same visibility, balance, score and triangle constraints.
    source=textwrap.dedent(inspect.getsource(cut_oracle.Oracle.plan))
    ns=dict(cut_oracle.__dict__)
    exec(source.replace("if slots>64:","if False:").replace("if memory>3*1024**2:","if False:"),ns)
    patterns=[np.array(depth.topology(16,m)[0],dtype=np.int32).reshape(-1,3) for m in range(16)]
    def mesh(node,mask):
        x,z,width,_=pack.rect[node]
        u=np.arange(17)*(width//16)
        xx,zz=np.meshgrid(2*(x+u)-512,2*(z+u)-512)
        return np.column_stack((xx.ravel(),pack.grids[node].ravel(),zz.ravel())),patterns[mask]
    out=work/"quality";out.mkdir(exist_ok=True)
    results={}
    for arm in arms:
        results[arm]={}
        for route in ("central","legacy"):
            case=work/"runs"/f"{arm}-{route}-film-1-1"/route
            h,rows,*_=unpack(case)
            wanted=load_targets(solve(work,rows))
            for shot in portable.read(case/"decoded/shots.json"):
                f=shot["frame"]
                img=Image.open(case/f"decoded/gs-{f}.png").convert("RGB")
                assert img.size==(448,448) and hashlib.sha256(img.tobytes()).hexdigest()==shot["rgbSHA256"]
                tag,pose,reference=refs[f]
                delta=float(np.max(np.abs(np.asarray(pose)-shot["pose"])))
                assert delta<.001,(tag,delta,shot["pose"],pose)
                cam.set_camera(shot["pose"])
                prev=np.asarray(struct.unpack("<6f",struct.pack("<6I",*(rows[f-1][k] for k in CAM))))
                xz=cam.eye[[0,2]]
                lead=np.clip((xz-prev[[0,2]])*60,-32,32)
                tiles=lambda x:np.clip(((x+512)/32).astype(int),0,31)
                keep=(*(-512+32*np.maximum(0,tiles(xz+np.minimum(lead,0)-256)-2)),
                      *(-512+32*np.minimum(32,tiles(xz+np.maximum(lead,0)+256)+3)))
                mask,draw,stats=oracle.plan(cam,keep,15000,"strip")
                assert draw==wanted[f]
                wide,cheap,cost=ns["plan"](oracle,cam,keep,15000,"strip")
                v,_=oracle.visibility(cam,keep)
                full={i:0 for i in range(len(v)) if oracle.depth[i]==5 and v[i]}
                actual={int(k):m for k,m in shot["draw"].items()}
                published={int(k):m for k,m in shot["cut"].items()}
                assert oracle.masks(set(published))==published and actual.items()<=published.items()
                sky=depth.sky_depth(cam)
                a=depth.image(cam,reference);am=depth.visible_ground(a,sky);aa=np.where(am,a,0)
                data=dict(reference=tag,pose=shot["pose"],maxPoseDelta=delta,keep=list(map(int,keep)),frame=f,
                          recording=shot["recording"],set=shot["set"],rgb=shot["rgbSHA256"],published=published,
                          readbackTicks=shot["read1"]-shot["read0"])
                panels=[np.asarray(img),view(aa)]
                for name,ids,info in [("actual",actual,{}),("target",draw,stats),("triangleOnly",cheap,cost),("finest",full,{})]:
                    q=depth.image(cam,[mesh(i,m) for i,m in ids.items()])
                    qm=depth.visible_ground(q,sky);qq=np.where(qm,q,0)
                    metric=depth.metrics(cam,aa,qq)
                    missing,extra=am&~qm,qm&~am
                    rgb=np.zeros((*am.shape,3),dtype="B")
                    rgb[am&qm],rgb[missing],rgb[extra]=(110,110,110),(238,54,94),(245,181,66)
                    if name=="actual":
                        from matched_turns import dist2D
                        panels.extend([view(qq),rgb])
                        near=am&(dist2D(cam,aa)<32)
                        joint=near&qm
                        err=np.zeros_like(rgb)
                        err[am&~near]=(42,50,59)
                        err[near&~qm]=(238,54,94)
                        err[joint]=np.where((np.abs(1/aa[joint]-1/qq[joint])<=.1)[:,None],
                                            [42,166,135],[245,181,66])
                    else:panels.append(view(qq))
                    sums=[sum(COST[m][j] for m in ids.values()) for j in range(3)]
                    if name=="actual":assert sums==[rows[f][k] for k in ("records","triangles","packages")]
                    data[name]=dict(draw=ids,metrics=metric,missingBeyond2=int((inner(am)&inner(~qm)).sum()),
                                    extraBeyond2=int((inner(~am)&inner(qm)).sum()),records=sums[0],triangles=sums[1],
                                    packages=sums[2],nearP95=metric["radial"]["0"].get("p95"),oracle=info)
                panels.append(err)
                labels=[f"{arm}   /   GS   /   {route} {f}","Native depth","Submitted depth","Coverage   /   pink missing, amber extra",
                        "Target   /   64 slots, 3 MiB","Target   /   triangles only","Finest grid   /   no budget","Near error   /   green within 0.10 m"]
                board=Image.new("RGB",(4*448,2*482),(19,27,36))
                caption=ImageDraw.Draw(board)
                try:font=ImageFont.load_default(size=17)
                except TypeError:font=ImageFont.load_default()
                for i,(label,panel) in enumerate(zip(labels,panels,strict=True)):
                    x,y=i%4*448,i//4*482
                    caption.text((x+12,y+6),label,font=font,fill=(227,237,245))
                    board.paste(Image.fromarray(panel),(x,y+34))
                board.save(out/f"{arm}-{f}.png")
                results[arm][str(f)]=data
                print(arm,tag,[round(data[k]["nearP95"],5) for k in ("actual","target","triangleOnly","finest")],flush=True)
        assert len(results[arm])==7
    portable.write(out/"quality.json",results)


if __name__=="__main__":
    compare(Path(sys.argv[1]).resolve(),sys.argv[2:])
