"""Reduce per-step work without pooling adjacent trials into one streak."""
from audit7 import *
from itertools import groupby
import statistics
PHASE='control choose io publish bake pack contact begin uv send drain finish cpu end whole interval step'.split()
SCREENS='bank edge fetch lead horizon spread round near ahead borrow plane turn steady vector limit mid'.split()
def pctile(a,p):return float(np.percentile(a,p))
def stats(groups):
    v=np.array([t for g in groups for t in g],float)
    assert len(v)
    return dict(n=len(v),mean=float(v.mean()),p95=pctile(v,95),p99=pctile(v,99),maximum=float(v.max()),
        over=int((v>10).sum()),percent=100*float((v>10).mean()),
        streak=max((len(list(part))for g in groups for key,part in groupby(g,lambda f:f>10) if key),default=0))
def describe(a):
    if not a:return dict(n=0)
    return dict(n=len(a),mean=statistics.mean(a),p95=pctile(a,95),maximum=max(a))
def phase(groups):
    flat=[r for g in groups for r in g]
    series=lambda k:[r[k]/MS for r in flat]
    res=stats([[r['service']/MS for r in g] for g in groups])
    for r in flat:
        assert r['service']==sum(r[k]for k in PHASE[:12])
        assert r['whole']==r['service']+r['end']
    return dict(service=res,components={k:describe(series(k))for k in PHASE},runs=len(groups),steps=len(groups[0]),
        perRun=[statistics.mean(r['service']/MS for r in g)for g in groups],
        lost=sum(max(0,round(t/(1001/60))-1)for t in series('interval')),
        lateService=sum(t>1001/60 for t in series('service')),
        guestMs=sum(series('step')),simMs=sum(r['dt']*1000 for r in flat),
        asked=sum(r['asked'] for r in flat),moved=sum(r['moved']for r in flat),
        maxSpeed=max(math.hypot(r['vx'],r['vz']) for r in flat),
        stop=sum(not r['asked'] for r in flat),denied=sum(r['asked']>0 and r['reason']!=0 for r in flat),
        waitMs=sum(r['dt']*1000 for r in flat if r['asked']>0 and r['reason']),
        motion=[dict(first=[g[0]['x'],g[0]['z']],last=[g[-1]['x'],g[-1]['z']],
                     held=[r['i'] for r in g if r['asked']>0 and r['reason']])for g in groups],
        reads=sum(r['done']!=NONE for r in flat),evictions=sum(r['evicted']!=NONE for r in flat),
        installsWithReadAndBake=sum(r['done']!=NONE and r['busy']!=NONE and r['new']>0 for r in flat),
        grids=sum(r['new']for r in flat),maxGrids=max(r['new']for r in flat),tri=statistics.mean(r['tri'] for r in flat),
        phaseChanges=describe([r['phaseChanges'] for r in flat if r['phaseChanges'] is not None]),
        transitioning=describe([r['transitioning'] for r in flat if r['transitioning'] is not None]),
        maxTri=max(r['tri']for r in flat),peakHeap=max(r['heap']for r in flat),peakLive=max(r['live']for r in flat),
        submitted=max(r['resident']for r in flat),pressure=sum(bool(r['pressure'])for r in flat),
        worst=[{k:r[k]for k in ['i','new','phaseChanges','transitioning','tri','done','busy','cap','model','x','z']}|
               {k:round(r[k]/MS,6)for k in ('io','bake','pack','finish','service','interval')}for r in sorted(flat,key=lambda x:-x['service'])[:5]])
def cohort(groups):
    out={}
    for name,pred in [('none',lambda r:not r['new']),('one',lambda r:r['new']==1),('twoToFour',lambda r:2<=r['new']<=4),
                  ('fiveToEleven',lambda r:5<=r['new']<=11),('twelve',lambda r:r['new']==12),
                  ('install',lambda r:r['done']!=NONE),('noInstall',lambda r:r['done']==NONE),
                  ('strongGS',lambda r:r['finish']/MS>2),('GSwithoutBakeBurst',lambda r:not r['new'] and r['finish']/MS>2)]:
        sub=[r for g in groups for r in g if pred(r)]
        if sub:out[name]={f:describe([r[f]/(1 if f=='new' else MS) for r in sub]) for f in ('new','bake','pack','io','finish','service')}
    return out
