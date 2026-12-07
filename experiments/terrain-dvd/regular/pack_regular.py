"""Build the QDV2 regular-grid packages and exhaustively audit their packed geometry."""
import argparse
import csv
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
import struct
import zlib
import numpy as np
from patterns import block_pattern, block_mask, topology

HEADER=struct.Struct('<4s7I')
NODE=struct.Struct('<13f7I')
SECTOR=2048
PAGE=65536
SOURCE_SHA='6b0489b10870a6a94896e1145855378f572c4a595ba1a704ca892ec6e0db83c7'


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read_source(path):
    assert sha(path)==SOURCE_SHA
    with path.open('r') as f:
        assert f.readline().split()==['513','513']
        y=np.fromfile(f,dtype='<f4',sep=' ').reshape(513,513)
    assert np.isfinite(y).all()
    return y


def rectangles(n):
    rows=[(0,0,512,0)]
    for x,z,w,d in rows:
        if w>n:
            half=w//2
            rows.extend((x+xx*half,z+zz*half,half,d+1) for zz in range(2) for xx in range(2))
    return rows


@lru_cache(maxsize=None)
def stencil(stride,mask):
    """Overlay vertices: fine lattice vertices plus centres where opposing diagonals cross."""
    w=2*stride
    iz,ix=np.mgrid[0:w+1,0:w+1]
    cz,cx=np.mgrid[0:w,0:w]
    x=np.r_[ix.ravel(),cx.ravel()+.5]/stride
    z=np.r_[iz.ravel(),cz.ravel()+.5]/stride
    indices=np.full((3,len(x)),-1,dtype=int)
    weights=np.zeros((3,len(x)))
    for tri in block_pattern(mask):
        (ax,az),(bx,bz),(cx,cz)=[(i%3,i//3) for i in tri]
        det=(bx-ax)*(cz-az)-(bz-az)*(cx-ax)
        b=((x-ax)*(cz-az)-(z-az)*(cx-ax))/det
        c=((z-az)*(bx-ax)-(x-ax)*(bz-az))/det
        inside=(b>=0)&(c>=0)&(b+c<=1)
        indices[:,inside]=np.asarray(tri)[:,None]
        weights[:,inside]=np.asarray([1-b-c,b,c])[:,inside]
    assert (indices>=0).all()
    return indices,weights


def errors_for_blocks(y,n,stride,positions,allowed):
    """Batch all same-stride blocks. The RMS/P95 population is the dense source vertices."""
    block_n=n//2
    count=len(positions)
    base_max=np.zeros((count,block_n,block_n))
    delta=np.zeros((16,count,block_n,block_n))
    rms=np.zeros(count);p95=np.zeros(count);ridge=np.zeros(count)
    # Keep peak temporary dense arrays bounded at deep strides.
    chunk=max(1,min(256,1000000//((n*stride+1)**2)))
    gz,gx=np.mgrid[:2*stride+1,:2*stride+1]
    nz,nx=np.mgrid[:block_n,:block_n]
    for begin in range(0,count,chunk):
        pp=positions[begin:begin+chunk]
        x=np.array([p[0] for p in pp])[:,None,None]+2*stride*nx
        z=np.array([p[1] for p in pp])[:,None,None]+2*stride*nz
        strips=y[z[...,None,None]+gz,x[...,None,None]+gx].astype(float)
        samples=strips[...,::stride,::stride].reshape((*x.shape,9))
        # The source diagonal is 10--01, so the exact midpoint is their average.
        centers=(strips[...,1:,:-1]+strips[...,:-1,1:])*.5
        truth=np.concatenate([strips.reshape((*x.shape,-1)),centers.reshape((*x.shape,-1))],axis=-1)
        def eval_err(local_mask,pick):
            indices,weights=stencil(stride,local_mask)
            vv=samples[pick]
            approx=sum(vv[:,indices[k]]*weights[k] for k in range(3))
            return np.abs(approx-truth[pick])
        allblocks=np.ones(x.shape,bool)
        raw=eval_err(0,allblocks).reshape(truth.shape)
        block_max=raw.max(axis=-1)
        base_max[begin:begin+len(pp)]=block_max
        # Assemble each original vertex exactly once for distribution.
        local=raw[...,:gz.size].reshape(strips.shape)
        error=np.empty((len(pp),n*stride+1,n*stride+1))
        for bz in range(block_n):
            for bx in range(block_n):
                startz=bz*2*stride;startx=bx*2*stride
                error[:,startz:startz+gz.shape[0],startx:startx+gz.shape[1]]=local[:,bz,bx]
        rms[begin:begin+len(pp)]=np.sqrt(np.mean(error**2,axis=(1,2)))
        p95[begin:begin+len(pp)]=np.percentile(error,95,axis=(1,2))
        for k,(px,pz,w,d) in enumerate(pp):
            dense=y[pz:pz+w+1,px:px+w+1]
            ridge[begin+k]=np.max(error[k][dense>=np.percentile(dense,90)])
        for mask in range(1,16):
            lm=np.asarray([[block_mask(2*i,2*j,n,mask) for i in range(block_n)] for j in range(block_n)])
            value=block_max.copy()
            for typ in np.unique(lm):
                if typ==0:continue
                pick=np.broadcast_to(lm==typ,x.shape)
                value[pick]=eval_err(int(typ),pick).max(axis=-1)
            delta[mask,begin:begin+len(pp)]=value
    base=base_max.max(axis=(1,2))
    delta[0]=base_max
    per_variant=delta.max(axis=(2,3))
    worst=np.max(np.where(allowed,per_variant,-1),axis=0)
    return base,worst,rms,p95,ridge,per_variant


def build(path,y,n,out):
    out.mkdir(exist_ok=True,parents=True)
    rect=rectangles(n)
    count=len(rect);depth=rect[-1][3]
    rows=[{} for _ in rect]
    costs=[(len(ls)//3,len(ls),len(st),(len(st)+74)//75)
           for ls,st in (topology(n,m) for m in range(16))]
    for d in range(depth+1):
        ids=[i for i,r in enumerate(rect) if r[3]==d]
        pos=[rect[i] for i in ids]
        allowed=np.array([[not(m & ((1 if x==0 else 0)|(2 if x+w==512 else 0)|(4 if z==0 else 0)|(8 if z+w==512 else 0))) for x,z,w,_ in pos] for m in range(16)])
        base,largest,rms,p95,ridge,variants=errors_for_blocks(y,n,pos[0][2]//n,pos,allowed)
        for k,i in enumerate(ids):
            x,z,w,_=rect[i]
            possible=((1 if (x//w)%2==0 else 2)|(4 if (z//w)%2==0 else 8)) if d else 0
            legal=[m for m in range(16) if allowed[m,k] and (m & ~possible)==0]
            rows[i]=dict(node=i,level=d,baselineMax=float(base[k]),legalMaskMax=float(max(variants[m,k] for m in legal)),
                         allInteriorMaskMax=float(largest[k]),latticeRms=float(rms[k]),
                         latticeP95=float(p95[k]),upperDecileHeightMax=float(ridge[k]),
                         variants=[float(variants[m,k]) if m in legal else None for m in range(16)])
    for i in reversed(range(count)):
        ch=4*i+1
        rows[i]['error']=max([rows[i]['allInteriorMaskMax']]+([r['error'] for r in rows[ch:ch+4]] if ch<count else []))
    geom=bytearray();catalog=bytearray()
    for i,(x,z,w,d) in enumerate(rect):
        pad=(-len(geom))%16;geom.extend(bytes(pad));offset=len(geom)
        dense=y[z:z+w+1,x:x+w+1];stride=w//n
        patch=dense[::stride,::stride].copy(order='C')
        payload=patch.tobytes();geom.extend(payload)
        bounds=[x*2-512,float(patch.min()),z*2-512,(x+w)*2-512,float(patch.max()),(z+w)*2-512]
        traversal=bounds.copy();traversal[1]=float(dense.min());traversal[4]=float(dense.max())
        e=rows[i]['error'];stored=np.float32(e)
        if stored<e:stored=np.nextafter(stored,np.float32(np.inf))
        catalog.extend(NODE.pack(*bounds,*traversal,float(stored),i,offset,len(payload),costs[0][1],costs[0][1]*32,zlib.crc32(payload),2))
    geom.extend(bytes((-len(geom))%SECTOR))
    (out/'QINDEX.BIN').write_bytes(HEADER.pack(b'QDV2',2,HEADER.size,NODE.size,count,depth,PAGE,len(geom))+catalog)
    (out/'QGEOM.BIN').write_bytes(geom)
    with gzip.open(out/'node-errors.csv.gz','wt',newline='') as f:
        writer=csv.writer(f);writer.writerow(['node','depth','baseline_exact_max_m','legal_mask_exact_max_m','baseline_lattice_rms_m','baseline_lattice_p95_m','baseline_top_decile_y_max_m','propagated_error_m',*[f'mask_{m}_exact_max_m' for m in range(16)]])
        for r in rows:writer.writerow([r[k] for k in ('node','level','baselineMax','legalMaskMax','latticeRms','latticeP95','upperDecileHeightMax','error')]+r['variants'])
    report=dict(n=n,source=sha(path),nodes=count,depth=depth,DVDBytes=len(geom),catalogBytes=32+len(catalog),
                payloadBytes=count*(n+1)**2*4,root=rows[0],gridVertexSamples=(n+1)**2,
                maskCosts=[dict(mask=m,triangles=c[0],listRecords=c[1],stripRecords=c[2],stripPackages=c[3]) for m,c in enumerate(costs)],
                files={f:sha(out/f) for f in ('QINDEX.BIN','QGEOM.BIN','node-errors.csv.gz')})
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    print(n,len(geom),rows[0]['baselineMax'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--n',type=int,choices=(8,16),required=True);a=p.parse_args()
    build(a.source,read_source(a.source),a.n,a.output)

