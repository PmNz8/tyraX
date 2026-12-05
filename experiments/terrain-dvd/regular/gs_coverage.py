"""Compare static RGB readbacks to their actual regular meshes at native projection."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
from validate import Package
from cut_oracle import Oracle
from pack_regular import sha,read_source
from patterns import topology
from raster_oracle import effective_near,image
from sky_dome import depth as dome_depth,visible_ground


def ground_metrics(expected,actual,inner,enclosed):
    top=lambda v: np.where(v.any(axis=0),v.argmax(axis=0),v.shape[0])
    diff=abs(top(expected)-top(actual))
    return dict(cpuGround=int(expected.sum()),actualGround=int(actual.sum()),
                cpuOnly=int((expected&~actual).sum()),actualOnly=int((actual&~expected).sum()),
                missingInside2px=int((inner(expected)&~actual).sum()),
                unexpectedInside2px=int((inner(actual)&~expected).sum()),
                enclosedMissingInside2px=int((inner(expected)&enclosed).sum()),
                skylineP50P95P99Max=list(map(float,np.percentile(diff,[50,95,99,100]))))


def main(opt):
    sys.path[:0]=[str(opt.bundle/'offline/scripts'),str(opt.bundle/'visual')]
    from compare_cameras import Depth
    from coverage import inner
    from audit_surface import source_height
    from horizon import bits
    h=read_source(opt.bundle/'reference_native/reference/scene/terrain-main.heights')
    pack=Package((opt.pack/'QINDEX.BIN').read_bytes(),(opt.pack/'QGEOM.BIN').read_bytes())
    o=Oracle(pack);n=pack.n;cam=Depth(opt.helpers);samples=[]
    frozen=importlib.util.spec_from_file_location('frozen_fb',opt.bundle/'visual/visual_suite.py')
    fb=importlib.util.module_from_spec(frozen);frozen.loader.exec_module(fb)
    patterns=[np.array(topology(n,m)[0],dtype='i4').reshape(-1,3) for m in range(16)]
    opt.out.mkdir(exist_ok=True,parents=True)
    inputs=[]
    for runs,results in [(opt.visual/'cases',opt.visual/'results'),(opt.visual/'low-clip',opt.visual/'results/regular-near-clip')]:
        for g in sorted(runs.glob('*strip-on/guest')):
            if (g/'payload.bin').is_file() and (g/'run.json').is_file():inputs.append((g,results))
    for g,results in inputs:
        case=g.parent.name;rgb,r=fb.read_payload(g/'payload.bin')
        info=json.loads((g/'run.json').read_text())
        assert info['payloads']['QINDEX.BIN']['sha256']==sha(opt.pack/'QINDEX.BIN')
        cut=set(bits(r['published']));drawn=list(bits(r['submitted']));mask=o.masks(cut)
        assert set(drawn)<=cut
        assert sum(o.cost[mask[i]][2] for i in drawn)==r['records']
        pose=np.array(r['poseBits'],dtype='<u4').view('<f4').astype(float)
        cam.set_camera(pose);eye=cam.eye;geometry={};cross=np.zeros(6,dtype='i8');surface=[]
        for i,m in mask.items():
            x,z,w,d=pack.rect[i];u=np.arange(n+1)*(w//n);xx,zz=np.meshgrid(2*(x+u)-512,2*(z+u)-512)
            v=np.column_stack([xx.ravel(),pack.grids[i].ravel(),zz.ravel()]);faces=patterns[m]
            geometry[i]=(v,faces)
            xyz=v[faces];camtri=(xyz-eye)@cam.matrix.T;zcam=camtri[:,:,2]
            for j,(norm,offset) in enumerate(zip(cam.planes,cam.offset)):
                dist=xyz@norm+offset
                cross[j]+=np.sum((dist.min(axis=1)<0)&(dist.max(axis=1)>=0)&(zcam.max(axis=1)>=.1))
            if xx.min()<=eye[0]<=xx.max() and zz.min()<=eye[2]<=zz.max():
                a,b,c=np.moveaxis(xyz,1,0);xp,zp=eye[[0,2]]
                det=(b[:,0]-a[:,0])*(c[:,2]-a[:,2])-(b[:,2]-a[:,2])*(c[:,0]-a[:,0])
                u=((xp-a[:,0])*(c[:,2]-a[:,2])-(zp-a[:,2])*(c[:,0]-a[:,0]))/det
                w=((zp-a[:,2])*(b[:,0]-a[:,0])-(xp-a[:,0])*(b[:,2]-a[:,2]))/det
                good=(u>=0)&(w>=0)&(u+w<=1)
                surface.extend((a[:,1]+u*(b[:,1]-a[:,1])+w*(c[:,1]-a[:,1]))[good])
        png=results/(case+'.png')
        if png.is_file():assert np.array_equal(rgb,np.asarray(Image.open(png).convert('RGB')))
        assert r['RGB_SHA256']==hashlib.sha256(rgb.tobytes()).hexdigest()
        actual=rgb[:,:,1]>rgb[:,:,2]
        sky=Image.fromarray(np.pad((~actual).astype('B'),1,constant_values=1)).copy();ImageDraw.floodfill(sky,(0,0),2)
        assert sky.getpixel((0,0))==2
        enclosed=np.asarray(sky)[1:-1,1:-1]==1
        nominal=cam.image(geometry.values())>0;stockdepth=image(cam,geometry.values());stock=stockdepth>0
        after=image(cam,(geometry[i] for i in drawn))>0
        s=ground_metrics(stock,actual,inner,enclosed)
        scene=visible_ground(stockdepth,dome_depth(cam))
        scene_metrics=ground_metrics(scene,actual,inner,enclosed)
        depth_quantiles=lambda m:list(map(float,np.percentile(1/stockdepth[m],[0,50,95,100]))) if m.any() else []
        lost=stock&~actual
        row=dict(case=case,pose=pose.tolist(),published=mask,submitted=drawn,records=r['records'],
                 triangles=sum(len(geometry[i][1]) for i in drawn),actualRGB_SHA256=r['RGB_SHA256'],
                 eyeAboveDrawnSurfaceM=float(eye[1]-np.mean(surface)) if surface else None,
                 eyeAboveDenseSourceM=float(eye[1]-source_height(eye[None,:],h)[0]) if np.all(abs(eye[[0,2]])<=512) else None,
                 crossingNominalFrustum=cross.tolist(),cpuDifferenceAfterCull=int((stock!=after).sum()),
                 missingForwardDepthMinP50P95Max=depth_quantiles(lost),sharedForwardDepthMinP50P95Max=depth_quantiles(stock&actual),
                 enclosedSkyPixels=int(enclosed.sum()),stock=s,sceneWithSkyDome=scene_metrics,nominal=ground_metrics(nominal,actual,inner,enclosed),effectiveNear=effective_near())
        overlay=np.zeros(rgb.shape,'B');overlay[stock&actual]=[105,105,105];overlay[stock&~actual]=[245,45,95];overlay[actual&~stock]=[250,165,25]
        Image.fromarray(overlay).save(opt.out/(case+'-coverage.png'));samples.append(row)
        overlay[:]=0;overlay[scene&actual]=[105,105,105];overlay[scene&~actual]=[245,45,95];overlay[actual&~scene]=[250,165,25]
        Image.fromarray(overlay).save(opt.out/(case+'-scene.png'))
        if case=='NEAR_CLIP-strip-on':
            sweep=[]
            for agl in (.15,.2,.25,.3,.35,.4):
                adj=pose.astype('<f4');adj[[1,4]]-=np.float32(row['eyeAboveDrawnSurfaceM']-agl)
                cam.set_camera(adj.astype(float))
                nominal=cam.image(geometry.values())>0;stock=image(cam,geometry.values())>0
                sweep.append(dict(abovePackedSurfaceM=agl,poseBits=list(map(int,adj.view('<u4'))),
                                  nominal=int(nominal.sum()),stock=int(stock.sum())))
            (opt.out/'near-sensitivity.json').write_text(json.dumps(sweep,indent=2)+'\n')
    (opt.out/'gs-coverage.json').write_text(json.dumps(samples,indent=2)+'\n')
    print([(r['case'],r['stock']['missingInside2px'],r['stock']['unexpectedInside2px'],r['stock']['enclosedMissingInside2px'],r['stock']['skylineP50P95P99Max'][1:]) for r in samples],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('bundle','helpers','pack','visual','out'):a.add_argument(key,type=Path)
    main(a.parse_args())