def timing(arm,keys,maximum=None):
    prep=[];groups=[];hosts=[];cost=[];legs=[];motion=[];anchors=[];reversals=[]
    for name in keys:
        folder=R/arm/name
        m,t,rs=read(folder)
        # The guest's optional micro-counters are compiled out in timed builds.
        # Infer M1 activity from consecutive published phase sets instead.
        previous={}
        for r in rs:
            active=dict(r['active'].tolist()) if 'active' in r else None
            r['transitioning']=None if active is None else sum(p<16 for p in active.values())
            r['phaseChanges']=None if active is None or previous is None else sum(previous[k]!=active[k] for k in previous.keys()&active.keys())
            previous=active
        g=rs[m['prepare']:][:maximum];groups.append(g)
        if name.startswith('flight') or name=='pressure':
            selected=[349,355,356,362,363,375,650,700] if name.startswith('flight') else [214,215,235,245,249,264,330,413]
            anchors.append([{k:g[i][k]for k in ('i','new','phaseChanges','transitioning','tri','done','busy','cap')}|
                {k:g[i][k]/MS for k in ('io','bake','pack','finish','service')} for i in selected])
        if m['prepare']:prep.append(rs[:m['prepare']])
        hosts.append(json.loads((folder/'run.json').read_bytes())['wallSeconds'])
        cost.append(summary(folder)['recordCycles']/MS/len(rs))
        legs.append(g[-1]['legs'])
        if name.startswith('flight') or name=='holdout':
            motion.append(dict(low=g[:40],climb=g[40:70],outgoing=g[70:345],turn=g[345:415],
                returnFlight=g[415:650],descent=g[650:700],land=g[700:]))
        if name=='pressure':motion.append(dict(cap4500=g[:100],cap3000=g[100:215],release=g[215:235],turn=g[235:330],pitch=g[330:]))
        if name=='turns':
            windows={};a=0
            for i,r in enumerate(g):
                if i and r['legs']!=g[i-1]['legs']:
                    reversals.append([i,r['x'],r['z'],r['vx'],r['vz']])
                    windows['leg'+str(g[i-1]['legs'])]=g[a:i];a=i
                    windows['reverse'+str(r['legs'])]=g[i:i+31]
            windows['leg'+str(g[-1]['legs'])]=g[a:]
            motion.append(windows)
    out=phase(groups)
    out.update(cohorts=cohort(groups),wallSeconds=hosts,recorderMs=cost,legs=legs)
    if anchors:out['anchors']=anchors
    if reversals:out['reversals']=reversals
    if prep:out['preparation']=phase(prep)
    if motion:out['sections']={label:phase([x[label] for x in motion])for label in motion[0]}
    return out
def memory(arm,case):
    s=summary(R/arm/case);m,t,rows=read(R/arm/case)
    layout=json.loads((D/'builds'/arm/'map.json').read_bytes())['sizes']
    private=layout['bss']-m['view']-m['pipe']
    portion=private+layout['linked']+layout['base']+1710638+t['heap']-m['rendererHeap']
    process=layout['loaded']+t['heap']+131072
    return dict(arm=arm,case=case,private=private,recorder=s['capacity'],high=t['heap'],growth=t['heap']-m['rendererHeap'],
                runtimeCharge=portion,margin=4499327-portion,process=process,stackWater=t['stack'],
                stackProvision=131072,simultaneous=s['concurrent'],simultaneousHeap=s['concurrentPeak'],
                perFrameLogUs=1000*s['recordCycles']/MS/(m['prepare']+m['frames']),**layout)
def table(title,heads):
    return ['', '## '+title, '', '| '+' | '.join(heads.split())+' |','|'+'---|'*len(heads.split())]
def row(out,*args):
    def fmt(x):return f'{x:.4f}' if isinstance(x,float)else str(x)
    out.append('| '+' | '.join(map(fmt,args))+' |')
