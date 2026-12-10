"""Reconcile actual guest costs, movement, cache turnover and visibility evidence."""
from lab9 import *
from metrics7 import PHASE,Counter,origin,loadz,savez,bank,deps
import audit7,audit8,detail7,paths8,statistics
from collections import defaultdict
def movement(folder):
    # The legacy contact auditor consumes player coordinates and the I/O
    # issue timestamp. The camera and object count remain in the raw rows.
    m,t,rows=read(folder)
    for r in rows:
        r.update(x=r['px'],z=r['pz'],visible=r['actualHeight'],eye=max(r['actualHeight']+.15,r['ground']+r['h']),
                 submitted=r['submittedAt'])
    if m['route'] in (17,18):m['route']=5
    return m,t,rows
audit7.R=audit8.R=detail7.R=paths8.R=R
audit7.read=audit8.read=movement
detail7.read=paths8.read=read
def costs(groups):
    v=[r for rows in groups for r in rows]
    if not v:return None
    limit=GAME if v[0]['parts'] else 10.
    def stat(k,lim=math.inf):
        a=distribution([r[k]/MS for r in v],lim)
        if len(groups)>1:a['streak']=max(distribution([r[k]/MS for r in g],lim)['streak'] for g in groups)
        return a
    phases=PHASE[:12]+['actorTicks','objectTicks','modelSend']
    for r in v:
        r['dispatch']=r['service']-sum(r[f] for f in phases)
        assert r['dispatch']>=0 and r['whole']==r['service']+r['end']
        assert r['actors']==568*(r['parts']&1)==568*r['animTicks']
        assert (r['parts']&1)or not r['actorTicks']
        assert (r['parts']&2)or not (r['objectTicks']or r['submitted']or r['nearby']or r['decor'])
        assert r['submitted']==min(16,r['candidates'])<=r['nearby']
        assert r['materials']==1+bool(r['actors'])+bool(r['submitted'])
        r['sumTri']=r['tri']+r['actors']+r['decor']
        r['changes']=r['materials']-1
    def series(k):
        a=[r[k]for r in v]
        return dict(min=min(a),avg=statistics.mean(a),max=max(a))
    elapsed=sum(r['interval']/MS for r in v)
    held=[r for r in v if r['reason'] and r['asked']]
    worst=sorted(v,key=lambda r:-r['service'])[:5]
    return dict(limit=limit,ready=stat('service',limit),end=stat('end'),whole=stat('whole'),cadence=stat('interval',1.5*GAME),
        lost=sum(max(0,round(r['interval']/MS/GAME)-1)for r in v),late=sum(r['service']/MS>GAME for r in v),
        components={k:stat(k)for k in phases+['dispatch']},flipsMs=elapsed,clockMs=sum(r['step']/MS for r in v),
        simulationMs=sum(r['dt']*1000 for r in v),distance=sum(r['moved']for r in v),asked=sum(r['asked']for r in v),
        effectiveMps=1000*sum(r['moved']for r in v)/elapsed,held=len(held),holdMs=sum(r['dt']*1000 for r in held),
        pressure=sum(bool(r['pressure'])for r in v),modelUpdates=sum(r['animTicks']for r in v),
        clips=dict(Counter(r['clip']for r in v if r['actors'])),propsOnScreen=sum(bool(r['submitted'])for r in v),
        placementTypes=[k for k in range(5) if any(r['kindMask']&(1<<k) for r in v)],
        work={k:series(k) for k in 'n new tri actors decor sumTri nearby candidates submitted materials changes bytesGS heap live wing cameraRaise'.split()},
        closest=min((r['nearest']for r in v if r['submitted']),default=None),farthest=max(r['farthest'] for r in v),
        worst=[{k:r[k]for k in 'i new tri submitted actors decor busy done n'.split()}|
               {k:r[k]/MS for k in phases+['dispatch','service']}for r in worst])
