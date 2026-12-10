"""Audit DVD outcomes and relate node lifetimes to independent camera events."""
from quality7 import *
from audit6 import payload
from collections import Counter
import math
def foot(x,z):return key(0,min(255,max(0,int(x)//128)),min(255,max(0,int(z)//128)))
def deps(node):
    e,x,z=q.triple(node)
    if e==8:return []
    i=x//2;j=z//2;n=32768>>(e+3)
    return [key(e+1,a,b) for a,b in [(i,j),(i+1 if x&1 else i-1,j),(i,j+1 if z&1 else j-1)] if 0<=a<n and 0<=b<n]
def origin(r):return r['ms']-r['whole']/MS
def loadz(p):return json.loads(gzip.decompress(p.read_bytes()))
def savez(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(gzip.compress(json.dumps(data,separators=(',',':'),default=lambda x:x.item()).encode(),mtime=0))
def clocks(rows):
    # Recover the Count epoch modulo 2^32 from the measured I/O brackets.
    # Intersection gives a deterministic error interval even after wrap.
    t=0;lo=-1<<50;hi=1<<50;center=None
    for r in rows:
        t+=r['step'];r['clock']=t
        for k in ('observed','installed','submitted'):
            if not r[k]:continue
            u=r[k]-t-r['control']-r['choose']
            if center is None:center=u
            u-=round((u-center)/(1<<32))*(1<<32)
            lo=max(lo,u-r['io']);hi=min(hi,u)
    assert lo<=hi,(lo,hi)
    return (hi+lo)//2,(hi-lo)/MS
def audit(src,arm,case):
    folder=R/arm/case;m,t,rows=read(folder)
    epoch,error=clocks(rows)
    def clock(r,k):return origin(r)+((r[k]-epoch-r['clock'])&NONE)/MS
    records=[];pending=None;slots=[NONE]*51;gen=[0]*51;live={};pin={};waiting={};dropped=[]
    prev=None;maxGap=0;minClear=1e6;prior={};full=0;total=0
    complete=m['route']!=5
    for r in rows:
        i=r['i'];k=r['k'];pos=(r['x'],r['z'])
        if prev is not None and not r['jump']:assert prev==pos
        assert r['reason']&~63==0 and 0<=r['new']<=12 and r['cap']>=r['tri']
        if not r['reason']:
            g=max(abs(r['visible']-r['ground']),abs(r['nextGround']-r['nextVisible']))
            c=min(r['eye']-r['visible'],r['nextGround']+r['h']-r['nextVisible'])
            assert math.isfinite(g) and g<=.25 and c>=.1 and r['asked']==r['moved']
            maxGap=max(maxGap,g);minClear=min(minClear,c);prev=(r['nx'],r['nz'])
        else:
            assert r['moved']==0;prev=pos
        if 'want' in r:
            demand=set(r['want'].tolist());assert len(demand)==r['queued']
            assert {bank(a)for a in r['plan'][:,0].tolist()}<=demand
            assert foot(*pos)in demand
            for page in waiting.keys()-demand:
                item=waiting.pop(page);item.update(end=i);dropped.append(item)
            for page in demand-live.keys():
                waiting.setdefault(page,dict(page=page,queued=i,queueMs=origin(r)+(r['control']+r['choose'])/MS))
        elif waiting:waiting.clear()
        if r['cancel']:
            assert pending and not pending.get('cancelled')
            pending.update(cancelled=True,cancel=i)
        if r['observed']:
            assert pending
            pending.update(poll=i,pollMs=clock(r,'observed'))
            if r['late'] or r['invalid'] or r['done']==NONE:
                if r['late']:assert pending['cancelled']
                pending.update(state='stale' if r['late'] else 'failed' if r['invalid'] else 'blocked')
                waiting.pop(pending['page'],None);pending=None
        if r['done']!=NONE:
            a,page=r['slot'],r['done']
            assert pending and pending['page']==page and pending['start']<i and not pending.get('cancelled')
            assert page not in live and 0<=a<51 and slots[a]==r['evicted'] and gen[a]+1==r['generation']
            assert pin.get(slots[a],-1)<=k and payload(src,page)==r['hash']
            if slots[a]!=NONE:live.pop(slots[a])['retired']=i
            pending.update(state='installed',installed=i,installMs=clock(r,'installed'),slot=a,generation=r['generation'])
            slots[a]=page;gen[a]+=1;live[page]=pending;waiting.pop(page,None);pending=None
        if r['start']!=NONE:
            page=r['start'];assert not pending and page not in live
            pending=dict(page=page,start=i,submitMs=clock(r,'submitted'),state='pending',bytes=r['bytes'])
            if page in waiting:pending.update(waiting[page])
            records.append(pending)
        assert r['resident']==len(live) and (pending['page'] if pending else NONE)==r['busy']
        collision={foot(*pos),foot(r['nx'],r['nz'])}
        if r['boost']:
            collision.update(foot(r['x']+a*r['vx'],r['z']+a*r['vz']) for a in [.1,.2])
        for page in collision&live.keys():live[page].setdefault('collision',i)
        if 'active' not in r:
            prior=None;continue
        full+=1
        assert len(demand-live.keys())==r['missing']
        active=dict(r['active'].tolist());plan=set(r['plan'][:,0].tolist())
        assert len(active)==r['n'] and len(plan)==r['count']
        if prior is not None:assert len(active.keys()-prior.keys())==r['new']
        for node,phase in active.items():
            total+=1;page=bank(node)
            assert page in live and 1<=phase<=16 and all(phase<=active.get(x,0) for x in deps(node))
            pin[page]=k+4
            live[page].setdefault('mesh',i)
            if prior is None:continue
            if node not in prior:assert phase==1
            else:
                step=2 if node>>24<=6 else 1
                assert phase<=prior[node]+step+int(r['boost'] and step==2)
        prior=active
    counts=Counter(r['state']for r in records)
    for x in records:
        if x['state']=='installed':
            for field in ('mesh','collision','retired'):x.setdefault(field,None)
    report=dict(counts=dict(counts),pages=len({r['page'] for r in records if r['state']=='installed'}),
        noUse=sum(r['state']=='installed'and r['mesh'] is None and r['collision'] is None for r in records),
        cancelled=sum(r.get('cancelled',False) for r in records),abandoned=len(dropped),waiting=len(waiting),
        maxGap=maxGap,minClear=minClear,checkedCuts=full,phases=total,epochWidthMs=error,completeDemand=complete)
    savez(R/'events'/arm/(case+'.json.gz'),dict(report=report,requests=records,waiting=list(waiting.values()),dropped=dropped))
    print(arm,case,counts,'unused',report['noUse'],'cuts',full,'error window',round(error,4),flush=True)
    return report
if __name__=='__main__':
    for case in sys.argv[3:]:audit(Path(sys.argv[1]),sys.argv[2],case)