def fields(record):return [record['service'][k] for k in ('mean','p95','p99','maximum','over','percent','streak')]
def write(f,lines):(R/f).write_text('\n'.join(lines).strip()+'\n',encoding='utf8',newline='\n')
def main():
    data={}
    for arm in ['control','final']:
        for name in ['flight','traverse','holdout','start','pressure','walk4500','walk3000','fault','texture','turns','prefix']:
            cases=[f'{name}-{j}' for j in range(1,4)] if name in ('flight','traverse')else ['turns' if name=='prefix'else name]
            if not all((R/arm/x/'summary.json').exists()for x in cases):continue
            data[arm+'/'+name]=timing(arm,cases,21700 if name=='prefix'else None)
    data['control/long']=timing('control',['long'])
    for arm in SCREENS:data[arm+'/screen']=timing(arm,['flight-1'])
    data['control/screen']=timing('control',['flight-1'])
    data['mid/diagnostic']=timing('mid',['turns'])
    save(R/'timing.json',data)
    lines=['# DVD service and presentation','','Modelled milliseconds through GS completion. Quantiles are linear empirical percentiles across all observations. For short routes p99 is descriptive only. Streaks reset between runs. Steps counts logical inputs per run, including repeated viewpoints. A repeat is another execution of the same route. Prefix is a subset of turns. Screen and diagnostic are outside qualification.']
    lines+=table('Service','Arm Route Steps Runs Mean P95 P99 Max Over10 Percent Streak AvgFlip MaxFlip Lost')
    for key,v in data.items():
        a=v['components']['interval']
        row(lines,*key.split('/'),v['steps'],v['runs'],*fields(v),a['mean'],a['maximum'],v['lost'])
    lines+=table('Preparation before control','Arm Route Steps Runs Mean P95 P99 Max Over10 Percent Streak AvgFlip MaxFlip Lost')
    for key,v in data.items():
        if key.endswith(('screen','diagnostic','prefix')) or 'preparation' not in v:continue
        z=v['preparation'];a=z['components']['interval']
        row(lines,*key.split('/'),z['steps'],z['runs'],*fields(z),a['mean'],a['maximum'],z['lost'])
    lines+=table('Inclusive component means','Arm Route '+' '.join(PHASE))
    for key,v in data.items():row(lines,*key.split('/'),*[v['components'][k]['mean'] for k in PHASE])
    lines+=table('Movement and workload','Arm Route Requested Accepted Denials Wait-ms Stationary Reads Evictions Grids MaxNew MeanTriangles MaxTriangles TotalHostSeconds')
    for key,v in data.items():row(lines,*key.split('/'),*[v[k]for k in ('asked','moved','denied','waitMs','stop','reads','evictions','grids','maxGrids','tri','maxTri')],sum(v['wallSeconds']))
    lines+=table('Matched updates from the first pair','Arm Route Step Installed Fresh Changed Unsettled Triangles Bake Pack Finish Service')
    for arm in ['control','final']:
        for name in ['flight','pressure']:
            for r in data[arm+'/'+name]['anchors'][0]:
                row(lines,arm,name,r['i'],'-' if r['done']==NONE else hex(r['done']),*[r[f] for f in ('new','phaseChanges','transitioning','tri','bake','pack','finish','service')])
    lines+=['','Changed counts retained keys whose published M1 phase changed. Unsettled counts current phases below 16. Both derive from the complete cuts, including edge dependencies through the phase rule. Neither counts individual vertex writes. Unsampled long-run phase fields remain null.']
    lines+=table('Individual phases','Arm Route Section Steps Runs Mean P95 P99 Max Over10 Percent Streak NewGrids Bake Pack PeakHeap')
    for key,v in data.items():
        if key.endswith(('screen','diagnostic','prefix')):continue
        for label,s in v.get('sections',{}).items():
            row(lines,*key.split('/'),label,s['steps'],s['runs'],*fields(s),s['grids'],s['components']['bake']['mean'],s['components']['pack']['mean'],s['peakHeap'])
    lines+=['','The first twelve components are disjoint. CPU ends just before send. End includes presentation and follows service. Whole contains End. The release after the two fences is charged to the finish column. Interval includes all work between flips. The stage 6 isolated replay excluded Begin. No I/O latency is added to overlapping CPU work. Wall seconds include launch, preprocessing in the guest and delayed output, and are not an FPS estimate. See [timing.json](timing.json) for per-run means, start and end poses, costs by number of new grids, deadlines, clock totals and worst samples.']
    write('TIMING.md',lines)
if __name__=='__main__':main()
