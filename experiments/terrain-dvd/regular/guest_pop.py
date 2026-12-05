"""Measure real split publications at consecutive bit-identical replay cameras."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from validate import Package
from patterns import topology
from cut_oracle import Oracle
from pack_regular import sha
from compare import readcsv
from guest_depth import guest_masks
from raster_oracle import image,metrics


def main(opt):
    sys.path[:0]=[str(opt.bundle/'offline/scripts'),str(opt.bundle/'visual')]
    from compare_cameras import Depth,view
    p=Package((opt.pack/'QINDEX.BIN').read_bytes(),(opt.pack/'QGEOM.BIN').read_bytes())
    o=Oracle(p);n=p.n;cam=Depth(opt.helpers);mem={}
    patterns=[np.array(topology(n,m)[0],dtype='i4').reshape(-1,3) for m in range(16)]
    run=json.loads((opt.run/'run.json').read_text())
    assert run['payloads']['QINDEX.BIN']['sha256']==sha(opt.pack/'QINDEX.BIN')
    rows=readcsv(opt.run/'frames.csv.gz')
    route={int(r['frame']):tuple(float(r[k]) for k in ('eye_x','eye_y','eye_z','at_x','at_y','at_z')) for r in readcsv(opt.bundle/'reference_native/comparison/route-windows.csv.gz') if int(r['route'])==opt.route}
    def geom(drawn):
        for i,m in drawn.items():
            if i not in mem:
                x,z,w,d=p.rect[i];u=np.arange(n+1)*(w//n);xx,zz=np.meshgrid(2*(x+u)-512,2*(z+u)-512)
                mem[i]=np.column_stack([xx.ravel(),p.grids[i].ravel(),zz.ravel()])
            yield mem[i],patterns[m]
    payload=next(f for k in ('payload.bin','payload.bin.gz') if (f:=opt.run/k).is_file())
    prev=None;out=[];peak=-1
    opt.out.mkdir(exist_ok=True,parents=True)
    for frame,cut,ids in guest_masks(payload,len(p.rect)):
        if prev is not None and int(rows[frame]['q_splits']) and route[frame-1]==route[frame]:
            before,pids=prev;pm=o.masks(before);qm=o.masks(cut)
            pdraw={i:pm[i] for i in pids};qdraw={i:qm[i] for i in ids}
            cam.set_camera(route[frame]);aa=image(cam,geom(pdraw));qq=image(cam,geom(qdraw));m=metrics(cam,aa,qq)
            shared=(aa>0)&(qq>0);changes=np.abs(1/aa[shared]-1/qq[shared])
            affected=int((changes>0.1).sum())
            row=dict(before=frame-1,after=frame,pose=route[frame],parent=int(rows[frame]['q_cutHash'])-1,
                     changedOver10cm=affected,sharedPixels=int(shared.sum()),drawnBefore=pdraw,drawnAfter=qdraw,quality=m)
            out.append(row)
            if affected>peak:
                peak=affected
                v=view(aa);q=view(qq);diff=np.zeros(aa.shape,'B');diff[shared]=np.minimum(255,60*changes).astype('B')
                diff[(aa>0)^(qq>0)]=255
                Image.fromarray(np.concatenate([v,q,np.repeat(diff[:,:,None],3,axis=2)],axis=1)).save(opt.out/'largest-pop.png')
        prev=cut,ids
    assert out
    result=dict(run=opt.run.parent.name,elf=run['embedded_elf']['sha256'],trace=sha(payload),
                scope='all split publications on consecutive identical replay eye and look vectors, selected by maximum joint pixels changing over 0.1 m',
                largest=max(out,key=lambda r:r['changedOver10cm']),pairs=out)
    (opt.out/'popping.json').write_text(json.dumps(result,indent=2)+'\n')
    print(len(out),result['largest']['before'],result['largest']['after'],peak,flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('bundle','helpers','pack','run','out'):a.add_argument(key,type=Path)
    a.add_argument('--route',type=int,default=1);main(a.parse_args())
