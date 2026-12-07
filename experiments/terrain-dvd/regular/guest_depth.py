"""Reconstruct the actual rich EE cut, seam masks and submitted surface at selected route frames."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import struct
import sys
import numpy as np
from PIL import Image
from validate import Package
from patterns import topology
from cut_oracle import Oracle
from pack_regular import sha,read_source
from compare import cases,readcsv
from raster_oracle import image,metrics,effective_near


def guest_masks(payload,nodes):
    raw=gzip.decompress(payload.read_bytes()) if payload.suffix=='.gz' else payload.read_bytes()
    h=struct.unpack_from('<16I',raw);stride,n=h[2:4];off=64+stride*n
    assert h[6]==h[7]==0 and h[9]==294912000 and h[12]==nodes
    if len(raw)<off+32:raise ValueError('This trace does not contain a rich EE membership trailer.')
    magic,cap,events,loss,_,size,es,_=struct.unpack_from('<8I',raw,off)
    assert magic==0x31544451 and cap==n and not loss and es==24 and size%5==0
    off+=32
    assert len(raw)==off+size*n+es*events
    from horizon import bits
    for f in range(n):
        pos=off+f*size
        masks=[int.from_bytes(raw[pos+j*size//5:pos+(j+1)*size//5],'little') for j in range(5)]
        assert masks[3]&~masks[2]==0 and masks[2]&~masks[1]==0
        yield f,set(bits(masks[2])),list(bits(masks[3]))


def main(opt):
    sys.path[:0]=[str(opt.bundle/'offline/scripts'),str(opt.bundle/'visual')]
    from compare_cameras import Depth,FY,view
    from horizon import covered_circle,overlaps
    from matched_turns import dist2D
    pack=Package((opt.pack/'QINDEX.BIN').read_bytes(),(opt.pack/'QGEOM.BIN').read_bytes())
    # Input provenance matters because reordered packs have identical geometry and different raw bytes.
    info=json.loads((opt.run/'run.json').read_text())
    assert info['payloads']['QINDEX.BIN']['sha256']==sha(opt.pack/'QINDEX.BIN')
    n=pack.n;oracle=Oracle(pack);cam=Depth(opt.helpers);cam.focal=FY
    template=[np.array(topology(n,m)[0],dtype='i4').reshape(-1,3) for m in range(16)]
    h=read_source(opt.bundle/'reference_native/reference/scene/terrain-main.heights')
    eh=np.fromfile(opt.embedded,dtype='<f4').reshape(513,513)
    xx,zz=np.meshgrid(np.arange(-512,513,2),np.arange(-512,513,2));a=np.arange(513**2,dtype=np.int32).reshape(513,513)[:-1,:-1].ravel()
    dense=(np.column_stack([xx.ravel(),h.ravel(),zz.ravel()]),np.concatenate([np.column_stack([a,a+513,a+1]),np.column_stack([a+1,a+513,a+514])]))
    samples=cases(opt.bundle,eh,dense,extra_moving=(1092,))
    actual={int(tag.split('-')[-1]):(tag,pose,keep,ref) for tag,pose,keep,ref,reference in samples if reference=='captured native A' and (tag.startswith('A-signature')==(opt.route==1))}
    route={int(r['frame']):r for r in readcsv(opt.bundle/'reference_native/comparison/route-windows.csv.gz') if int(r['route'])==opt.route}
    selected=set(actual) if opt.radius is None else set(actual)|{0,119,239,359,660,1000,1187,1400,1750,1979,2009}
    if opt.survey:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stage2study'))
        from deadlines import pose_at
        actual={}
        selected={0,119,239,359,480,600,719,800,839,840,960,1079,1080,1320,1619,1620,1740,1799,1919}
    rows=readcsv(opt.run/'frames.csv.gz')
    payload=next((opt.run/k for k in ('payload.bin','payload.bin.gz') if (opt.run/k).is_file()))
    output=[];meshcache={};old=None;known={};rowsChecked=0
    opt.out.mkdir(exist_ok=True,parents=True)
    for frame,cut,ids in guest_masks(payload,len(pack.rect)):
        if cut!=old:
            known=oracle.masks(cut);old=cut
        drawn={i:known[i] for i in ids}
        expected=sum(oracle.cost[m][1 if opt.representation=='list' else 2] for m in drawn.values())
        assert expected==int(rows[frame]['q_records']) and len(ids)==int(rows[frame]['q_bags']),(frame,expected,rows[frame]['q_records'])
        rowsChecked+=1
        if frame not in selected:continue
        if opt.survey:
            fixture=pose_at(frame,eh,100+opt.survey)
            pose=[*fixture.eye,*(fixture.eye+10*fixture.planes[0])]
        else:
            row=route[frame]
            pose=[float(row[k]) for k in ('eye_x','eye_y','eye_z','at_x','at_y','at_z')]
        tag,reference_pose,keep,ref=actual.get(frame,('dense-'+str(frame),pose,None,[dense]))
        camera_delta=float(np.max(np.abs(np.asarray(pose)-reference_pose)))
        # A held diagnostic can have the same frame number as a moving replay and a different camera.
        if camera_delta<=.001:
            pose=reference_pose
        else:
            tag='dense-historical-camera-mismatch-'+str(frame);ref=[dense]
        cam.set_camera(pose);A=image(cam,ref)
        def surface(mapping):
            for i,m in mapping.items():
                if i not in meshcache:
                    x,z,w,d=pack.rect[i];u=np.arange(n+1)*(w//n)
                    gx,gz=np.meshgrid(2*(x+u)-512,2*(z+u)-512)
                    meshcache[i]=np.column_stack([gx.ravel(),pack.grids[i].ravel(),gz.ravel()])
                yield meshcache[i],template[m]
        Q=image(cam,surface(drawn))
        res=dict(frame=frame,pose=pose,reference=tag,heldCameraVsRouteMaxComponentM=camera_delta,
                 cut=known.copy(),drawn=drawn,triangles=sum(oracle.cost[m][0] for m in drawn.values()),records=expected,quality=metrics(cam,A,Q))
        xz=cam.eye[[0,2]]
        def rect(i):
            x,z,w,d=pack.rect[i];return (2*x-512,2*z-512,2*(x+w)-512,2*(z+w)-512)
        area=lambda r:(r[2]-r[0])*(r[3]-r[1])
        if opt.radius is not None:
            R=opt.radius
            pre={i:known[i] for i in cut if R==0 or overlaps(rect(i),xz,R)}
            rr=[rect(i) for i in pre]
            dr=[rect(i) for i in ids]
            exact=covered_circle((-512,-512,512,512),xz,R) if R else 1024**2
            before=image(cam,surface(pre))
            res['exposure']=dict(radius=R,requiredArea=exact,touchedArea=sum(map(area,rr)),overshootBeforeFrustum=sum(map(area,rr))-exact,
                                 pixelsLostAfterCull=int(np.sum((before>0)&(Q==0))),maxInverseDepthDeltaAfterCull=float(np.max(np.abs(before-Q))),
                                 submittedArea=sum(map(area,dr)),submittedOutsideRadius=sum(area(r)-covered_circle(r,xz,R) for r in dr) if R else 0,
                                 visibleGroundPixelsBeyondRadius=int(np.sum((Q>0)&(dist2D(cam,Q)>R))) if R else 0)
            if opt.host_plan:
                ideal,visible,counts=oracle.plan(cam,None,opt.host_plan,opt.representation,radius=R)
                res['hostPlan']=dict(counts=counts,quality=metrics(cam,A,image(cam,surface(visible))))
        if frame in actual or (opt.survey and frame in (0,800,1079,1619,1740)):
            v=view(A);q=view(Q);diff=np.minimum(255,5*np.abs(v.astype(int)-q.astype(int))).astype('B')
            Image.fromarray(np.concatenate([v,q,diff],axis=1)).save(opt.out/f'{tag}-depth.png')
            lod=np.zeros((oracle.limit,oracle.limit,3),dtype='B')
            for i in cut:
                x,z,X,Z=oracle.box[i];d=oracle.depth[i];lod[z:Z,x:X]=[20+d*28,180-d*23,60+d*23]
            Image.fromarray(lod).resize((256,256),Image.Resampling.NEAREST).save(opt.out/f'{tag}-lod.png')
        output.append(res)
    assert len(rows)==rowsChecked and len(output)>0
    out=dict(elf=info['embedded_elf']['sha256'],iso=info['image_sha256'],index=sha(opt.pack/'QINDEX.BIN'),sourceTrace=sha(payload),
             allRowsValidated=rowsChecked,mode=opt.representation,scope='nearest hits reconstructed from EE membership and verified strip/list record counts',
             effectiveNearMetres=effective_near(),samples=output)
    (opt.out/'guest-depth.json').write_text(json.dumps(out,indent=2)+'\n')
    print(opt.run,rowsChecked,len(output),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('bundle','helpers','embedded','pack','run','out'):a.add_argument(k,type=Path)
    a.add_argument('--route',type=int,choices=(0,1),default=1);a.add_argument('--radius',type=float,help='XZ radius, 0 for whole map')
    a.add_argument('--representation',choices=('list','strip'),required=True)
    a.add_argument('--survey',type=int,choices=(20,40),help='survey horizontal speed in m/s')
    a.add_argument('--host-plan',type=int,help='also render the immediately available bounded host plan under this triangle cap')
    main(a.parse_args())

