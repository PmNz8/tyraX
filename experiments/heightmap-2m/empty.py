"""Audit empty circuit submissions against every native triangle."""
from analyze import *
w=Path(sys.argv[1]).resolve()
setup(w)
sys.path.insert(0,str(w/"q/experiments/terrain-dvd-stage7"))
import quality
cam=quality.helpers(w)
z,x=np.indices((513,513))
y=np.fromfile(HERE/"inputs/HEIGHT.BIN","<f4")
points=np.column_stack([2*x.ravel()-512,y,2*z.ravel()-512]).astype(float)
base=(z*513+x)[:-1,:-1].reshape(-1,1)
faces=(base+np.array([0,513,1,1,513,514])).reshape(-1,3).astype(np.int32)
seen={}
for name in ["circuit-1","circuit-2"]:
    folder=w/"runs/H2"/name
    h,r,m,cams,b=decode(folder)
    frames={}
    for i,row in enumerate(r):
        if row["triangles"]:continue
        pos=tuple(cams[i])
        if pos not in seen:
            cam.set_camera(cams[i].astype(float))
            seen[pos]=int((cam.image([(points,faces)])>0).sum())
        frames[i]=seen[pos]
    print(name,len(frames),len(seen),max(frames.values(),default=0))
    write(folder/"empty.json",json.dumps(frames,indent=2))
