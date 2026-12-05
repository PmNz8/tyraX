"""Reconstruct horizon exposure from actual EE draw masks and the exact binary triangle streams."""
import argparse
import csv
import ctypes
import gzip
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import numpy as np


def bits(value):
    while value:
        low=value&-value
        yield low.bit_length()-1
        value^=low


def covered_circle(rect,eye,r):
    # Integrate each oriented rectangle edge. Subsegments inside the circle add
    # their signed origin triangle; exterior subsegments add the signed sector.
    x,z,X,Z=rect
    pts=np.array([(x,z),(X,z),(X,Z),(x,Z)],dtype=float)-eye
    total=0.
    for a,b in zip(pts,np.roll(pts,-1,axis=0)):
        delta=b-a
        A=delta@delta;B=2*(a@delta);C=a@a-r*r
        disc=B*B-4*A*C
        ts=[0.,1.]
        if disc>0:
            for t in ((-B-math.sqrt(disc))/(2*A),(-B+math.sqrt(disc))/(2*A)):
                if 0<t<1:ts.append(t)
        ts.sort()
        for u,v in zip(ts,ts[1:]):
            m=a+delta*u;n=a+delta*v
            cross=m[0]*n[1]-m[1]*n[0]
            avg=(m+n)*.5
            total+=.5*(cross if avg@avg<r*r else r*r*math.atan2(cross,m@n))
    return max(0.,min((X-x)*(Z-z),float(total)))


def overlaps(rect,eye,r):
    x,z,X,Z=rect; dx=max(x-eye[0],0,eye[0]-X);dz=max(z-eye[1],0,eye[1]-Z)
    return dx*dx+dz*dz<=r*r


