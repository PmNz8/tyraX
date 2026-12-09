"""Read H2's Stage 7 clock and renderer samples and reconstruct the submitted strips."""
import json,sys,struct,hashlib
import numpy as np
from pathlib import Path
from PIL import Image
from build import HERE,sha,write

def setup(w):
    sys.path.insert(0,str(w/"q/experiments/terrain-dvd-stage7"))
    import read7
    return read7

def decode(path):
    import read7 as a
    b=(path/"guest/payload.bin").read_bytes()
    info=json.loads((path/"guest/run.json").read_text())
    assert info["passed"] and info["pine_entry"]["matches_elf"] and not info["hostfs"]
    assert hashlib.sha256(b).hexdigest()==info["payload_sha256"]
    h,=a.records(b,0,1,a.HEAD)
    assert h["magic"]==0x37584451 and h["size"]==len(b) and h["count"]==h["frameCount"] and not (h["lost"] or h["topError"])
    assert h["shots"]==h["captures"] and h["buffers"]==2 and h["video"]==h["mode"]==1
    assert all(abs(h[f"b{i}"]/4920115-1)<.001 for i in range(12))
    assert h["slots"]==51200 and info["mailbox_words"][13:15]==[999,6000]
    offset=4*len(a.HEAD)
    fields=a.ROW+[f"{s}{i}" for s in ["tri","drawn"] for i in range(7)]
    if h['stride']>296:fields+='first maxAge returns maxReturn cancel root full visit recycle'.split()
    r=a.records(b,offset,h["count"],fields,4,h["stride"])
    memory=a.records(b,offset+h["count"]*h["stride"],h["mem"],a.MEM,0,h["memSize"])
    for f,row in enumerate(r):
        row.update(work=row["loop"]-row["wait"],period=row["set"]-r[f-1]["set"] if f else 0,late=row["set"]-row["due"])
        assert row["work"]>0 and row["late"]>=0 and row["due"]==r[0]["due"]+4920115*f
        assert sum(row[f"tri{i}"] for i in range(7))==row["triangles"]
        assert row["flips"]==int(f>0 and not r[f-1]["read0"])+int(bool(row["read0"]))
        if row["flips"]:assert row["present"]==(row["address"] if row["read0"] else r[f-1]["address"])
        if f:assert row["period"]>=4920115-.101*294912 and row["recording"]==r[f-1]["recording"]+1
    cams=np.array([[row[k] for k in a.CAM] for row in r],dtype="<u4").view("<f4")
    return h,r,memory,cams,b

def mesh(p):
    _,l,x,z,mask=map(int,p[:5])
    u=np.arange(9)*(2<<l)
    xx,zz=np.meshgrid(x*8*(2<<l)+u-512,z*8*(2<<l)+u-512)
    v=np.column_stack([xx.ravel(),p[15:].view("<f4"),zz.ravel()])
    faces=[]
    for j in range(8):
        for i in range(8):
            if mask & (1<<((j//4)*2+i//4)):continue
            k=9*j+i
            faces.extend([[k,k+9,k+1],[k+1,k+9,k+10]])
    return v,np.array(faces,dtype=np.int32)

def quality(w,labels):
    setup(w)
    sys.path.insert(0,str(w/"q/experiments/terrain-dvd-stage7"))
    import quality as q,depth
    cam=q.helpers(w)
    from coverage import inner
    from compare_cameras import view
    heights=np.fromfile(HERE/"inputs/HEIGHT.BIN",dtype="<f4").reshape(513,513)
    refs={int(tag.split("-")[-1]):(tag,pose,ref) for tag,pose,_,ref,_ in depth.cases(w/"inputs/kit",heights,None,[1092]) if tag.startswith(("L96-","A-"))}
    for label in labels:
        for name,ids in [("central",[1088,1092,1096,1104,1696]),("legacy",[1188,1980])]:
            path=w/"runs"/label/name
            if not (path/"guest/payload.bin").exists():continue
            h,r,mem,cams,b=decode(path)
            off=h["offset"]+h["pixels"]
            n,lost=struct.unpack_from("<2I",b,off)
            data=np.frombuffer(b,"<u4",n*96,off+8).reshape(-1,96)
            assert not lost and not data[:,14].any()
            result={}
            for i,f in enumerate(ids):
                tag,pose,ref=refs[f]
                delta=float(np.max(abs(cams[f]-pose)))
                assert delta<.001,(tag,delta)
                cam.set_camera(cams[f].astype(float))
                sky=depth.sky_depth(cam)
                a=depth.image(cam,ref);am=depth.visible_ground(a,sky)
                draw=data[(data[:,0]==f)&(data[:,4]!=16)]
                meshes=[mesh(p) for p in draw]
                assert sum(len(t) for v,t in meshes)==r[f]["triangles"]
                d=depth.image(cam,meshes);dm=depth.visible_ground(d,sky)
                aa=np.where(am,a,0);dd=np.where(dm,d,0)
                metric=depth.metrics(cam,aa,dd)
                rgb=np.frombuffer(b,"u1",448*448*4,h["offset"]+i*448*448*4).reshape(448,448,4)[:,:,:3]
                Image.fromarray(rgb).save(path/f"gs-{f}.png")
                Image.fromarray(np.hstack([rgb,view(aa),view(dd)])).save(path/f"depth-{f}.png")
                result[f]=dict(pose=cams[f].tolist(),delta=delta,metrics=metric,missingBeyond2=int((inner(am)&inner(~dm)).sum()),
                               extraBeyond2=int((inner(~am)&inner(dm)).sum()),triangles=r[f]["triangles"],packages=r[f]["packages"],
                               readTicks=r[f]["read1"]-r[f]["read0"],full0=int(((draw[:,1]==0)&(draw[:,8:12]==1024).all(axis=1)).sum()))
                print(label,f,r[f]["triangles"],metric["radial"]["0"].get("p95"),result[f]["missingBeyond2"],result[f]["full0"],flush=True)
            write(path/"quality.json",json.dumps(result,indent=2))
if __name__=="__main__":quality(Path(sys.argv[1]).resolve(),sys.argv[2:])
