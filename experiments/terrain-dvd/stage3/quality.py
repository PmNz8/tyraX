"""Compare the measured cut to captured native terrain with the original C0 sky in both arms."""
import argparse,csv,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'regular'))
from compare import cases
from validate import Package
from patterns import topology
from raster_oracle import image,metrics
from sky_dome import depth as sky_depth,visible_ground

def main(a):
    sys.path[:0]=[str(a.kit/'offline/scripts'),str(a.kit/'visual')]
    from compare_cameras import Depth,view
    from coverage import inner
    from matched_turns import dist2D
    raw=(a.kit/'reference_native/game/measured/t2m.elf').read_bytes()
    eh=np.frombuffer(raw,offset=3472824,count=513**2,dtype='<f4').reshape(513,513)
    refs={tag:(pose,ref) for tag,pose,_,ref,k in cases(a.kit,eh,None,(1092,)) if k=='captured native A'}
    p=Package((a.pack/'QINDEX.BIN').read_bytes(),(a.pack/'QGEOM.BIN').read_bytes())
    patterns=[np.array(topology(16,m)[0],dtype=np.int32).reshape(-1,3) for m in range(16)]
    cam=Depth(a.helpers);a.out.mkdir(exist_ok=True,parents=True);out=[];verts={}
    for path in sorted(a.depth.glob('*/guest-depth.json')):
        for r in json.loads(path.read_text())['samples']:
            if r['frame'] not in (1088,1092,1096,1104,1696,1188,1980):continue
            pose,ref=refs[r['reference']]
            assert np.max(np.abs(np.asarray(pose)-r['pose']))<.001
            cam.set_camera(pose);A=image(cam,ref);meshes=[]
            for key,mask in r['drawn'].items():
                i=int(key);x,z,w,_=p.rect[i]
                if i not in verts:
                    u=np.arange(17)*(w//16);xx,zz=np.meshgrid(2*(x+u)-512,2*(z+u)-512)
                    verts[i]=np.column_stack([xx.ravel(),p.grids[i].ravel(),zz.ravel()])
                meshes.append((verts[i],patterns[mask]))
            Q=image(cam,meshes);sky=sky_depth(cam)
            am=visible_ground(A,sky);qm=visible_ground(Q,sky)
            aa=np.where(am,A,0);qq=np.where(qm,Q,0)
            q=metrics(cam,aa,qq);near=q['radial']['0']
            missing=am&~qm;extra=qm&~am
            interior=inner(am)&~qm
            bothInterior=inner(am)&inner(~qm)
            r0=dist2D(cam,A);r1=dist2D(cam,Q)
            row=dict(route=path.parent.name,frame=r['frame'],published=len(r['cut']),drawn=len(r['drawn']),
                triangles=r['triangles'],records=r['records'],nearP95=near.get('p95'),nearReference=near['A'],nearShared=near['joint'],
                nearMissing=near['missing'],nativeOnly=int(missing.sum()),experimentalOnly=int(extra.sum()),
                nativeOnlyInsideNative2px=int(interior.sum()),nativeOnlyBeyondBothEdges2px=int(bothInterior.sum()),
                nearInside2px=int((interior&(r0<32)).sum()),extraBeyond256=int((extra&(r1>256)).sum()),
                skylineP95=q['skylineP95'],bands=q['radial'])
            overlay=np.zeros((*am.shape,3),dtype='B');overlay[am&qm]=(110,110,110);overlay[missing]=(238,54,94);overlay[extra]=(245,181,66)
            joint=am&qm;delta=np.zeros(am.shape,'B');delta[joint]=np.clip(np.abs(1/aa[joint]-1/qq[joint])*100,0,255).astype('B')
            composite=np.concatenate([view(aa),view(qq),overlay,np.stack([delta]*3,axis=-1)],axis=1)
            Image.fromarray(composite).save(a.out/(path.parent.name+'-'+str(r['frame'])+'.png'))
            out.append(row)
    assert len(out)==7
    (a.out/'seven.json').write_text(json.dumps(out,indent=2));print([(r['frame'],round(r['nearP95'],4),r['nearMissing']) for r in out])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('kit','helpers','pack','depth','out'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