class Raster:
    def __init__(self, path):
        self.dll=ctypes.CDLL(str(path.resolve()));self.d=ctypes.POINTER(ctypes.c_double);self.i=ctypes.POINTER(ctypes.c_int)
        self.dll.render.argtypes=[self.d,self.i,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_double,self.d]
        self.dll.render.restype=None
        self.size=448;self.fy=224/math.tan(math.pi/6);self.fx=self.fy/(512/448)
        yy,xx=np.mgrid[0:448,0:448]
        self.viewRays=np.stack([(xx+.5-224)/self.fx,-(yy+.5-224)/self.fy,np.ones_like(xx)],axis=-1)
    def camera(self,pose):
        self.eye=np.array(pose[:3]);f=np.array(pose[3:])-self.eye;f/=np.linalg.norm(f)
        right=np.cross(f,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,f)
        self.matrix=np.array([right,up,f])
        self.rays=self.viewRays@self.matrix
    def render(self,meshes):
        depth=np.zeros((448,448),dtype=float)
        for v,f in meshes:
            cam=np.ascontiguousarray((v-self.eye)@self.matrix.T)
            self.dll.render(cam.ctypes.data_as(self.d),f.ctypes.data_as(self.i),f.size//3,448,448,self.fx,self.fy,depth.ctypes.data_as(self.d))
        valid=depth>0
        radial=np.zeros_like(depth)
        radial[valid]=np.linalg.norm(self.rays[valid][:,[0,2]],axis=1)/depth[valid]
        return valid,radial


def main(args):
    assert math.isclose(covered_circle((-512,-512,512,512),np.zeros(2),512),math.pi*512**2)
    assert math.isclose(covered_circle((0,0,2,2),np.zeros(2),1),math.pi/4)
    work=args.work;pack=work/"pack/E32";idx=(pack/"QINDEX.BIN").read_bytes()
    _,_,_,_,n,*_=struct.unpack_from("<4s7I",idx)
    nodes=[struct.unpack_from("<13f7I",idx,32+i*80) for i in range(n)]
    rects=[(x[0],x[2],x[3],x[5]) for x in nodes]
    areas=[(x1-x0)*(z1-z0) for x0,z0,x1,z1 in rects]
    disk=np.memmap(pack/"QGEOM.BIN",dtype="<f4",mode="r")
    cache={}
    def mesh(i):
        if i not in cache:
            n=nodes[i];v=disk[n[14]//4:(n[14]+n[15])//4].reshape(-1,4)[:,:3]
            cache[i]=(v,np.arange(len(v),dtype=np.int32))
        return cache[i]
    heights=np.fromfile(work/"exports/heights.f32","<f4").reshape(513,513)
    z,x=np.mgrid[:513,:513]
    src=np.ascontiguousarray(np.stack([x*2-512,heights,z*2-512],axis=-1).reshape(-1,3))
    base=(z[:-1,:-1]*513+x[:-1,:-1]).ravel()
    face=np.stack((base,base+513,base+1,base+1,base+513,base+514),axis=-1).astype(np.int32)
    with gzip.open(work/"reference_native/comparison/route-windows.csv.gz","rt") as raw:
        cams={int(r["frame"]):[float(r[k]) for k in ("eye_x","eye_y","eye_z","at_x","at_y","at_z")]
              for r in csv.DictReader(raw) if r["route"]=="1"}
    # Use the retained guest pose dumps when available for these strict turn comparisons.
    poseInfo={}
    if args.poses:
        for frame in (1188,1980):
            root=args.poses/f"A-signature-{frame}"/"guest"
            name=next(root.glob("s2-poses.csv*"))
            with (gzip.open(name,"rt") if name.suffix==".gz" else name.open()) as f: r=next(csv.DictReader(f))
            actual=[float(r[k]) for k in ("camera_x","camera_y","camera_z","look_x","look_y","look_z")]
            poseInfo[frame]=dict(source="archived guest pose",maxAbsDifferenceFromRoute=float(np.max(np.abs(np.array(actual)-cams[frame]))))
            cams[frame]=actual
    raster=Raster(args.raster)
    args.out.mkdir(exist_ok=True,parents=True)
    results=[]
    selected={0,119,239,359,660,1000,1187,1188,1400,1750,1979,1980,2009}
    for case,radius in (("q4-r512-rich",512),("q4-world-rich",None)):
        run=args.runs/case;guest=run/"guest"
        block=(guest/"payload.bin").read_bytes()
        h=struct.unpack_from("<16I",block);rowBytes,frames=h[2:4]
        assert frames==2010 and h[6]==0 and h[7]==0
        trace=64+rowBytes*frames;magic,cap,events,drops,maxEvents,maskSize,eventSize,res=struct.unpack_from("<8I",block,trace)
        assert magic==0x31544451 and cap==frames and maskSize==860 and not drops
        with gzip.open(guest/"frames.csv.gz","rt") as f: metrics=list(csv.DictReader(f))
        receipt=json.loads((guest/"run.json").read_text())
        L=json.loads((run/"test.layout.json").read_text())
        assert receipt["payloads"]["QINDEX.BIN"]["sha256"]==hashlib.sha256(idx).hexdigest()
        target=args.out/case;target.mkdir(exist_ok=True)
        for f in ("QTEST.CFG","STAGE2.CFG","commands.log","test.layout.json"):shutil.copyfile(run/f,target/f)
        for f in ("run.json","settings.ini","frames.csv.gz"):shutil.copyfile(guest/f,target/f)
        for name in ("emulog.txt","payload.bin"):
            with (target/(name+".gz")).open("wb") as file:
                with gzip.GzipFile(filename="",mode="wb",fileobj=file,mtime=0) as dest:dest.write((guest/name).read_bytes())
        visited={}
        for frame in range(frames):
            at=trace+32+frame*maskSize
            masks=[int.from_bytes(block[at+j*172:at+(j+1)*172],"little") for j in range(5)]
            _,ready,published,drawn,_=masks
            assert not (drawn&~published) and not (published&~ready)
            if published not in visited:
                ids=set(bits(published));area=0
                for id in ids:
                    area+=areas[id]
                    while id:
                        id=(id-1)//4
                        assert id not in ids
                assert area==1024**2
                visited[published]=True
            ids=list(bits(drawn));m=metrics[frame]
            assert len(ids)==int(m["q_bags"]) and sum(nodes[i][16] for i in ids)==int(m["q_records"])
            if frame not in selected:continue
            pose=cams[frame];eye=np.array(pose)[[0,2]];raster.camera(pose)
            logical=list(bits(published))
            required=covered_circle(rects[0],eye,radius) if radius else areas[0]
            before=[i for i in logical if not radius or overlaps(rects[i],eye,radius)]
            assert set(ids)<=set(before)
            preArea=sum(areas[i] for i in before);postArea=sum(areas[i] for i in ids)
            postInside=sum(covered_circle(rects[i],eye,radius) for i in ids) if radius else postArea
            hit,dist=raster.render(mesh(i) for i in ids)
            dense,denseDist=raster.render([(src,face)])
            rv=dist[hit]
            row=dict(profile=case,frame=frame,pose=pose,poseEvidence=poseInfo.get(frame,dict(source="frozen route camera")),
                published=logical,submitted=ids,triangles=int(m["q_records"])//3,requiredMapAreaM2=required,
                beforeFrustumSelectedAreaM2=preArea,beforeFrustumBeyondRadiusM2=preArea-required,
                submittedFootprintM2=postArea,submittedFootprintBeyondRadiusM2=postArea-postInside,
                nearestSurfacePixels=int(hit.sum()),denseSourcePixels=int(dense.sum()),missingVsDense=int((dense&~hit).sum()),
                excessVsDense=int((hit&~dense).sum()),farthestVisibleXZMetres=float(rv.max()) if rv.size else None,
                p95VisibleXZMetres=float(np.percentile(rv,95)) if rv.size else None,
                farthestDenseSourceXZMetres=float(denseDist[dense].max()) if dense.any() else None,
                surfacePixelsBeyondRadius=int((rv>radius).sum()) if radius else 0)
            results.append(row)
        (target/"validation.json").write_text(json.dumps(dict(framesChecked=frames,distinctCompleteCuts=len(visited),
             droppedRequests=drops,ELFSHA256=receipt["embedded_elf"]["sha256"],isoSHA256=L["sha256"],
             capturedPayloadSHA256=hashlib.sha256(block).hexdigest()),indent=2)+"\n")
    (args.out/"horizon.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("work","runs","out","raster"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--poses",type=Path)
    main(p.parse_args())
