"""Measure terrain-only and sky-depth-tested range at actual guest cuts and RGB captures."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
from validate import Package
from cut_oracle import Oracle
from patterns import topology
from raster_oracle import image
from sky_dome import depth as dome_depth,visible_ground
from gs_coverage import ground_metrics


def main(opt):
    sys.path[:0]=[str(opt.bundle/'offline/scripts'),str(opt.bundle/'visual')]
    from compare_cameras import Depth
    from coverage import inner
    from matched_turns import dist2D
    p=Package((opt.pack/'QINDEX.BIN').read_bytes(),(opt.pack/'QGEOM.BIN').read_bytes());o=Oracle(p);n=p.n
    cam=Depth(opt.helpers);mem={};pat=[np.array(topology(n,m)[0],dtype='i4').reshape(-1,3) for m in range(16)]
    def describe(mask,rad):
        v=rad[mask];return dict(pixels=len(v),p50p95p99max=list(map(float,np.percentile(v,(50,95,99,100)))) if len(v) else [],
            bins=np.histogram(v,[0,32,96,256,384,512,np.inf])[0].tolist())
    def measure(pose,cut,draw,records,rgb=None):
        cam.set_camera(np.asarray(pose).astype(float))
        cm=o.masks(set(cut));assert cm==cut and draw=={i:cm[i] for i in draw}
        assert sum(o.cost[m][2] for m in draw.values())==records
        meshes=[]
        for i,m in draw.items():
            if i not in mem:
                x,z,w,d=p.rect[i];u=np.arange(n+1)*(w//n);xx,zz=np.meshgrid(2*(x+u)-512,2*(z+u)-512)
                mem[i]=np.column_stack([xx.ravel(),p.grids[i].ravel(),zz.ravel()])
            meshes.append((mem[i],pat[m]))
        z=image(cam,meshes);sd=dome_depth(cam);mask=visible_ground(z,sd);rad=dist2D(cam,z)
        res=dict(terrain=describe(z>0,rad),scene=describe(mask,rad),hiddenBySky=int(np.sum((z>0)&~mask)))
        if rgb is not None:
            g=rgb[:,:,1]>rgb[:,:,2]
            sky=Image.fromarray(np.pad((~g).astype('B'),1,constant_values=1)).copy();ImageDraw.floodfill(sky,(0,0),2)
            res['rgb']=ground_metrics(mask,g,inner,np.asarray(sky)[1:-1,1:-1]==1)
            res['actualColoredGroundWithReconstructedTerrainHit']=describe(g&(z>0),rad)
            res['groundHueWithoutTerrainDepth']=int(np.sum(g&(z==0)))
        return res
    data={}
    for f in sorted(opt.actual.glob('final-*/guest-depth.json')):
        arm=f.parent.name;rr=json.loads(f.read_text())['samples'];out=[]
        for r in rr:
            cut={int(i):m for i,m in r['cut'].items()};draw={int(i):m for i,m in r['drawn'].items()}
            out.append(dict(frame=r['frame'],**measure(r['pose'],cut,draw,r['records'])))
        data[arm]=out
    for f in sorted(opt.flight.glob('strip-GS-*.json')):
        arm=f.stem;out=[]
        for r in json.loads(f.read_text()):
            cut={int(i):m for i,m in r['cut'].items()};draw={int(i):m for i,m in r['draw'].items()}
            png=opt.flight/f'{arm}-{r["frame"]}.png';rgb=np.asarray(Image.open(png).convert('RGB'))
            assert hashlib.sha256(rgb.tobytes()).hexdigest()==r['rgbSHA256']
            out.append(dict(frame=r['frame'],**measure(r['pose'],cut,draw,r['records'],rgb)))
        data[arm]=out
    opt.output.mkdir(parents=True,exist_ok=True)
    (opt.output/'scene-horizon.json').write_text(json.dumps(data,indent=2)+'\n')
    doc=['# Visible ground with sky depth','',
        'The untextured sky is a 450 m radius polygonal dome with six stacks and fourteen slices. Its bottom rim sits at −0.06 rad elevation. The main render draws it centred on the camera before the terrain. The dome occupies depth above its lower rim. Below that rim, terrain can remain visible beyond 450 m. These results test terrain and sky together at every selected actual cut. Horizontal distances come from the nearest terrain intersection.','',
        '| Radius | Median of camera P95, terrain only / scene, m | Farthest hit, terrain only / scene, m | Terrain hits hidden by sky across 13 sampled camera-frames |',
        '|---|---:|---:|---:|']
    for label in ('256','384','512','whole'):
        rr=data['final-radius-'+label]
        vals=lambda k:[r[k]['p50p95p99max'] for r in rr if r[k]['pixels']]
        t,g=vals('terrain'),vals('scene')
        doc.append(f'| {label} | {np.median([v[1] for v in t]):.2f} / {np.median([v[1] for v in g]):.2f} | {max(v[3] for v in t):.2f} / {max(v[3] for v in g):.2f} | {sum(r["hiddenBySky"] for r in rr):,} |')
    doc+=['','## Dynamic GS readbacks','',
        'The last column assigns a reconstructed horizontal distance only to pixels whose actual GS colour is ground and whose ray intersects the submitted terrain. RGB supplies coverage and the reconstructed triangles supply depth. Small raster-boundary differences are counted in the raw JSON. Each row uses its own recorded camera, draw set and readback.','',
        '| Arm | Frame | Terrain-only P95 / max, m | Scene P95 / max, m | Actual ground colour P95 / max, m |','|---|---:|---:|---:|---:|']
    for arm,rr in data.items():
        if not arm.startswith('strip-GS-'):continue
        for r in rr:
            def pp(k):
                v=r[k]['p50p95p99max'];return '—' if not v else f'{v[1]:.2f} / {v[3]:.2f}'
            doc.append(f'| {arm} | {r["frame"]} | {pp("terrain")} | {pp("scene")} | {pp("actualColoredGroundWithReconstructedTerrainHit")} |')
    (opt.output/'scene-horizon.md').write_text('\n'.join(doc)+'\n',encoding='utf8')
    print(sum(map(len,data.values())),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('bundle','helpers','pack','actual','flight','output'):a.add_argument(key,type=Path)
    main(a.parse_args())
