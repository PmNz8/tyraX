"""Measure the FP32 edge-snap control against canonical indexed seams."""
import argparse
import json
from pathlib import Path
import numpy as np
from pack_regular import read_source,stencil
from validate import Package
from patterns import block_mask,topology


def evaluate(y,rect,grid,mask,method):
    x,z,w,d=rect;n=len(grid)-1;stride=w//n
    data=grid.copy()
    if method=='snap':
        for side,edge in enumerate((data[:,0],data[:,-1],data[0,:],data[-1,:])):
            if mask & (1<<side):edge[1::2]=((edge[:-2:2].astype(float)+edge[2::2])*.5).astype('<f4')
    worst=0.
    for j in range(0,n,2):
        for i in range(0,n,2):
            ox=x+i*stride;oz=z+j*stride
            src=y[oz:oz+2*stride+1,ox:ox+2*stride+1].astype(float)
            truth=np.r_[src.ravel(),((src[1:,:-1]+src[:-1,1:])*.5).ravel()]
            inds,we=stencil(stride,block_mask(i,j,n,mask) if method=='indexed' else 0)
            err=np.abs(truth-(data[j:j+3,i:i+3].ravel()[inds]*we).sum(axis=0))
            worst=max(worst,float(err.max()))
    return worst


def main(args):
    y=read_source(args.source)
    p=Package((args.folder/'QINDEX.BIN').read_bytes(),(args.folder/'QGEOM.BIN').read_bytes())
    # All legally coarsenable sides, including those outside the steep test patch.
    count=0;worst=0.;maxShift=0.
    for (x,z,w,d),grid in zip(p.rect,p.grids):
        possible=(1 if (x//w)%2==0 else 2)|(4 if (z//w)%2==0 else 8)
        world=(1 if x==0 else 0)|(2 if x+w==512 else 0)|(4 if z==0 else 0)|(8 if z+w==512 else 0)
        for side,edge in enumerate((grid[:,0],grid[:,-1],grid[0,:],grid[-1,:])):
            if not (possible & ~world & (1<<side)):continue
            exact=(edge[:-2:2].astype(float)+edge[2::2])*.5
            rounded=exact.astype('<f4').astype(float)
            worst=max(worst,float(np.max(abs(exact-rounded))));count+=len(rounded)
            maxShift=max(maxShift,float(np.max(abs(rounded-edge[1::2]))))
    region=next(i for i,(x,z,w,d) in enumerate(p.rect) if d==2 and x<=244<x+w and z<=158<z+w)
    nodes=[region,*range(4*region+1,4*region+5)]
    rows=[]
    for i in nodes:
        for m in range(16):
            rows.append(dict(id=i,mask=m,indexedExactMaxM=evaluate(y,p.rect[i],p.grids[i],m,'indexed'),
                             snapExactMaxM=evaluate(y,p.rect[i],p.grids[i],m,'snap')))
    result=dict(n=p.n,steepRegionNode=region,cases=rows,allLegalFineOddSamples=count,
                snapMaxDistanceFromAnalyticCoarseSegmentM=worst,snapGreatestHeightDisplacementM=maxShift,
                snapSurfaceTriangles=2*p.n*p.n,snapStripRecords=len(topology(p.n,0)[1]),
                note='FP32 snap leaves T vertices on the coarse segment and retains all same-resolution topology. Indexed variants have identical endpoint bits and no T vertices. No GS seam equivalence asserted for snap.')
    (args.folder/'snap-control.json').write_text(json.dumps(result,indent=2)+'\n');print(count,worst,maxShift,flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('folder',type=Path);a.add_argument('source',type=Path)
    main(a.parse_args())

