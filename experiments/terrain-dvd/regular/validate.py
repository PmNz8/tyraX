"""Independent QDV2 reader, boundary oracle, coverage and directed triangle tests."""
import argparse
from collections import Counter
import json
from pathlib import Path
import zlib
import numpy as np
from pack_regular import HEADER,NODE,PAGE,SECTOR,read_source,rectangles
from patterns import decode,topology,canonical


def check(ok,why):
    if not ok:raise ValueError(why)


class Package:
    def __init__(self,index,geom):
        check(len(index)>=32,'short header')
        magic,v,head,rec,count,d,page,size=HEADER.unpack_from(index)
        check((magic,v,head,rec,page)==(b'QDV2',2,32,80,PAGE),'format')
        check(d in (5,6) and count==(4**(d+1)-1)//3,'count')
        check(len(index)==32+80*count and len(geom)==size and size%SECTOR==0,'extent')
        self.n=512>>d;self.depth=d;self.rect=rectangles(self.n)
        self.fields=[];self.grids=[]
        spans=[]
        for i in range(count):
            r=NODE.unpack_from(index,32+80*i)
            id,off,sz,records,expanded,crc,ver=r[13:]
            check(id==i and off%16==0 and off<=size and sz<=size-off,'offset')
            check(sz==4*(self.n+1)**2 and records==6*self.n**2 and expanded==32*records and ver==2,'node')
            b=geom[off:off+sz];check(zlib.crc32(b)==crc,'checksum')
            patch=np.frombuffer(b,dtype='<f4').reshape(self.n+1,self.n+1)
            check(np.isfinite(patch).all(),'nonfinite')
            self.fields.append(r);self.grids.append(patch);spans.append((off,off+sz))
        end=0
        for off,limit in sorted(spans):
            check(off==(end+15)//16*16 and not any(geom[end:off]),'overlap or node padding')
            end=limit
        check((end+2047)//2048*2048==size and not any(geom[end:]),'final padding')


def boundaries(n,mask):
    listing,strip=topology(n,mask)
    tris=np.array(listing).reshape(-1,3)
    x=tris%(n+1);z=tris//(n+1)
    area=(x[:,2]-x[:,0])*(z[:,1]-z[:,0])-(x[:,1]-x[:,0])*(z[:,2]-z[:,0])
    check(np.all(area>0) and area.sum()==2*n*n,'wrong area or winding')
    e=Counter((min(a,b),max(a,b)) for t in tris for a,b in zip(t,np.roll(t,-1)))
    oriented=Counter((a,b) for t in tris for a,b in zip(t,np.roll(t,-1)))
    edges={p for p,v in e.items() if v==1}
    check(all(v in (1,2) and (v==1 or oriented[a,b]==oriented[b,a]==1) for (a,b),v in e.items()),'fold/duplicate')
    def edge(side):
        step=2 if mask & 1<<side else 1
        return [(k*(n+1)+(0 if side==0 else n) if side<2 else k+(0 if side==2 else n*(n+1))) for k in range(0,n+1,step)]
    expected={(l,r) for side in range(4) for l,r in zip(edge(side),edge(side)[1:])}
    check(edges==expected,'interior hole or wrong perimeter')
    check(list(map(tuple,tris))==decode(strip),'oriented list/strip mismatch')
    return [edge(s) for s in range(4)]


def run(folder,source):
    y=read_source(source); raw=(folder/'QINDEX.BIN').read_bytes();g=(folder/'QGEOM.BIN').read_bytes()
    p=Package(raw,g);n=p.n
    patterns=[boundaries(n,m) for m in range(16)]
    rect_ids={r:i for i,r in enumerate(p.rect)}
    sides=[(-1,0),(1,0),(0,-1),(0,1)]
    equal=mixed=corners=0; corner_values={}
    for i,((x,z,w,d),r,grid) in enumerate(zip(p.rect,p.fields,p.grids)):
        dense=y[z:z+w+1,x:x+w+1]
        check(np.array_equal(grid,dense[::w//n,::w//n]),'global sample mismatch')
        b=(x*2-512,float(grid.min()),z*2-512,(x+w)*2-512,float(grid.max()),(z+w)*2-512)
        t=(b[0],float(dense.min()),b[2],b[3],float(dense.max()),b[5])
        check(tuple(r[:6])==b and tuple(r[6:12])==t,'bounds')
        for bz in (0,1):
            for bx in (0,1):
                key=x+bx*w,z+bz*w;v=grid[bz*n,bx*n].tobytes()
                check(corner_values.setdefault(key,v)==v,'corner');corners+=1
        for side,(dx,dz) in enumerate(sides):
            X=x+dx*w;Z=z+dz*w
            if (X,Z,w,d) not in rect_ids:continue
            neighbor=rect_ids[X,Z,w,d]
            def values(j,side,mask):
                return p.grids[j].ravel()[patterns[mask][side]].view('<u4')
            if i<neighbor:
                check(np.array_equal(values(i,side,0),values(neighbor,side^1,0)),'equal seam')
                equal+=1
            if d<p.depth:
                # The two fine neighbors present the same coarse interface for all masks on their other sides.
                childpairs=((1,3),(0,2),(2,3),(0,1))
                half=np.concatenate([values(4*neighbor+1+c,side^1,1<<(side^1))[k:] for c,k in zip(childpairs[side],(0,1))])
                check(np.array_equal(half,values(i,side,0)),'mixed seam')
                mixed+=1
    # Deliberately break each part of the wire contract independently.
    def changed(data,at,value):return data[:at]+value+data[at+len(value):]
    for idx,geo in [(raw[:31],g),(changed(raw,0,b'QDV1'),g),(changed(raw,16,b'\xff'*4),g),(raw,g[:-1]),
                    (changed(raw,32+56,b'\xff'*4),g),(raw,changed(g,0,bytes([g[0]^4])))]:
        try:Package(idx,geo)
        except ValueError:continue
        raise AssertionError('malformed package accepted')
    result=dict(passed=True,n=n,nodes=len(p.rect),masks=16,equalNeighborPairs=equal,
                twoFineAgainstCoarseInterfaces=mixed,canonicalCornerChecks=corners,uniqueCorners=len(corner_values),
                stripDecoder='identical ordered oriented triangle triples including provoking vertex',
                negativeWireControls=6)
    (folder/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('source',type=Path)
    a=p.parse_args();run(a.folder,a.source)

