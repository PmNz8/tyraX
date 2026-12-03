"""Bake a closed, time-parametrized flight route from the actual source raster."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import struct
import numpy as np

HZ = 8


def height(raster, x, z, offset, scale):
    n = len(raster)
    gx, gz = (np.clip((v + 4096) * (n / 8192), 0, n-1) for v in (x, z))
    ix, iz = gx.astype(int), gz.astype(int)
    ex, ez = np.minimum(ix+1, n-1), np.minimum(iz+1, n-1)
    ax, az = gx-ix, gz-iz
    a, b, c, d = (raster[i,j].astype(float) for i,j in ((iz,ix),(iz,ex),(ez,ix),(ez,ex)))
    return offset + scale * np.where(ax+az <= 1, a+(b-a)*ax+(c-a)*az,
                                    d+(c-d)*(1-ax)+(b-d)*(1-az))


def lookahead_peak(values, radius):
    padded = np.pad(values, radius, mode="wrap")
    candidates = deque()
    result = []
    for i, v in enumerate(padded):
        while candidates and padded[candidates[-1]] <= v:
            candidates.pop()
        candidates.append(i)
        if candidates[0] < i-2*radius:
            candidates.popleft()
        if i >= 2*radius:
            result.append(padded[candidates[0]])
    return np.array(result)


def build(raster, markers, offset, scale):
    # Cubic Hermite with tangents capped by the shorter neighbouring leg.
    # A distant waypoint cannot pull a slow, tight turn across the valley wall.
    points = np.array([[p["x"], p["z"]] for p in markers], dtype=float)
    incoming = points-np.roll(points, 1, axis=0)
    length = np.linalg.norm(incoming, axis=1)
    if np.min(length) < 4:
        raise ValueError("Successive route markers must be separated by at least 4 m")
    direction = incoming/length[:, None]
    tangent = (direction+np.roll(direction,-1,axis=0))*.5*np.minimum(length,np.roll(length,-1))[:,None]
    sections = []
    for i, start in enumerate(points):
        j=(i+1)%len(points)
        t=np.arange(0,1,1/np.ceil(length[j]/.4))
        blend=t*t*(3-2*t)
        planar=(1-blend[:,None])*start+blend[:,None]*points[j]
        planar+=(t*(1-t)**2)[:,None]*tangent[i]-(t*t*(1-t))[:,None]*tangent[j]
        agl=markers[i]["agl"]*(1-blend)+markers[j]["agl"]*blend
        speed=markers[i]["speed"]*(1-blend)+markers[j]["speed"]*blend
        sections.append(np.column_stack((planar,agl,speed)))
    path=np.vstack(sections)
    ground=height(raster,path[:,0],path[:,1],offset,scale)
    desired=ground+path[:,2]
    # Smooth at actual raster scale, then explicitly clear the path ahead.
    smoothed=np.convolve(np.pad(desired,32,mode="wrap"),np.ones(65)/65,mode="valid")
    altitude=np.maximum(smoothed,lookahead_peak(ground,24)+3.0)
    xyz=np.column_stack((path[:,0],altitude,path[:,1]))
    xyz=np.vstack((xyz,xyz[0]))
    speed=np.append(path[:,3],path[0,3])
    travel=np.linalg.norm(np.diff(xyz,axis=0),axis=1)
    distance=np.concatenate(([0.0],np.cumsum(travel)))
    # Ramp away from rest and approach it on return, with finite elapsed
    # time at the endpoints. Integrate each segment at its mean speed.
    speed=np.minimum(speed,np.sqrt(2*10*np.minimum(distance,distance[-1]-distance)))
    times=np.concatenate(([0.0],np.cumsum(travel/np.maximum(.05,(speed[:-1]+speed[1:])*.5))))
    stop=3.
    # A half-second multiple has an integral frame count at both test rates.
    count=int(np.ceil((times[-1]+stop+1)*2))*(HZ//2)+1
    at=np.clip(np.arange(count)/HZ-stop,0,times[-1])
    pose=np.column_stack([np.interp(at,times,xyz[:,i]) for i in range(3)])
    near,far=np.clip(at-.25,0,times[-1]),np.clip(at+.25,0,times[-1])
    delta=np.column_stack([np.interp(far,times,xyz[:,i])-np.interp(near,times,xyz[:,i]) for i in range(3)])
    yaw=np.arctan2(delta[:,0],delta[:,2])
    pitch=np.arctan2(delta[:,1],np.hypot(delta[:,0],delta[:,2]))*.75
    poses=np.column_stack((pose,yaw,pitch)).astype("<f4")
    poses[-1]=poses[0]
    # Check clearance along the actual 8 Hz guest piecewise-linear path.
    minimum=float("inf")
    for f in np.linspace(0,1,49):
        p=pose[:-1]+f*np.diff(pose,axis=0)
        minimum=min(minimum,float(np.min(p[:,1]-height(raster,p[:,0],p[:,2],offset,scale))))
    if minimum < 1.7:
        raise ValueError(f"Route samples intersect source terrain (clearance {minimum:.2f} m)")
    summary=dict(seconds=(count-1)/HZ,length_m=round(float(distance[-1]),2),
                 minimum_sampled_clearance_m=round(minimum,3),max_mps=round(float(np.max(
                     np.linalg.norm(np.diff(poses[:,:3],axis=0),axis=1)*HZ)),3),
                 visited_lod0_pages=len(set(zip(((xyz[:,0]+4096)//32).astype(int),
                                                ((xyz[:,2]+4096)//32).astype(int)))))
    return poses,summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw",type=Path,help="row-major little endian u16, row zero at -Z")
    parser.add_argument("waypoints",type=Path,help="JSON with markers [{name,x,z,agl,speed}], elevation offset and scale")
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    n=int(round((args.raw.stat().st_size/2)**.5))
    if n*n*2!=args.raw.stat().st_size:
        raise ValueError("A square u16 raster is required")
    raster=np.memmap(args.raw,mode="r",dtype="<u2",shape=(n,n))
    config=json.loads(args.waypoints.read_text(encoding="utf-8-sig"))
    poses,manifest=build(raster,config["markers"],config["offset"],config["scale"])
    args.output.parent.mkdir(exist_ok=True,parents=True)
    data=struct.pack("<III",0x31545246,len(poses),HZ)+poses.tobytes()
    args.output.write_bytes(data)
    manifest.update(sample_hz=HZ,sha256=hashlib.sha256(data).hexdigest(),markers=config["markers"])
    args.output.with_suffix(".json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in manifest.items() if k!="markers"}))


if __name__=="__main__":
    main()
