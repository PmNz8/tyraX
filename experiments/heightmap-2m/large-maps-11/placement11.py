"""Independent site selection, height, footprint and revisit evidence."""
from lab11 import *
from anchors11 import sites,heights
from support10 import q,sample,selected,low
from metrics7 import savez
import hashlib
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
P=Path(os.environ['H9_MEDIA'])
def footprints(bank):
    f=P/'scene.bin'
    cuts=np.fromfile(f,'<u4',6,offset=12)
    model=np.fromfile(f,'<f4',720*5,offset=869160-720*20).reshape(-1,5)
    pts=[];counts=[];tri=[]
    for x,z,c,s,scale,kind in bank:
        l,r=cuts[int(kind):int(kind)+2]
        tri.append(int(r-l)//3)
        v=model[l:r,:3].reshape(-1,3,3)
        a,b=v.reshape(-1,3),np.roll(v,-1,axis=1).reshape(-1,3)
        edges=(a[:,1]==0)&(b[:,1]==0)
        p=np.unique(np.vstack([a[a[:,1]==0],(a[edges]+b[edges])*.5]),axis=0)
        assert len(p)>=4
        # The guest works in FP32 relative to the centre of the world.
        xx=x-16384+p[:,0]*c-p[:,2]*s
        zz=z-16384+p[:,2]*c+p[:,0]*s
        pts.append(np.column_stack([xx,zz]).astype('f8')+16384)
        counts.append(len(p))
    return tri,pts,counts
def stats(events):
    if not events:return dict(n=0)
    bysite=defaultdict(list);cross=[];motion=[];land=[];gap=[];seen={}
    for e in events:
        k,i,j,y,g,dist,bottom,sink=e
        if j in seen:
            prev=seen[j];d=abs(y-prev[3])
            if prev[0]+1==k:
                motion.append((d,i,j));land.append((abs(g-prev[4]),i,j))
            elif prev[0]+1<k:cross.append((d,i,j,prev[1]))
        seen[j]=e
        bysite[j].append(e)
        if bottom is not None:gap.append((bottom,i,j))
    summaries=[]
    for j,seq in bysite.items():
        y=[v[3]for v in seq]
        summaries.append(dict(id=j,first=seq[0][1],last=seq[-1][1],n=len(seq),minDistance=min(x[5]for x in seq),
              net=y[-1]-y[0],span=max(y)-min(y),travel=sum(abs(b-a)for a,b in zip(y,y[1:])),
              maxError=max(abs(r[3]-r[4])for r in seq)))
    def diff(a):
        return dict(n=len(a),peak=max(a,default=None),over10cm=sum(x[0]>.1 for x in a))
    err=[(abs(r[3]-r[4]),r[1],r[2],r[5])for r in events]
    return dict(n=len(events),sites=len(summaries),perSite=summaries,adjacent=diff(motion),surface=diff(land),
        returnsOrGaps=diff(cross),span=max(x['span']for x in summaries),travel=max(x['travel']for x in summaries),
        net=max(abs(x['net'])for x in summaries),above=max(r[3]-r[4]for r in events),
        below=max(r[4]-r[3]for r in events),maxError=max(err),
        closeError=max((v for v in err if v[3]<=60),default=None),
        over25cm=sum(x[0]>.25 for x in err),bottomWorst=max(gap,default=None),
        exposed=sum(x[0]>.0001 for x in gap),deepest=max((r[7]for r in events if r[7]is not None),default=None))
def check(job):
    arm,name=job;folder=R/arm/name
    dst=R/'placement'/arm/(name+'.json')
    if dst.exists():
        assert load(dst)['source']==sha(folder/'H6.bin.gz')
        return
    m,_,rows=read(folder)
    meta=load(R/arm/'build.json');fixed=bool(meta.get('entry',0));cap=meta['objects']
    bank=sites(P,cap>16);pos=bank[:,:2]
    true=heights(P,cap>16)
    if fixed:assert hashlib.sha256(true.tobytes()).hexdigest()==meta['anchors']
    tri,feet,counts=footprints(bank)
    sim=q.host(SRC,HOST)
    previous={};on=set();off=set();seen=set();events=[];hidden=[];first={};firstCut={}
    changes=[];returns=0;driftMismatch=[];badSelection=[];selectedFrames=0
    detailed=0;feetN=0;floorHits=0;last=0;reentry=[]
    for r in rows:
        k,i=r['k'],r['i']
        if not r['parts']&2:continue
        indices=selected(r,pos,cap).tolist()
        if len(indices)!=r['submitted'] or sum(tri[j]for j in indices)!=r['decor']:
            badSelection.append(i)
        selectedFrames+=1
        for j in indices:firstCut.setdefault(j,i)
        visible=set() if r['screen']&1 else set(indices)
        for j in visible:
            first.setdefault(j,i)
            if j in off:
                returns+=1
                reentry.append((i,j))
        off.update(on-visible);off-=visible
        seen|=visible;on=visible
        if 'active'not in r:continue
        detailed+=1
        if not indices:
            previous={};last=k;continue
        q.rebuild(sim,r,None)
        xy=np.vstack([pos[indices],*[feet[j]for j in indices]])
        y=sample(sim.draw,*xy.T)
        h=y[:len(indices)];o=len(indices)
        bysite={};d=0.;peak=0.
        for j,g in zip(indices,h):
            g=float(g);a=float(true[j])if fixed else float(np.float32(g))
            bysite[j]=a
            if last==k-1 and j in previous:d=max(d,abs(previous[j]-a))
            u=y[o:o+counts[j]];o+=counts[j]
            lower=float(np.float32(a)-np.float32(3.8))
            bottom=lower-float(u.min())
            peak=max(peak,bottom)
            if j in visible:
                feetN+=len(u);floorHits+=int(np.sum(lower-u>.0001))
            distance=math.hypot(float(pos[j,0])-r['x'],float(pos[j,1])-r['z'])
            dest=events if j in visible else hidden
            dest.append((k,i,j,a,g,distance,bottom,float(u.max())-a))
        previous=bysite;last=k
        if m['check']and abs(d-r['drift'])>.0001:driftMismatch.append([i,d,r['drift']])
        if m['check'] and not r['screen']&1 and r['baseError']>.0001:changes.append((i,r['baseError']))
    result=dict(source=sha(folder/'H6.bin.gz'),fixed=fixed,frames=selectedFrames,withCut=detailed,
        firstSelected=firstCut,firstExposed=first,selectionErrors=badSelection,reentries=returns,
        reentryHistory=reentry,driftMismatch=driftMismatch,guestFloorProblems=changes,footprintSamples=feetN,
        exposedPoints=floorHits,visible=stats(events),hidden=stats(hidden),
        controlled=stats([r for r in events if r[1]>=0]),visiblePreparation=stats([r for r in events if r[1]<0]))
    if m['route']in (16,21,1,23):
        windows=[0]+[r['k']for r in rows if r['jump']]+[len(rows)]
        result['windows']=[stats([e for e in events if a<=e[0]<b])for a,b in zip(windows,windows[1:])]
    if m['check'] or m['route']in (1,3,4,19,21,22):
        points=np.fromfile(P/'scene.bin','<f4',90*287*3,offset=64+524288).reshape(90,287,3).astype('f8')
        result['low']=low(arm,name,points)
    savez(R/'footprints'/arm/(name+'.json.gz'),dict(columns='k i id y cut distance bottomGap highGround',visible=events,hidden=hidden))
    save(dst,result)
    b=result['visible']
    print(arm,name,len(events),'selection',len(badSelection),'returns',returns,
        'span %.4f gap %.4f error %.4f'%(b['span'],b['bottomWorst'][0],b['maxError'][0]),'exposed',floorHits,flush=True)
    assert not driftMismatch
    if fixed:assert b['span']==b['travel']==0
if __name__=='__main__':
    jobs=[]
    for group in sys.argv[1:]:
        arm,*names=group.split(':')
        jobs.extend((arm,n) for n in names)
    with ProcessPoolExecutor(min(int(os.environ.get('H11_JOBS','4')),len(jobs)))as pool:list(pool.map(check,jobs))
