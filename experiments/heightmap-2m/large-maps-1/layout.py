"""Topology and service model. This module has no access to the master."""
from pathlib import Path
from collections import Counter
import json,heapq,math
from pages import stride
HOME=Path(__file__).resolve().parent
CFG=json.loads((HOME/'contract.json').read_text())
DIR=[(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)]
STEP=50050  # thirds of a microsecond
def align(n,a=64):return (n+a-1)//a*a

def budget(radius,tris,limit,p,slots):
    # Square bounds allow any motion relative to the 1024 m root lattice.
    roots=(2*radius//1024+1)**2
    cap=(tris-32*roots)//112
    leaves=roots+3*cap
    stitches=4*cap
    records=46*leaves+50*min(leaves,stitches)+12*stitches
    geom=align(32*records)*2+align(128*leaves)*2+align(384*cap)*2
    # Stage 4 circuit-1, logical peak 473280, bank peak 1048480 including the pointer array.
    parts=dict(renderer=1710638,geometry=max(1521760,geom),coarse=align(129*129*4),
        codeStack=65536,constants=4096,cut=align((roots+4*cap+16)*48),
        queues=align((cap*2+8)*64),staging=max(slots,1)*align(stride(p)+4094),
        retired=2*cap*384)
    fixed=sum(parts.values())
    cost=stride(p)+64
    pages=min(256,max(0,(limit-fixed)//cost))
    return dict(parts=parts,fixed=fixed,slot=cost,pages=pages,cap=cap,roots=roots,
        maxRecords=records,full=fixed+pages*cost,valid=pages>=4)
def page(k,p):
    l,i,j=k
    return (l,i//(p//8),j//(p//8))
def within(k,domain):
    l,i,j=k;x,z,n=domain
    s=16<<l
    return x<=i*s<x+n and z<=j*s<z+n
def support(k,domain):
    l,i,j=k
    if l==6:return ()
    x,z=i//2,j//2
    return tuple(a for a in ((l+1,x,z),(l+1,x+(1 if i&1 else -1),z),(l+1,x,z+(1 if j&1 else -1))) if within(a,domain))
def root_box(x,z,r,dom):
    u,v,n=dom
    return [(6,i,j) for i in range(max(u//1024,(x-r)//1024),min((u+n)//1024,(x+r)//1024+1))
                    for j in range(max(v//1024,(z-r)//1024),min((v+n)//1024,(z+r)//1024+1))]
def plan(x,z,agl,heading,r,domain,cap,square=False,axis=False):
    """Fixed-point best first, with parent and face closure before accepting a split."""
    roots=root_box(x,z,r,domain)
    heap=[];ordered={};tested=0;edges=0
    vx,vz=DIR[heading]
    def push(k):
        nonlocal tested
        l,i,j=k;w=16<<l
        dx=i*w+w//2-x;dz=j*w+w//2-z
        tested+=1
        if max(0,abs(dx)-w//2)**2+max(0,abs(dz)-w//2)**2>r*r:return
        if square:dist=max(abs(dx),abs(dz))**2
        else:
            dot=vx*dx+vz*dz
            cross=abs(vx*dz-vz*dx)
            bias=(1 if abs(dot)>=cross else 4) if axis else (1 if dot>=cross else 3 if dot>0 else 6)
            dist=(dx*dx+dz*dz)*bias
        score=((dist+agl*agl//4+1)<<12)//(w*w)
        heapq.heappush(heap,(score,k))
    def accept(k):
        nonlocal edges
        if k in ordered or len(ordered)>=cap:return
        for parent in support(k,domain):
            edges+=1
            accept(parent)
        if len(ordered)>=cap:return
        ordered[k]=len(ordered)
        l,i,j=k
        if l:
            for a in (2*i,2*i+1):
                for b in (2*j,2*j+1):push((l-1,a,b))
    for k in roots:push(k)
    while heap and len(ordered)<cap:
        _,k=heapq.heappop(heap)
        accept(k)
    return list(ordered),tested,edges
def advance(state,wanted,available,domain,p,cap,stats):
    need=set(wanted);locked=set()
    for k in state:
        deps=support(k,domain)
        stats['dependencyTests']+=len(deps)
        locked.update(deps)
    nextstate={}
    for k,f in state.items():
        phase=min(8,f+1) if k in need or k in locked else f-1
        if phase:nextstate[k]=phase
        else:stats['retirements']+=1
    count=0
    for k in wanted:
        if len(nextstate)>=cap or count>=CFG['preparePerUpdate']:break
        if k in state:continue
        stats['lookups']+=1
        if page(k,p) not in available:continue
        parents=support(k,domain)
        stats['dependencyTests']+=len(parents)
        if all(state.get(a)==8 for a in parents):
            nextstate[k]=1
            count+=1
    stats['prepared']=count
    stats['pendingSurface']=len(need-nextstate.keys())
    stats['published']=sum(f==8 and state.get(k)!=8 for k,f in nextstate.items())
    stats['active']=len(nextstate)
    stats['transition']=sum(f<8 for f in nextstate.values())
    stats['fullNative']=sum(k[0]==0 and f==8 for k,f in nextstate.items())
    assert len(nextstate)<=cap
    return nextstate
def leaves(state,roots,dom):
    """Each emitted tile has a unique covering parent. Count one extra triangle per stitched cell."""
    tiles=[]
    def walk(k):
        if k not in state:
            tiles.append(k);return
        l,i,j=k
        for x in (2*i,2*i+1):
            for z in (2*j,2*j+1):walk((l-1,x,z))
    for root in roots:walk(root)
    return tiles
def geometry(state,roots,dom,stats):
    # Count against the split interfaces, not every edge of the whole world.
    tiles=leaves(state,roots,dom)
    visible=set(tiles)
    interfaces=Counter()
    for l,i,j in state:
        for a,b in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
            if (l,a,b) in visible:interfaces[l,a,b]+=1
    n=len(tiles);s=len(interfaces);extra=sum(interfaces.values())*4
    stats.update(patches=n,triangles=32*n+extra,records=(n-s)*46+s*96+3*extra,
       degenerates=(n-s)*12,packets=n+s,edgeTriangles=extra,edgeTests=4*len(state))
    return tiles
