"""Read the uncut guest chronology. Never move a request to the first successful frame."""
from lab11 import *
from metrics7 import loadz,origin
from detail8 import ok
from audit10 import digest
from itertools import groupby
def check_latch(r):
    # Reconstruct the gate from the actual published keys without the EE hash buckets.
    cut=dict(r['active'].tolist())
    local=[]
    for key in r['plan'][:,0].tolist():
        side=4<<(key>>24)
        dx=max(0,abs(side*(((key>>12)&4095)+.5)-r['px'])-.5*side)
        dz=max(0,abs(side*((key&4095)+.5)-r['pz'])-.5*side)
        if dx*dx+dz*dz<=192**2:local.append(cut.get(key,0))
    enough=len(cut)*20>=r['count']*19
    assert (not r['screen']&1)==bool(local and min(local)==16 and r['screen']&2 and enough),r['i']
    if r['screen']&2:
        assert math.isfinite(r['ground'])and math.isfinite(r['nextGround'])
        assert max(abs(r['ground']-r['actualHeight']),abs(r['nextGround']-r['nextVisible']))<=.25
    return len(local),local.count(16)
def holds(rows):
    out=[]
    for (cause,stage),group in groupby(rows,lambda r:(r['reason'] if r['asked']else 0,bool(r['screen']&4))):
        g=list(group)
        if cause:
            assert all(not x['moved']for x in g)
            out.append(dict(first=g[0]['i'],last=g[-1]['i'],cause=cause,preparation=stage,
                    requests=len(g),dtMs=sum(x['dt']*1000 for x in g),flipMs=sum(x['interval']/MS for x in g),
                    asked=sum(x['asked']for x in g)))
    return out
def window(rows,fromMain,initial,cap):
    start=0 if initial else fromMain[rows[0]['k']]-rows[0]['whole']/MS
    shown=[r for r in rows if not r['screen']&1]
    def event(r):
        if r is None:return None
        clock=fromMain[r['k']]
        return dict(i=r['i'],k=r['k'],atMs=clock-start,mainMs=clock,eye=r['eye'],surface=r['actualHeight'],
                  source=r['ground']if math.isfinite(r['ground'])else None,actor=r['actorY'],npages=r['resident'],
                  local=r.get('local'),objects=r['submitted'],progress=r['screen']>>8)
    def first(test,rr=rows):return event(next((r for r in rr if test(r)),None))
    def stable(test,rr=rows):
        last=max((i for i,r in enumerate(rr)if not test(r)),default=-1)
        return event(rr[last+1])if last+1<len(rr)else None
    def changes(rr,key):
        samples=[(abs(b[key]-a[key]),b['i'])for a,b in zip(rr,rr[1:]) if b['k']==a['k']+1]
        return dict(peak=max(samples,default=(0,None)),travel=sum(z for z,_ in samples),
               span=max(r[key]for r in rr)-min(r[key]for r in rr))if rr else None
    def rates(rr):
        return dict(n=len(rr),geometric=sum(r['geom']for r in rr),fullPhase=sum(r['phaseOK']for r in rr),
            maxEye=changes(rr,'eye'),maxSurface=changes(rr,'actualHeight'),maxRoot=changes(rr,'actorY'))
    cover=[r for r in rows if r['screen']&1]
    assert not cover or rows[:len(cover)]==cover
    same=[r for r in rows if r['px']==rows[0]['px']and r['pz']==rows[0]['pz']]
    result=dict(requestMs=start,first=event(rows[0]),firstWorld=event(shown[0])if shown else None,
        firstHeight=first(lambda r:math.isfinite(r['ground'])),firstCompleteDemand=first(lambda r:not r['missing']),
        firstContact=first(lambda r:bool(r['screen']&2) if r['screen']&4 else not r['reason']),
        enabled=first(lambda r:not r['screen']&4 and not r['reason']),
        firstRequest=first(lambda r:r['asked']>0),accepted=first(lambda r:r['moved']>0),
        firstObjects=first(lambda r:r['submitted']>0,shown),firstGeometry=first(lambda r:r['geom']),
        stableGeometry=stable(lambda r:r['geom']),firstPhase=first(lambda r:r['phaseOK']),
        stablePhase=stable(lambda r:r['phaseOK']),stableUntilMove=stable(lambda r:r['phaseOK'],same),
        all=rates(rows),shown=rates(shown),visibleStationary=rates([r for r in same if not r['screen']&1]),
        stationary=rates(same),holds=holds(rows),hidden=len(cover),lateCompletions=sum(r['late']for r in rows),
        intervalToFirstMs=rows[0]['interval']/MS if initial else None)
    if cover:
        x=digest(cover,cap)
        result['preparation']=dict(service=x['stats']['service'],lost=x['lost'],interval=x['stats']['interval'],
                             elapsed=x['flipsMs'],triangles=x['work']['tri'],objects=x['work']['submitted'])
    if len(shown)>1:
        x=digest(shown,cap)
        result['world']=dict(service=x['stats']['service'],lost=x['lost'],interval=x['stats']['interval'],
                             elapsed=x['flipsMs'],triangles=x['work']['tri'],objects=x['work']['submitted'])
    return result
def analyze(arm,name):
    folder=R/arm/name
    m,_,rows=read(folder)
    data=loadz(R/'quality'/arm/(name+'.json.gz'))
    assert len(rows)==len(data)
    clocks=[];clock=rows[0]['firstFlip']/MS
    pending=bool(load(R/arm/'build.json').get('entry',0))
    for k,(r,a) in enumerate(zip(rows,data)):
        assert a['i']==r['i']
        r['geom']=ok(a['obs'][0],'geometric');r['phaseOK']=ok(a['obs'][0],'credit')
        if k:clock+=r['interval']/MS
        clocks.append(clock)
        if r['jump'] and load(R/arm/'build.json').get('entry',0):pending=True
        assert bool(r['screen']&4)==pending
        if pending:
            r['local']=check_latch(r)
            assert not r['moved']
            pending=bool(r['screen']&1)
            if not pending:assert r['screen']&2 and r['geom'],(arm,name,r['i'])
        if r['late']:assert r['done']==NONE
    cuts=[0]+[r['k']for r in rows if r['jump']]+[len(rows)]
    out=[window(rows[a:b],clocks,not a,load(R/arm/'build.json')['objects']) for a,b in zip(cuts,cuts[1:])]
    if m['route']==21 and arm=='live':
        assert len(out)==4 and out[2]['firstWorld'] is None and out[2]['accepted'] is None
        assert out[-1]['lateCompletions']==1 and out[-1]['accepted']
        assert all(r['px']==21371.5 and r['pz']==17252.25 for r in rows[cuts[-2]:]if r['screen']&4)
    print(arm,name,[(x['firstWorld']['i'] if x['firstWorld']else None,x['shown']['geometric'],x['shown']['n']) for x in out],flush=True)
    save(R/'entry'/arm/(name+'.json'),dict(source=sha(folder/'H6.bin.gz'),windows=out))
if __name__=='__main__':
    for group in sys.argv[1:]:
        arm,*names=group.split(':')
        for name in names:analyze(arm,name)