def mediaStats(rows):
    groups=defaultdict(list);old=set();returned=set();seen=set()
    for r in rows:
        if r['i']<0:name='prepare'
        elif not r['vx'] and not r['vz']:name='turn'+str(r['legs']-int(r['legs']>0 and r['legs']!=last))
        else:name=['out','return','revisit'][r['legs']]
        last=r['legs']
        r['reread']=int(r['start']!=NONE and r['start']in old)
        if r['reread']:returned.add(r['start'])
        if r['evicted']!=NONE:old.add(r['evicted'])
        if r['done']!=NONE:seen.add(r['done'])
        groups[name].append(r)
    def count(g):
        return dict(n=len(g),first=g[0]['i'],last=g[-1]['i'],bytes=sum(r['bytes']for r in g),
            distinct=len({r['done']for r in g}-{NONE}),reads=sum(r['start']!=NONE for r in g),
            installed=sum(r['done']!=NONE for r in g),evicted=sum(r['evicted']!=NONE for r in g),
            cancelled=sum(r['cancel']for r in g),late=sum(r['late']for r in g),bad=sum(r['invalid']for r in g),
            refused=sum(r['blocked']for r in g),reissued=sum(r['reread']for r in g),peak=max(r['resident']for r in g),
            asked=sum(r['asked']for r in g),moved=sum(r['moved']for r in g),held=sum(bool(r['reason']and r['asked'])for r in g),
            maxObjects=max(r['submitted']for r in g),anim=sum(r['animTicks']for r in g),withProps=sum(bool(r['submitted'])for r in g),
            ready=distribution([r['service']/MS for r in g],GAME if g[0]['parts']else 10))
    return dict(total=count(rows),sections={k:count(g) for k,g in groups.items()},differentReread=len(returned),
                lastPos=[rows[-1]['nx'],rows[-1]['nz']],pending=rows[-1]['busy']!=NONE)
def poses(g):
    out={};old=-1;clock=0.;error=0.;loops=Counter()
    for r in g:
        c=r['clip'];n=[30,25,15,20][c]
        if c!=old:clock=0.
        clock+=20*r['dt'];old=c
        if clock>=n:clock-=n;loops[c]+=1
        delta=abs(clock-r['sample']-r['phase']);error=max(error,min(delta,n-delta))
    for c in range(4):
        seg=[r for r in g if r['clip']==c]
        if not seg:continue
        out[c]=dict(n=len(seg),different=len(set(r['pose']for r in seg)),loops=loops[c],
            maxReach=max(r['wing'] for r in seg),maxRadius=max(r['radius']for r in seg),depth=min(r['minDepth']for r in seg),
            clearance=min(r['clearance']for r in seg),maxGroundError=max([abs(r['clearance'])for r in seg if r['h']==2]+[0]))
    return dict(maxPhaseErrorSamples=error,states=out,baseGap=max(r['baseError']for r in g))
def reduce(arm,name,force=False):
    folder=R/arm/name;out=R/'audit'/arm/(name+'.json')
    if out.exists() and not force:return load(out)
    info=load(folder/'run.json');m,t,rows=read(folder);s=summary(folder)
    if not rows:return
    g=rows[m['prepare']:]
    a=audit7.audit(SRC,arm,name)
    decisions,tot=audit8.refusals(rows,16179)
    if not name.startswith('long'):
        audit8.retries(arm,name)
        savez(R/'denials'/arm/(name+'.json.gz'),decisions)
    elif m['route'] in (17,18):
        assert len(g)<int(info['config'].split()[3]) and abs(s['moved']-6464)<1e-5
    a.update(denials=tot,hostSeconds=info['wallSeconds'],logMs=s['recordCycles']/MS/len(rows),
         warmup=costs([rows[:m['prepare']]]),play=costs([g]),io=mediaStats(rows),
         worstEyeClearance=min(r['eye']-r['visible'] for r in rows),trace=sha(folder/'H6.bin.gz'))
    if m['check'] and g[0]['actors']:a['animation']=poses(rows)
    save(out,a)
    return a
def paths(arm,name,sim,points):
    # Do not infer visibility during warmup. Retain all the plan, publication
    # and phase states, with empty observer lists only before the controlled run.
    rec=load(R/'observer'/arm/(name+'.json'));assert rec['kind']=='dense'
    m,_,rows=read(R/arm/name)
    def withWarmup(p):
        a=loadz(p)
        if p.parent.parent.name=='quality':
            assert len(a)==m['frames'] and a[0]['i']==0
            return [dict(i=i,events=[],obs=[dict(nodes=[])])for i in range(-m['prepare'],0)]+a
        return a
    detail7.loadz=withWarmup
    detail7.detail(arm,name)
    result=paths8.trace(sim,arm,name,points)
    links=loadz(R/'paths'/arm/(name+'.json.gz'))
    den=loadz(R/'denials'/arm/(name+'.json.gz'))
    if name.startswith('pivot'):
        base=origin(rows[m['prepare']])
        for x in links:
            if x['node']!=0x702501c or (x['retire'] is not None and x['retire']<=39):continue
            checks=[den[str(i)][str(x['node'])][0]for i in range(x['plan'],x['built'])if str(x['node']) in den[str(i)]]
            result.insert(0,dict(node=hex(x['node']),cause='pinned',event=0,step=39,counts=dict(Counter(checks)),
                **{k:round(v-base,4) if v is not None else None for k,v in x.items()if k.endswith('Ms')}))
            break
    return result
