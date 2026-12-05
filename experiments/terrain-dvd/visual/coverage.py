"""Compare the packed frozen cut to an independent CPU coverage raster at the recorded pose."""
import argparse
import ctypes
import json
from pathlib import Path
import struct
import numpy as np
from PIL import Image,ImageDraw


def inner(mask,radius=2):
    p=np.pad(mask,radius)
    return np.logical_and.reduce([p[y:y+len(mask),x:x+mask.shape[1]]
              for y in range(2*radius+1) for x in range(2*radius+1)])


def main(a):
    size=448; fy=224/np.tan(np.pi/6);fx=fy/(512/448)
    dll=ctypes.CDLL(str(a.raster.resolve()));d=ctypes.POINTER(ctypes.c_double);i=ctypes.POINTER(ctypes.c_int)
    dll.render.argtypes=[d,i,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_double,d]
    dll.render.restype=None
    index=(a.pack/"QINDEX.BIN").read_bytes()
    disk=np.memmap(a.pack/"QGEOM.BIN",dtype="<f4",mode="r")
    allrows=[]
    for pair in sorted(a.results.glob("*/comparison.json")):
        p=pair.parent;info=json.loads((p/"ON/geometry.json").read_text())
        pose=np.array(info["poseBits"],dtype="<u4").view("<f4").astype(float)
        eye=pose[:3];forward=pose[3:]-eye;forward/=np.linalg.norm(forward)
        right=np.cross(forward,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,forward)
        depth=np.zeros((size,size),dtype=float)
        clipDepth=np.zeros_like(depth)
        actualClipDepth=np.zeros_like(depth)
        n,f=np.float32(.1),np.float32(51200)
        alpha=np.float32((f+n)/(f-n));beta=np.float32((2*f*n)/(f-n))
        clipNearZ=n-np.float32(n+np.float32(.15))
        effectiveDepth=float((beta-clipNearZ)/alpha)
        gids=[n for n in range(21) if info["published"]&(1<<n)]
        crossing=0;planeCross=[0,0,0,0];inside=[]; tris=0
        for node in gids:
            e=struct.unpack_from("<13f7I",index,32+80*node)
            lo,hi=np.array(e[:3]),np.array(e[3:6])
            if ((eye>=lo)&(eye<=hi)).all():inside.append(node)
            world=disk[e[14]//4:(e[14]+e[15])//4].reshape(-1,4)[:,:3]
            camera=np.ascontiguousarray((world-eye)@np.column_stack([right,up,forward]))
            xyz=camera.reshape(-1,3,3); z=xyz[:,:,2]
            crossing+=int(((z.min(axis=1)<.1)&(z.max(axis=1)>=.1)).sum())
            for k,dist in enumerate([z*224/fx+xyz[:,:,0], z*224/fx-xyz[:,:,0],
                                       z*224/fy+xyz[:,:,1], z*224/fy-xyz[:,:,1]]):
                planeCross[k]+=int(((dist.min(axis=1)<0)&(dist.max(axis=1)>=0)&(z.max(axis=1)>.1)).sum())
            faces=np.arange(len(camera),dtype=np.int32);count=len(faces)//3
            dll.render(camera.ctypes.data_as(d),faces.ctypes.data_as(i),count,size,size,fx,fy,depth.ctypes.data_as(d))
            # Stage 3 independently tracked the native clipper's 0.25m margin
            # in addition to the 0.10m camera plane. Uniform camera-space
            # scaling preserves projected XY and reuses the exact same raster.
            scaled=camera*(0.1/0.25)
            dll.render(scaled.ctypes.data_as(d),faces.ctypes.data_as(i),count,size,size,fx,fy,clipDepth.ctypes.data_as(d))
            scaled=camera*(0.1/effectiveDepth)
            dll.render(scaled.ctypes.data_as(d),faces.ctypes.data_as(i),count,size,size,fx,fy,actualClipDepth.ctypes.data_as(d))
            tris+=count
        expected=depth>0
        gs=np.asarray(Image.open(p/"ON/frame.png"))
        actual=gs[:,:,1]>gs[:,:,2] # frozen flat ground G>B; the blue sky has B>G throughout.
        joint=actual&expected
        # Connected blue sky can intrude into an expected silhouette. Isolated
        # blue regions need a separate count when checking for a terrain hole.
        sky=Image.fromarray(np.pad((~actual).astype("B"),1,constant_values=1)).copy()
        ImageDraw.floodfill(sky,(0,0),2)
        assert sky.getpixel((0,0))==2
        enclosed=(np.asarray(sky)[1:-1,1:-1]==1)
        oldTop=np.where(expected.any(axis=0),expected.argmax(axis=0),size)
        newTop=np.where(actual.any(axis=0),actual.argmax(axis=0),size)
        delta=np.abs(newTop-oldTop)
        r=dict(case=p.name,cut=gids,publishedTriangles=tris,insideDrawBounds=inside,
            nearPlaneStraddlingTriangles=crossing,sidePlaneStraddlingTriangles=planeCross,
            cpuSurfacePixels=int(expected.sum()),guestGroundHuePixels=int(actual.sum()),
            intersectionPixels=int(joint.sum()),cpuSurfaceOnlyPixels=int((expected&~actual).sum()),
            guestGroundHueOnlyPixels=int((actual&~expected).sum()),
            cpuInteriorWithoutGroundHue=int((inner(expected)&~actual).sum()),
            enclosedNonGroundHueInExpectedInterior=int((inner(expected)&enclosed).sum()),
            topEdgeDifferencePxP95=float(np.percentile(delta,95)),topEdgeDifferencePxMax=int(delta.max()),
            clipperMargin025SurfacePixels=int((clipDepth>0).sum()),
            clipperMargin025CpuOnlyPixels=int(((clipDepth>0)&~actual).sum()),
            clipperMargin025GuestOnlyPixels=int(((clipDepth==0)&actual).sum()),
            effectiveClipCameraDepth=effectiveDepth,effectiveClipSurfacePixels=int((actualClipDepth>0).sum()),
            effectiveClipCpuOnlyPixels=int(((actualClipDepth>0)&~actual).sum()),
            effectiveClipGuestOnlyPixels=int(((actualClipDepth==0)&actual).sum()),
            nominalPixelDepthRangeMetres=[float(1/depth[expected].max()),float(1/depth[expected].min())] if expected.any() else [])
        overlay=np.zeros((size,size,3),dtype=np.uint8)
        overlay[joint]=[110,110,110];overlay[actual&~expected]=[255,160,20];overlay[expected&~actual]=[250,50,100]
        Image.fromarray(overlay).save(p/"coverage-overlay.png")
        allrows.append(r)
    (a.results/"coverage.json").write_text(json.dumps(allrows,indent=2)+"\n")


if __name__=="__main__":
    q=argparse.ArgumentParser(description=__doc__)
    for k in ("results","pack","raster"):q.add_argument("--"+k,type=Path,required=True)
    main(q.parse_args())
