"""Count depth-tested instance colours. Match by immutable site ID, never by draw slot."""
from lab11 import *
from anchors11 import sites,heights
from support10 import selected,sample,q
from collections import defaultdict
from statistics import mean
P=Path(os.environ['H9_MEDIA'])
def inspect(arm,name):
    pos=sites(P)[:,:2];h=heights(P,False)
    src=W/'runs'/arm/name/'elf/H6.gs'
    m,_,rows=read(R/arm/name)
    stride=int(name.rsplit('_',1)[-1])
    movie=np.memmap(src,'u1','r').reshape(-1,448,448,4)
    part=rows[0 if stride>1000 else m['prepare']::stride%1000]
    assert len(movie)==len(part)
    sim=q.host(SRC,HOST);log=defaultdict(list);records=[]
    for r,img in zip(part,movie):
        keys=selected(r,pos,16).tolist()
        assert len(keys)==r['submitted']
        pixels=img[:,:,1][(img[:,:,0]==0)&(img[:,:,2]==255)]
        pure=pixels[(pixels>=8)&((pixels.astype('i2')-8)%7==0)]
        values,n=np.unique(pure,return_counts=True)
        assert all(8<=v<8+7*len(keys)for v in values.tolist())
        ids={keys[(v-8)//7]:c for v,c in zip(values.tolist(),n.tolist())}
        if r['screen']&1:assert not ids
        if ids:
            q.rebuild(sim,r,None)
            actual=sample(sim.draw,*pos[list(ids)].T)
            for (key,count),g in zip(ids.items(),actual):
                y=float(h[key])if arm=='colours'else float(np.float32(g))
                log[key].append((r['i'],count,y,float(g),math.hypot(pos[key,0]-r['x'],pos[key,1]-r['z'])))
        records.append(dict(step=r['i'],pixels=ids,hidden=bool(r['screen']&1)))
    stats={}
    for site,events in log.items():
        first=events[0]
        d=[abs(b[2]-a[2])for a,b in zip(events,events[1:])if b[0]-a[0]==stride%1000]
        gaps=[abs(b[2]-a[2])for a,b in zip(events,events[1:])if b[0]-a[0]>stride%1000]
        stats[site]=dict(first=first[0],last=events[-1][0],distance=first[4],
            firstFour=next((x[0]for x in events if x[1]>=4),None),peakPixels=max(x[1]for x in events),
            span=max(x[2]for x in events)-min(x[2]for x in events),adjacent=max(d,default=0),
            travel=sum(d)+sum(gaps),returnPeak=max(gaps,default=0),returns=len(gaps),
            cutMax=max(abs(x[2]-x[3])for x in events))
    assert stats
    if arm=='colours':assert all(not x['span']for x in stats.values())
    return dict(raw=sha(src),n=len(records),stride=stride%1000,sites=stats,frames=records,
        meanVisible=mean(len(x['pixels'])for x in records),meanPixels=mean(sum(x['pixels'].values())for x in records))
if __name__=='__main__':
    data={}
    for name in ['blind_10_1_3_1002','speed40_10_1_3_4','start_10_1_3_1']:
        a,b=[inspect(arm,name)for arm in ('oldids','colours')]
        one=a['sites'];two=b['sites'];delta={i:two[i]['first']-one[i]['first']for i in two.keys()&one.keys()}
        equal=sum(c['pixels']==d['pixels']for c,d in zip(a['frames'],b['frames']))
        later={i:dt for i,dt in delta.items()if dt>0}
        data[name]=dict(control=a,selected=b,equalPixels=equal,firstDelta=delta,
            lost=sorted(one.keys()-two.keys()),added=sorted(two.keys()-one.keys()),delayed=later)
        print(name,len(one),len(two),'later',later,'site 143',one.get(143),two.get(143),flush=True)
        save(R/'pixels.json',data)
