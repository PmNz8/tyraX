"""Replay page ownership and true publication refusal order from each reported cut."""
from base8 import *
from metrics7 import audit,loadz,savez,bank,deps,origin,Counter,PHASE
import detail7
def population(arm,name):
    folder=R/arm/name
    report=audit(Path(os.environ['H2SRC']),arm,name)
    m,_,rows=read(folder)
    g=rows[m['prepare']:]
    distance=sum(r['moved']for r in g)
    speed=76 if name=='blind' else int(name.split('-')[0][5:]) if name.startswith('speed')else None
    if speed:
        trajectory=0.
        end=[21371.5+96,17252.25]if name=='blind'else [19449.5,13324.25+96]
        worst=0.
        for r in g:
            t=max(0.,min(math.pi,(trajectory-320)/48))
            f=min(320.,trajectory)+48*math.sin(t)-max(0.,trajectory-320-48*math.pi)
            l=48*(1-math.cos(t))
            x,z=(21371.5+l,17252.25+f)if name=='blind'else(19449.5+f,13324.25+l)
            altitude=10+24*min(1.,max(0.,min(trajectory-160,length-trajectory-160)/80))
            worst=max(worst,abs(x-r['x']),abs(z-r['z']),abs(altitude-r['h']))
            assert abs(speed-math.hypot(r['vx'],r['vz']))<1e-8
            if r['moved']:trajectory=min(length,trajectory+speed*r['dt'])
        report.update(speed=speed,arcDistance=trajectory,pathError=worst,
            reached=bool(g[-1]['moved'] and math.dist(end,[g[-1]['nx'],g[-1]['nz']])<1e-6 and abs(trajectory-length)<1e-7),
            limit=runner.CASES[name.split('-')[0]][3],last=[g[-1]['nx'],g[-1]['nz']])
        assert worst<1e-6
    def totals(items):
        reads={r['start']for r in items if r['start']!=NONE}
        installed={r['done']for r in items if r['done']!=NONE}
        vals=dict(commands=sum(r['start']!=NONE for r in items),uniqueRequested=len(reads),uniqueInstalled=len(installed),
          bytes=sum(r['bytes'] for r in items),installs=sum(r['done']!=NONE for r in items),
          evictions=sum(r['evicted']!=NONE for r in items),cancellations=sum(r['cancel']for r in items),
          stale=sum(r['late']for r in items),invalid=sum(r['invalid']for r in items),blocked=sum(r['blocked']for r in items))
        return dict(counts=vals,perKm={k:v*1000/distance for k,v in vals.items()} if distance else None)
    report.update(inclusive=totals(rows),movement=totals(g),prepare=totals(rows[:m['prepare']]),
      frames=len(g),asked=sum(r['asked']for r in g),accepted=distance,
      cells=sorted(set((int(r['x'])//128,int(r['z'])//128) for r in g)),
      holds=[[r['i'],r['reason'],r['asked'],r['dt']*1000] for r in g if r['asked']and r['reason']],
      peakSlots=max(r['resident']for r in rows),pending=rows[-1]['busy']!=NONE)
    return report
def refusals(rows,variant):
    live={};decisions={};totals=Counter()
    for r in rows:
        if r['done']!=NONE:live[r['slot']]=r['done']
        if 'active' not in r:continue
        pages=set(live.values());i=r['i']
        if i<0:i=int(i)
        active=r['active'].tolist();retained=len(active)-r['new']
        previous=dict(active[:retained]);gain=[]
        budget=4 if variant&32 and r['vx']**2+r['vz']**2>=400 else 12
        plan=r['plan'][:,0].tolist()
        failed={}
        for node in plan:
            if node in previous:continue
            if bank(node)not in pages:reason='page'
            elif len(previous)>=192:reason='capacity'
            elif len(gain)>=budget:reason='work'
            else:
                missing=[k for k in deps(node) if k not in previous]
                if not missing:
                    previous[node]=1;gain.append(node);continue
                reason='support'
            failed[node]=[reason,[k for k in deps(node) if k not in previous]]
            totals[reason]+=1
        assert gain==[k for k,q in active[retained:]],(i,gain,active[retained:])
        decisions[i]=failed
    return decisions,dict(totals)
def traces(arm,name):
    m,_,rows=read(R/arm/name)
    stats=population(arm,name)
    if m['route']!=5:
        decisions,total=refusals(rows,summary(R/arm/name)['variant'])
        stats['denials']=total
        if name.split('-')[-1] not in ('2','3'):
            savez(R/'denials'/arm/(name+'.json.gz'),decisions)
    save(R/'audit'/arm/(name+'.json'),stats)
    return stats
def retries(arm,name):
    # A completion can clear the waiting map and immediately reissue the
    # same key in service(). Keep original demand and retry eligibility apart.
    path=R/'events'/arm/(name+'.json.gz')
    stream=loadz(path);events=stream['requests']
    if not any('queued'not in x for x in events):return
    m,_,rows=read(R/arm/name)
    if m['route']==5:return
    for j,x in enumerate(events):
        if 'queued'in x:continue
        last=events[j-1];i=x['start'];k=i+m['prepare']
        assert j and last['page']==x['page'] and last['poll']==i and last['state'] in ('stale','failed','blocked')
        assert x['page'] in rows[k]['want']
        while k and x['page'] in rows[k-1]['want']:k-=1
        r=rows[k]
        x.update(queued=r['i'],queueMs=origin(r)+(r['control']+r['choose'])/MS,
                 retryOf=j-1,retryEligibleMs=last['pollMs'])
    savez(path,stream)
def groups(arm):
    for f in sorted((R/arm).glob('*/summary.json')):
        name=f.parent.name
        if name.startswith('gs') or not summary(f.parent)['capacity']:continue
        dst=R/'audit'/arm/(name+'.json')
        if not dst.exists():traces(arm,name)
def details(arm):
    for f in sorted((R/'quality'/arm).glob('*.json.gz')):
        name=f.name[:-8]
        if not (R/'audit'/arm/(name+'.json')).exists():continue
        dst=R/'detail'/arm/f.name
        if dst.exists():continue
        retries(arm,name)
        detail=detail7.detail(arm,name)
        savez(dst,detail)
        print(arm,name,len(detail['deadlines']),flush=True)
if __name__=='__main__':
    for arm in sys.argv[1:]:
        groups(arm);details(arm)
