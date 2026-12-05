"""Reconstruct selected regular cuts and native captured surfaces at frozen cameras."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import struct
import sys
import numpy as np
from PIL import Image
from cut_oracle import Oracle
from pack_regular import read_source
from validate import Package
from patterns import topology


def readcsv(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:return list(csv.DictReader(f))


def cases(bundle,embedded,dense,extra_moving=()):
    from compare_native import cell_mesh
    cases=[]
    keys=('camera_x','camera_y','camera_z','look_x','look_y','look_z')
    for arm,frames in [('L96-seam-moving',[1088,*extra_moving,1096,1104]),('L96-seam-held',[1690,1696]),
                       ('A-signature-1188',[1188]),('A-signature-1980',[1980])]:
        path=bundle/'offline/inputs'/('central/raw/runs' if arm.startswith('L') else 'turns')/arm/'guest'
        pools=readcsv(next(path.glob('s2-visual-pool.csv*')))
        poses=readcsv(next(path.glob('s2-poses.csv*')))
        for frame in frames:
            pose=next(r for r in poses if int(r['frame'])==frame)
            pool=[r for r in pools if int(r['frame'])==frame]
            actual=[cell_mesh(embedded,r)[:2] for r in pool if int(r['submitted']) and int(r['built'])]
            cells=[(int(r['cx']),int(r['cz'])) for r in pool if int(r['built']) or int(r['requested'])]
            xx,zz=zip(*cells);keep=(-512+32*min(xx),-512+32*min(zz),-512+32*(1+max(xx)),-512+32*(1+max(zz)))
            cases.append((arm+'-'+str(frame),[float(pose[k]) for k in keys],keep,actual,'captured native A'))
    for tag in ('RIDGE','NEAR_SURFACE','CORNER','EDGE','NEAR_CLIP','INSIDE','OUT'):
        geo=json.loads((bundle/'visual/cases'/tag/'ON/geometry.json').read_text())
        pose=np.array(geo['poseBits'],dtype='<u4').view('<f4').tolist()
        cases.append((tag,pose,None,[dense],'dense source'))
    cases.append(('high-125AGL',[0,float(embedded[256,256])+125,0,180,float(embedded[326,346])+10,140],None,[dense],'dense source'))
    return cases


def render_report(opt):
    sys.path.insert(0,str(opt.bundle/'offline/scripts'))
    from compare_cameras import Depth,FX,FY,WIDTH,ptr,IP,view
    from matched_turns import dist2D
    load=lambda p:Package((p/'QINDEX.BIN').read_bytes(),(p/'QGEOM.BIN').read_bytes())
    packs={n:load(opt.packs/f'R{n}') for n in (16,8)}
    plans={n:Oracle(p) for n,p in packs.items()}
    templates={n:[np.array(topology(n,m)[0],dtype=np.int32).reshape(-1,3) for m in range(16)] for n in packs}
    h=read_source(opt.bundle/'reference_native/reference/scene/terrain-main.heights')
    eh=np.fromfile(opt.embedded,dtype='<f4').reshape(513,513)
    xx,zz=np.meshgrid(np.arange(-512,513,2),np.arange(-512,513,2))
    densev=np.column_stack([xx.ravel(),h.ravel(),zz.ravel()])
    a=np.arange(513**2,dtype=np.int32).reshape(513,513)[:-1,:-1].ravel()
    densef=np.concatenate([np.column_stack([a,a+513,a+1]),np.column_stack([a+1,a+513,a+514])])
    cs=cases(opt.bundle,eh,(densev,densef))
    cam=Depth(opt.helpers);cam.focal=FY
    from raster_oracle import effective_near,image as render,metrics as compare_depth
    effective=effective_near()
    image=lambda items:render(cam,items)
    metrics=lambda a,q:compare_depth(cam,a,q)
    meshes={}
    def geometry(n,drawn):
        for i,m in drawn.items():
            if (n,i) not in meshes:
                x,z,w,d=packs[n].rect[i]
                xs=(x+np.arange(n+1)*(w//n))*2-512;zs=(z+np.arange(n+1)*(w//n))*2-512
                gx,gz=np.meshgrid(xs,zs)
                meshes[n,i]=np.column_stack([gx.ravel(),packs[n].grids[i].ravel(),gz.ravel()])
            yield meshes[n,i],templates[n][m]
    opt.out.mkdir(exist_ok=True,parents=True)
    (opt.out/'images').mkdir(exist_ok=True)
    data=[];coverage=[];calibration={}
    for tag,pose,keep,ref,reference in cs:
        cam.set_camera(pose);A=image(ref)
        if tag.startswith('A-signature'):
            frame=tag.split('-')[-1];gs=np.asarray(Image.open(opt.bundle/f'offline/images/archived-A-{frame}.png').convert('RGB'))
            # Stage 1 uses the first row's modal sky RGB for this capture.
            colors,counts=np.unique(gs[:12].reshape(-1,3),axis=0,return_counts=True)
            sk=np.median(gs[0].astype(float),axis=0);g=np.max(np.abs(gs.astype(float)-sk),axis=2)>5
            tops=lambda m:np.where(m.any(axis=0),m.argmax(axis=0),WIDTH)
            diff=np.abs(tops(A>0)-tops(g));calibration[tag]=dict(p50=float(np.percentile(diff,50)),p95=float(np.percentile(diff,95)),max=int(diff.max()))
        for n in (16,8):
            oracle=plans[n]
            if tag in ('RIDGE','NEAR_SURFACE','high-125AGL') or tag.startswith('A-signature'):
                for lod in range(3):
                    ids=list(range((4**lod-1)//3,(4**(lod+1)-1)//3));v,_=oracle.visibility(cam,keep)
                    drawn={i:0 for i in ids if v[i]}
                    geometry_depth=image(geometry(n,drawn))
                    pinned=len(ids)+int(lod>0)
                    rec=oracle.cost[0][2]
                    coverage.append(dict(n=n,pose=tag,frontier=lod,drawn=len(drawn),pinned=pinned,
                        frontierStreamBytes=len(ids)*rec*32,streamBytes=pinned*rec*32,
                        allocatedBytes=pinned*((rec+31)//32)*1024,quality=metrics(A,geometry_depth)))
            for cap in (10000,15000,None):
                cut,drawn,stats=oracle.plan(cam,keep,cap)
                Q=image(geometry(n,drawn))
                data.append(dict(n=n,case=tag,pose=pose,reference=reference,referenceTriangles=sum(len(f) for v,f in ref),
                                 cap=cap,keep=keep,drawn=drawn,cut=cut,**stats,quality=metrics(A,Q)))
                if n==16 and cap==15000 and tag in ('RIDGE','NEAR_SURFACE','L96-seam-moving-1096','A-signature-1188-1188','high-125AGL'):
                    av=view(A);qv=view(Q);diff=np.minimum(255,5*np.abs(av.astype(int)-qv.astype(int))).astype('B')
                    Image.fromarray(np.concatenate([av,qv,diff],axis=1)).save(opt.out/'images'/f'{tag}.png')
                    lodmap=np.zeros((oracle.limit,oracle.limit,3),dtype='B')
                    for i in cut:
                        x,z,X,Z=oracle.box[i];d=oracle.depth[i];lodmap[z:Z,x:X]=[20+d*28,180-d*23,60+d*23]
                    Image.fromarray(lodmap).resize((256,256),Image.Resampling.NEAREST).save(opt.out/'images'/f'{tag}-lod.png')
        print(tag,flush=True)
    (opt.out/'static-cuts.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    (opt.out/'coarse-coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
    (opt.out/'calibration.json').write_text(json.dumps(dict(cameraNear=effective,referenceCapture=calibration),indent=2)+'\n')


if __name__=='__main__':
    pp=argparse.ArgumentParser(description=__doc__)
    for a in ('bundle','helpers','embedded','packs','out'):pp.add_argument(a,type=Path)
    render_report(pp.parse_args())