def compare(arm='final'):
    out={};pairs={}
    for speed in [20,40]:
        keys=[f'speed{speed}-{i}_2_1_3' for i in [1,2,3]]
        def segment(name):
            m,t,g=read(R/arm/name);return g[m['prepare']:]
        runs=[segment(k)for k in keys]
        out[str(speed)]=costs(runs)
        a=runs[0]
        for name in keys[1:]+[f'speed{speed}_0_1_3']+[f'speed{speed}_2_1_{i}'for i in range(3 if speed==40 else 1)]:
            b=segment(name)
            fields='px pz x z h eye pitch yaw vx vz dt trip'.split()
            if b[0]['parts']==3:fields+='clip sample phase submitted kindMask actors decor'.split()
            pairs[name]=dict(lengths=[len(a),len(b)],maxError={k:max(abs(x[k]-y[k])for x,y in zip(a,b))for k in fields})
        for key in ('populated','open','dense'):
            pred={'populated':lambda r:r['submitted']>0,'open':lambda r:not r['submitted'],'dense':lambda r:r['submitted']>=12}[key]
            sub=[r for g in runs for r in g if pred(r)]
            if sub:out[str(speed)+key]=dict(n=len(sub),mean=statistics.mean(r['service']/MS for r in sub),
                max=max(r['service']/MS for r in sub),over=sum(r['service']/MS>GAME for r in sub))
    for case in ('pivot','mix'):
        a,b=[segment(case+'_'+p+'_1_3')for p in ('0','2')]
        pairs[case]=dict(lengths=[len(a),len(b)],maxError={k:max(abs(x[k]-y[k])for x,y in zip(a,b))
             for k in 'px pz x z h eye yaw pitch vx vz dt clip sample phase submitted decor'.split()})
    save(R/(arm+'-comparison.json'),dict(groups=out,pairs=pairs))
    for speed in [20,40]:
        long=[R/arm/f'long{speed}-{rep}_2_1_3' for rep in [1,2]]
        if all((f/'run.json').exists()for f in long):
            trials=[read(f)for f in long]
            save(R/(arm+'-long'+str(speed)+'.json'),dict(
                play=costs([r[m['prepare']:]for m,t,r in trials]),
                prepare=costs([r[:m['prepare']]for m,t,r in trials])))
def causes(arm='final'):
    sim=paths8.q.host(SRC,HOST);result={}
    for name in ['pivot_2_0_0','pivot_0_1_3','pivot_2_1_3','mix_0_1_3','mix_2_1_3','flight_2_0_0',
                 'diagonal_2_0_0','pressure_2_1_3','start_2_1_3','fault_2_1_3','blind_2_1_3','speed20-1_2_1_3','speed40-1_2_1_3']:
        if arm=='live' and name=='diagonal_2_0_0':continue
        rec=load(R/'observer'/arm/(name+'.json'))
        points={(k['event'],k['step']) for k in rec['deadlines']if k['tag']=='500ms'}
        for i,j in rec['geometric']['gaps']:
            event=max(k['event']for k in rec['deadlines'] if k['event']<=i)
            points.add((event,i));points.add((event,j))
        if name.startswith('pivot'):points.add((0,39))
        if name.startswith('mix'):points.add((190,196))
        if name.startswith('flight'):points.add((345,375))
        result[name]=paths(arm,name,sim,sorted(points))
        save(R/('causes.json' if arm=='final' else arm+'-causes.json'),result)
        print(name,len(result[name]),flush=True)
if __name__=='__main__':
    for arm in sys.argv[1:]:
        if arm.startswith('compare'):compare(*arm.split('/')[1:]);continue
        if arm.startswith('causes'):causes(*arm.split('/')[1:]);continue
        for p in sorted((R/arm).glob('*/summary.json')):
            if (p.parent/'run.json').exists():reduce(arm,p.parent.name)
