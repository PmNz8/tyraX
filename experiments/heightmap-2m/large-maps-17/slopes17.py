"""Check projected grain along equal physical distances on actual steep faces.

This measures directional contrast on a fixed set of GS readbacks. It does
not infer a texture stretch factor from screen-space pixels. The factor
itself is calculated from the selected 3D triangle.
"""
import numpy as np
from visual17 import sources, frame, q, project, read_json, RESULTS, save, replay
from stability17 import trace, locate, Y
from rollup16 import series


CASES=('crest','rocky','shale','face','snow','gully','hollow')
KEYS=('C16b','C17','grain')


def bilinear(im,u,v):
    x=u.astype(int)
    z=v.astype(int)
    a=u-x
    b=v-z
    return ((1-a)*(1-b)*im[z,x]+a*(1-b)*im[z,x+1]
          +(1-a)*b*im[z+1,x]+a*b*im[z+1,x+1])


def samples(archive,k,length):
    r=archive['C17']['rows'][k]
    prev=archive['C17']['rows'][k-1]
    if r['submitted'] or prev['submitted']:
        return
    sim=replay()
    q.rebuild(sim,r,None)
    tiles=sim.draw
    x,z,y,t=trace(sim,tiles,r,48)
    i,d,h,c,w=locate(tiles,x,z)
    assert np.max(np.abs(h-y[i]),initial=0)<.00025
    x,z=x[i],z[i]
    u,v,depth=project(r,x,z,h)
    use=(d<=8)&(depth>=8)&(depth<=210)&((abs(u)>152)|(v>85)|(v<-211))
    if not use.any():
        return
    x,z,h,c,depth=(v[use] for v in (x,z,h,c,depth))
    keep=np.ones(len(x),bool)

    def heights(px,pz):
        i,_,val,cs,_=locate(tiles,px,pz)
        select=np.zeros(len(x),bool)
        select[i]=(c[i]==cs).all(1)
        keep[:]&=select
        out=h.copy()
        out[i]=val
        return out

    # Both tangents lie on this exact triangle. Reject anything crossing
    # a diagonal, a different mesh cell or the optical rider exclusion.
    gx=(heights(x+.001,z)-h)*1000
    gz=(heights(x,z+.001)-h)*1000
    gradient=np.hypot(gx,gz)
    ratio=np.sqrt(1+gradient**2)
    keep&=gradient>0.1
    dx,dz=(a/np.maximum(.01,gradient) for a in (gx,gz))
    pairs=[]
    for ax,az in ((dx/ratio,dz/ratio),(-dz,dx)):
        ends=[]
        for scale in (-length/2,length/2):
            xx,zz=x+scale*ax,z+scale*az
            yy=heights(xx,zz)
            a,b,t=project(r,xx,zz,yy)
            keep&=(t>=8)&(t<=210)&(abs(a)<221)&(abs(b)<221)
            keep&=(abs(a)>152)|(b>85)|(b<-211)
            ends.append((224+a,224-b))
        (x1,y1),(x2,y2)=ends
        spacing=np.hypot(x1-x2,y1-y2)
        keep&=spacing>=1.5
        pairs.append((x1,y1,x2,y2,spacing))
    if not keep.any():
        return
    fields={arm:frame(archive,arm,k)[:,:,:3]@Y for arm in ('C16b','C17','flat')}
    fields['grain']=fields['C17']-fields.pop('flat')
    result=[ratio[keep],depth[keep]]
    for x1,y1,x2,y2,spacing in pairs:
        result.append(spacing[keep])
        for a in KEYS:
            delta=bilinear(fields[a],x1[keep],y1[keep])-bilinear(fields[a],x2[keep],y2[keep])
            result.append(delta)
    return np.column_stack(result)


def describe(name,distance,bucket,v):
    record=dict(scene=name,metres=distance,band=bucket,n=len(v))
    if not len(v):return record
    record.update(stretch=float(v[:,0].mean()),peak=float(v[:,0].max()),overTwo=int((v[:,0]>2).sum()),
                  medianDepth=float(np.median(v[:,1])),pxUphill=float(np.median(v[:,2])),
                  pxContour=float(np.median(v[:,6])))
    for j,key in enumerate(KEYS):
        a,b=[float(np.sqrt(np.mean(v[:,i+j]**2))) for i in (3,7)]
        record[key+'Up']=a
        record[key+'Along']=b
        record[key+'Ratio']=a/b if b else None
    return record


def audit():
    rows=[]
    for name in CASES:
        ref=read_json(RESULTS/'visual17/stills'/(name+'.json'))
        data=sources(['control17','light17','flat17'],ref['label'])
        assert all(data[k]['hash']==ref['sources'][k]['sha256'] for k in data)
        for length in (.5,1.):
            parts=[samples(data,k,length) for k in ref['matched']]
            useful=[a for a in parts if a is not None]
            if not useful:continue
            v=np.concatenate(useful)
            comparable=np.maximum(v[:,2],v[:,6])<=1.15*np.minimum(v[:,2],v[:,6])
            for label,mask in [('all',v[:,0]>0),('steep',v[:,0]>1.5),('extreme',v[:,0]>2),
                               ('balancedSteep',comparable&(v[:,0]>1.5))]:
                rows.append(describe(name,length,label,v[mask]))
            if length==1.:
                print(name,len(v),int((v[:,0]>2).sum()),float(v[:,0].max()),flush=True)
    save(RESULTS/'tables/slopes17.json',dict(records=rows))
    series(RESULTS/'tables/slopes17.csv',rows)


if __name__=='__main__':audit()
