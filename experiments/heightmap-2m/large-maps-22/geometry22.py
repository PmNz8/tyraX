"""Read snapshots of the actual EE grids and vertex bank, using the original 2 m reference."""
import argparse
import ctypes as C
import json
import math
from pathlib import Path
import subprocess
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
GRID = np.dtype([("key","<u4"),("phase","u1",5),("selected","u1"),
                 ("outside","<u2"),("y","<f4",(9,9))])
UNIT = np.float32(2000/65535)
Z,X = np.indices((9,9))
A,B = Z//2,X//2
ODD = (X|Z)&1
SIDE = np.where(X==0,1,np.where(X==8,2,np.where(Z==0,3,np.where(Z==8,4,0))))


def observer(study, area):
    # Reuse the stage 1 DDA and edge checker. Use the actual zoom instead
    # of the old fixed 60 degrees, keeping the 48-square grid and ray limits.
    code=(study/"oracle.cpp").read_text()
    assert code.count("/std::sqrt(3.)")==2
    path=area/"oracle22.cpp"
    path.write_text(code.replace("/std::sqrt(3.)","*pose[9]"))
    subprocess.run(["cl","/nologo","/O2","/EHsc","/std:c++17","/LD",path],cwd=area,check=True)
    lib=C.CDLL(str(area/"oracle22.dll"))
    lib.trace.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p]

    def trace(src, pose, ref=None):
        out=np.zeros((48,48,6),"<f8")
        stats=np.zeros(3,"<f8")
        assert src.flags.c_contiguous and src.dtype==np.float32
        rc=lib.trace(src.ctypes.data,0 if ref is not None else len(src),len(src),pose.ctypes.data,48,
                     ref.ctypes.data if ref is not None else None,out.ctypes.data,stats.ctypes.data)
        assert not rc and np.isfinite(out).all() and stats[0]<=.001,(rc,stats,pose)
        return out,stats
    return trace


def truncate32(v):
    f=v.astype("f4")
    np.nextafter(f,np.float32(0.),out=f,where=np.abs(f)>np.abs(v))
    return f


