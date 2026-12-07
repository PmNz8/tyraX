"""Independent leaf-cell ownership oracle for legal cuts and bounded static selection."""
from collections import Counter
import math
import numpy as np


class Oracle:
    def __init__(self,pack):
        self.p=pack;n=pack.n
        self.bounds=np.array([r[:6] for r in pack.fields])
        self.trav=np.array([r[6:12] for r in pack.fields])
        self.err=np.array([r[12] for r in pack.fields])
        self.depth=np.array([r[3] for r in pack.rect])
        self.box=[(x//n,z//n,(x+w)//n,(z+w)//n) for x,z,w,d in pack.rect]
        from patterns import topology
        self.cost=[]
        for m in range(16):
            l,s=topology(n,m);self.cost.append((len(l)//3,len(l),len(s)))
        self.limit=512//n

    def owner(self,cut):
        owner=np.full((self.limit,self.limit),-1,dtype=np.int32)
        for i in cut:
            x,z,X,Z=self.box[i]
            window=owner[z:Z,x:X]
            if (window!=-1).any():raise ValueError('overlap')
            window[:]=i
        if (owner<0).any():raise ValueError('hole')
        return owner

    def neighbors(self,owner,i):
        x,z,X,Z=self.box[i]
        return [s for s in ((owner[z:Z,x-1] if x else ()),(owner[z:Z,X] if X<self.limit else ()),
                             (owner[z-1,x:X] if z else ()),(owner[Z,x:X] if Z<self.limit else ()))]

    def masks(self,cut):
        owner=self.owner(cut);result={}
        for i in cut:
            mask=0;d=self.p.rect[i][3]
            for s,adj in enumerate(self.neighbors(owner,i)):
                if not len(adj):continue
                depths=self.depth[adj]
                if (abs(depths-d)>1).any():raise ValueError('unbalanced edge')
                if depths[0]<d:mask|=1<<s
            result[i]=mask
        return result

    def closure(self,cut,i,owner):
        need=set()
        def add(k):
            if k in need:return
            need.add(k)
            for adj in self.neighbors(owner,k):
                for v in set(adj):
                    if self.depth[v]<self.depth[k]:add(int(v))
        add(i)
        q=cut-need
        for parent in need:q.update(range(4*parent+1,4*parent+5))
        return q

    def visibility(self,cam,keep,radius=None):
        def visible(bounds):
            v=np.ones(len(bounds),bool)
            for norm,off in zip(cam.planes,cam.offset):
                support=np.where(norm>=0,bounds[:,3:],bounds[:,:3]);v&=((support*norm).sum(axis=1)+off>=-1e-8)
            if keep is not None:
                x,z,X,Z=keep;v&=(bounds[:,3]>=x)&(bounds[:,0]<=X)&(bounds[:,5]>=z)&(bounds[:,2]<=Z)
            if radius:
                delta=np.maximum(0,np.maximum(bounds[:,[0,2]]-cam.eye[[0,2]],cam.eye[[0,2]]-bounds[:,[3,5]]))
                v&=(delta**2).sum(axis=1)<=radius**2
            return v
        v=visible(self.bounds);vt=visible(self.trav)
        distance=np.linalg.norm(np.maximum(0,np.maximum(self.trav[:,:3]-cam.eye,cam.eye-self.trav[:,3:])),axis=1)
        return v,np.where(vt,self.err*cam.focal/np.maximum(.1,distance),0)

    def plan(self,cam,keep,cap,profile='strip',threshold=2,radius=None):
        visible,scores=self.visibility(cam,keep,radius)
        surface=lambda m:self.cost[m][0]
        record=lambda m:self.cost[m][1 if profile=='list' else 2]
        allocated=lambda m:32*math.ceil(record(m)/32)*32
        if cap is None:
            cut=set()
            def visit(i):
                if scores[i]>threshold and 4*i+1<len(self.depth):
                    for ch in range(4*i+1,4*i+5):visit(ch)
                else:cut.add(i)
            visit(0)
            while True:
                owner=self.owner(cut);levels=self.depth[owner];add=set()
                for a,b,ia,ib in ((levels[:,:-1],levels[:,1:],owner[:,:-1],owner[:,1:]),
                                   (levels[:-1,:],levels[1:,:],owner[:-1,:],owner[1:,:])):
                    add.update(ia[a+1<b]);add.update(ib[b+1<a])
                if not add:break
                cut-=add
                for i in add:cut.update(range(4*i+1,4*i+5))
            masks=self.masks(cut);refused=Counter();peak_slots=len(cut);peak_bytes=sum(map(allocated,masks.values()))
        else:
            cut={0};masks={0:0};refused=Counter();peak_slots=1;peak_bytes=allocated(0)
            while True:
                owner=self.owner(cut)
                candidates=sorted((i for i in cut if 4*i+1<len(self.depth) and scores[i]>threshold),
                                  key=lambda i:(-scores[i],i))
                for i in candidates:
                    q=self.closure(cut,i,owner);next_masks=self.masks(q)
                    changed={k for k in q if k not in cut or masks[k]!=next_masks[k]}
                    # Root stays resident. Peak owns all pre-change slots plus fresh replacements.
                    old=set(cut)|{0}
                    slots=len(old)+len(changed)
                    memory=sum(allocated(masks.get(k,0)) for k in old)+sum(allocated(next_masks[k]) for k in changed)
                    if sum(surface(m) for k,m in next_masks.items() if visible[k])>cap:
                        refused['triangles']+=1;continue
                    if slots>64:
                        refused['descriptors']+=1;continue
                    if memory>3*1024**2:
                        refused['arena']+=1;continue
                    cut,masks=q,next_masks;peak_slots=max(peak_slots,slots);peak_bytes=max(peak_bytes,memory)
                    break
                else:break
        drawn={i:m for i,m in masks.items() if visible[i]}
        stats=dict(selected=len(cut),visible=len(drawn),triangles=sum(surface(m) for m in drawn.values()),
                   listRecords=sum(self.cost[m][1] for m in drawn.values()),stripRecords=sum(self.cost[m][2] for m in drawn.values()),
                   listPackages=sum(math.ceil(self.cost[m][1]/111) for m in drawn.values()),stripPackages=sum(math.ceil(self.cost[m][2]/75) for m in drawn.values()),
                   transitionPeakSlots=peak_slots,transitionPeakBytes=peak_bytes,denials=dict(refused),
                   maxProjectedPriority=float(max((scores[i] for i in drawn),default=0)))
        return masks,drawn,stats

