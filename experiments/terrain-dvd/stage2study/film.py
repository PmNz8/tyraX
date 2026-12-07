"""Create or decode the isolated GS camera-sequence fixture."""
import argparse, csv, gzip, hashlib, json, shutil, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image

def prepare(a):
    shutil.copytree(a.overlay,a.out,dirs_exist_ok=True)
    shutil.copyfile(a.stage1/"visual/qvisual.hpp",a.out/"qvisual.hpp")
    shutil.copyfile(Path(__file__).with_name("film.hpp"),a.out/"film.hpp")
    path=a.out/"qdvd_runtime.hpp";s=path.read_text()
    hook="  store.cut.draw(view,[&](Word id){"
    assert s.count(hook)==1
    s=s.replace(hook,"  qfilm::observe(store.cut,layout,epoch);\n"+hook)
    hook="current.records+=p.records;";assert s.count(hook)==1
    s=s.replace(hook,"qfilm::mark(id,s.mask,epoch); "+hook)
    path.write_text('#include "film.hpp"\n'+s,encoding="utf-8",newline="\n")
    path=a.out/"overlay.py";s=path.read_text()
    s+='''
_ordinary = overlay
def overlay(project,outSource):
    _ordinary(project,outSource)
    path=outSource/"src/terrain_game.cpp"
    s=path.read_text(encoding="utf-8")
    up="    cameraUp = Vec4(0.0F, 1.0F, 0.0F);"
    stop="    if (frame == limit || stop) {"
    assert s.count(up)==1 and s.count(stop)==1
    s='#include "film.hpp"\\n'+s.replace(up,up+"\\n    qfilm::pose(cameraPosition,cameraLookAt);")
    s=s.replace(stop,"    qfilm::capture(engine,frame-1,limit);\\n"+stop)
    path.write_text(s,encoding="utf-8",newline="\\n")
'''
    path.write_text(s,encoding="utf-8",newline="\n")
def decode(a):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"regular"))
    from patterns import topology
    costs=[len(topology(16,m)[1]) for m in range(16)]
    a.out.mkdir(parents=True,exist_ok=True)
    data=(a.case/"guest/payload.bin").read_bytes()
    magic,count,n,stride=struct.unpack_from("<4I",data)
    assert magic==0x324d4c46 and len(data)==16+count*stride
    result=[]
    for j in range(count):
        off=16+j*stride;frame,recs=struct.unpack_from("<2I",data,off)
        cut,draw=(data[off+8+k*n:off+8+(k+1)*n] for k in range(2))
        p=off+8+2*n;header=struct.unpack_from("<16I",data,p)
        assert header[:5]==(0x31534956,448,448,0,4) and header[5]==frame and header[8]==recs
        assert all(m==255 or cut[i]==m for i,m in enumerate(draw))
        assert any(m<16 for m in cut) and sum(costs[m] for m in draw if m<16)==recs
        rgb=np.frombuffer(data,"u1",count=448*448*4,offset=p+64).reshape(448,448,4)[:,:,:3]
        name=f"{a.case.name}-{frame}";Image.fromarray(rgb).save(a.out/(name+".png"))
        result.append(dict(frame=frame,pose=struct.unpack_from("<6f",data,p+40),records=recs,
                           cut={i:m for i,m in enumerate(cut) if m<16},draw={i:m for i,m in enumerate(draw) if m<16},
                           rgbSHA256=hashlib.sha256(rgb.tobytes()).hexdigest()))
    (a.out/(a.case.name+".json")).write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="action",required=True)
    for act,names in (("prepare",("overlay","out","stage1")),("decode",("case","out"))):
        sp=sub.add_parser(act)
        for n in names:sp.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();(prepare if a.action=="prepare" else decode)(a)