def samples(grid, data):
    # Independent reference, unquantized versus quantized FP32 under
    # exactly this publication's phases. Cirrus uses Q24, rounded per level.
    e=grid.key>>24
    ii=(grid.key>>12)&4095
    jj=grid.key&4095
    loc={int(k):i for i,k in enumerate(grid.key)}
    raw=data[(jj[:,None,None]*8+Z)<<(e[:,None,None]-2),
             (ii[:,None,None]*8+X)<<(e[:,None,None]-2)]
    codes=np.floor(raw.astype(float)*(65535./2000.)+.5).astype("i4")
    weights=grid.phase[:,SIDE]
    native=np.stack([raw,truncate32(codes*float(UNIT)),codes.astype("f4")*UNIT])
    result=np.empty_like(native)
    for level in range(8,1,-1):
        ids=np.where(e==level)[0]
        if not len(ids):
            continue
        v=native[:,ids].astype("f8")
        if level==8:
            parent=v[:,:,::2,::2]
        else:
            keys=((level+1)<<24)|((ii[ids]//2)<<12)|(jj[ids]//2)
            owner=np.array([loc[int(k)] for k in keys])
            offsets=(jj[ids]%2)*36+(ii[ids]%2)*4
            index=offsets[:,None,None]+(Z[:5,:5]*9+X[:5,:5])
            parent=result.reshape(len(native),-1,81)[:,owner[:,None,None],index].astype("f8")
        a=parent[:,:,A,B+(X&1)]
        b=parent[:,:,A+(Z&1),B]
        u=v[:,:,2*A,2*(B+(X&1))]
        t=v[:,:,2*(A+(Z&1)),2*B]
        w=weights[ids]
        # Q24 conversion is truncation, even for a signed displaced parent.
        def q(x):
            return np.trunc(x*16777216.)/16777216.
        y=(q(a)+q(b))*.5+(q(v)-(q(u)+q(t))*.5)*(w/16.)
        y=np.where(w==0,truncate32((a+b)*.5),y)
        y=np.where(ODD,y,a)
        result[:,ids]=np.where((grid.phase[ids,0,None,None]==16)&((w==16)|(ODD==0)),v,y)
    return result


def continuity(x,z,y):
    # Compare copies from different triangles, including actual transition fans.
    k=(x.astype("i8")<<16)+z.astype("i8")
    order=np.argsort(k,kind="stable")
    adjacent=np.diff(k[order])==0
    return int(adjacent.sum()),float(np.abs(np.diff(y[order])[adjacent]).max(initial=0))


def cover(grid,root,pose):
    # Convert the EE's selected hierarchy to the original observer's complete
    # 5x5 leaves. No host planner and no FP32 height substitution.
    selected={int(v.key):v for v in grid if v.selected}
    all_keys=set(grid.key.tolist())
    tiles=[]
    def visit(e,i,j,patch):
        k=e<<24|i<<12|j
        if k not in selected:
            tiles.append((e,i,j,patch))
            return
        y=selected[k].y.copy()
        for side,delta in enumerate((-4096,4096,-1,1)):
            if (k+delta) in all_keys and (k+delta) not in selected:
                edge=(y[:,0],y[:,8],y[0,:],y[8,:])[side]
                edge[1::2]=(edge[0:-1:2]+edge[2::2])*.5
        for b in range(2):
            for a in range(2):
                visit(e-1,2*i+a,2*j+b,y[4*b:4*b+5,4*a:4*a+5])
    x,z=pose[:2]
    def extent(u):
        return range(max(0,int((u-4096)//1024)),min(32,int((u+4096)//1024)+1))
    for j in extent(z):
        for i in extent(x):
            visit(8,i,j,root[4*j:4*j+5,4*i:4*i+5])
    draw=np.ones((len(tiles),54),"<f4")
    for row,(e,i,j,a) in zip(draw,tiles):
        row[:3]=[i*(4<<e),j*(4<<e),1<<e]
        row[4:29]=a.ravel()
    return draw


def score(trace,ref,draw,pose,resident,bins):
    out,stats=trace(draw,pose,ref)
    d=ref[:,:,0]
    hit=d>=0
    limit=bins[np.searchsorted(bins[:,0],d),1]
    available=limit>=256
    for level in range(7):
        size=128<<level
        x,z=np.clip(out[:,:,4:6].astype("i4"),0,32767).transpose(2,0,1)//size
        available|=(limit>=2<<level)&np.isin((level<<24)|(x<<12)|z,resident)
    # Geometric G95 includes progressing grids. The separate strict
    # settled-only diagnostic from stage 13 is not a geometry failure.
    step=out[:,:,3]
    shown=out[:,:,0]>=0
    good=hit&shown&available&(step>0)&(step<=limit)&(abs(out[:,:,2])<=np.maximum(.25,.008*d))
    return dict(hits=int(hit.sum()),good=int(good.sum()),holes=int((hit&~shown).sum()),
                missing=int((hit&~available).sum()),coarse=int((hit&(step>limit)).sum()),
                edge_mm=round(stats[0]*1000,7),edges=int(stats[1]))


def run(area,kestrel,study,out):
    sys.path.insert(0,str(kestrel/"src"))
    from compare20 import read,detail,csvfile,NONE
    trace=observer(study,area)
    bins=np.array(json.loads((study/"contract.json").read_text())["visible"]["maxStepByDistance"])
    src=np.memmap(area/"reference.f32",mode="r",dtype="<f4",shape=(16385,16385))
    root=src[::128,::128]
    scaled=np.floor(root.astype(float)*(65535./2000.)+.5)*float(UNIT)
    # EE truncates a positive product at the FP32 output.
    qroot=truncate32(scaled)
    results=[]
    for arm in ("M51","M21"):
        for scene in ("forest5","village176","pilot"):
            folder=area/"runs"/arm/(scene+"-proof")
            a=read(folder)
            d=detail(folder/"H6.bin",len(a))
            current={}
            trial=[]
            with (folder/"H6.xyz").open("rb") as file:
                for k,r in enumerate(a):
                    if r.done!=NONE:
                        current[int(d.io[k,5])]=int(r.done)
                    if not d.ticks[k,46]:
                        continue
                    xyz=np.fromfile(file,"<f4",count=int(r.terrainTris)*12).reshape(-1,4)
                    g=np.fromfile(file,GRID,count=int(d.ticks[k,29])).view(np.recarray)
                    if r.panel or r.command<0 or r.command>=len(a)-110:
                        continue
                    assert np.isfinite(xyz).all() and (xyz[:,3]==1).all()
                    x,y,z=xyz[:,:3].T
                    repeated,gap=continuity(x,z,y)
                    assert g.selected.sum() and len(current)==r.pages
                    orig,rounded,host=samples(g,src)
                    actual=g.y
                    expected=orig if arm=="M21" else rounded
                    x,z,eye,h,yaw,pitch=d.state[k,:6]
                    pose=np.array([x,z,eye,math.radians(yaw),math.radians(pitch),4096,0,0,32768,
                                   math.tan(math.radians(float(r.fov)*.5))],"<f8")
                    draw=cover(g,root if arm=="M21" else qroot,pose)
                    ref,_=trace(src,pose)
                    score0=score(trace,ref,draw,pose,list(current.values()),bins)
                    # Hold the view, resident pages and every LOD decision fixed.
                    # Swap only the heights for a second, matched FP32 comparison.
                    fp=g.copy()
                    fp.y[:]=orig
                    paired=score(trace,ref,cover(fp,root,pose),pose,list(current.values()),bins)
                    score0.update(fp_good=paired["good"],fp_holes=paired["holes"])
                    def peak(a,b):
                        return round(float(np.max(abs(a-b)))*1000,7)
                    trial.append(dict(arm=arm,scene=scene,k=k,command=int(r.command),agl=round(h,3),
                                      triangles=int(r.terrainTris),grids=len(g),envelope=int(g.outside.sum()),
                                      phases=int(np.bitwise_or.reduce((1<<g.phase.astype("i4")).ravel())),
                                      shared=repeated,shared_mm=round(gap*1000,7),
                                      quantized_mm=peak(orig,rounded),math_mm=peak(actual,expected),
                                      combined_mm=peak(actual,orig),host_q_mm=peak(actual,host),**score0))
                assert not file.read(1)
            bad=[row["k"] for row in trial if 100*row["good"]<95*row["hits"]]
            print(arm,scene,len(trial),"failed",bad,"peak", {name:max(t[name] for t in trial)
                  for name in ("shared_mm","edge_mm","quantized_mm","math_mm","combined_mm","envelope")})
            results.extend(trial)
    csvfile(out,results)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("area","kestrel","study","out"):
        p.add_argument(key,type=lambda s:Path(s).resolve())
    run(**vars(p.parse_args()))
