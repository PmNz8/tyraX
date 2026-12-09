"""Produce all PC ledgers from delivered data, without the master or a compiler."""
from views import RANGES,scene
from campaign import *
from collect import dist
import itertools
def save(p,lines):p.write_text('\n'.join(lines).rstrip()+'\n',encoding='utf8',newline='\n')
def table(head,rows):
    return ['| '+' | '.join(head.split())+' |','|'+'---|'*len(head.split()),*['| '+' | '.join(map(str,row))+' |' for row in rows],'']
def percent(x):return '—' if x is None else f'{100*x:.3f}'
def number(x):return '—' if x is None else x
def groundStats(mask):
    n=len(mask);bad=sum(mask)
    start=next((i for i,x in enumerate(mask)if not x),None)
    full=next((j+1 for j in range(n-1,-1,-1)if mask[j]),0)
    seq=[sum(1 for _ in g)for k,g in itertools.groupby(mask)if k]
    return dict(first=start,stable=full if full<n else None,denied=bad,ms=round(bad*1001/60,3),
        relocked=max(0,len(seq)-int(bool(mask[0]))),after=sum(mask[start:]) if start!=None else 0,longest=max(seq,default=0),
        ticks=n,durationMs=round(n*1001/60,3))
def ratio(t,pre=''):
    h,c=(pre+'Hits',pre+'Credit')if pre else ('hits','credit')
    n=sum(t[h]);return sum(t[c])/n if n else None
def blocked(v):
    return [number(v[k])for k in 'first stable denied ms relocked after longest'.split()]
def basic(t):
    m=groundStats(t['unsafe'])
    assert m['after']==sum(t['relapse'])
    good=[i for i,y in enumerate(t['unsafe'])if not y]
    return dict(**m,reasons=dict(Counter(x for x in t['reason'] if x)),credit=ratio(t),near=ratio(t,'n'),middle=ratio(t,'m'),far=ratio(t,'f'),
        at30=t['ratio'][30],first30=groundStats(t['unsafe'][:31]),sent=max(t['triangles']),peak=max(t['usedBytes']),attempts=sum(t['attempts']),
        restricted=sum(x>0 for x in t['discarded']),dropped=sum(t['discarded']),dry=sum(t.get('counts',[])),
        cells=sum(t['cellTests']),discardCells=sum(t['firstCells']),dryCells=sum(t.get('countCells',[])),
        resampled=sum(t.get('projected',[])),waitLimit=sum(t.get('supportWait',[])),
        decisions=sum(t['changedDecision']),flips=sum(t.get('flip',[])),retreats=sum(t['reversals']),waiting=sum(t['pendingSurface']),
        oldest=max(t['oldestTicks']),queued=max(t['queued']),pending=max(t['pendingSurface']),maxLag=max(t['bankLag']),
        stall=sum(t['stall']),hits=sum(t['hits']),framesHit=sum(bool(x)for x in t['hits']),edge=max(t['edgeMax']),
        over=sum(t.get('closeOver',[])),jump=max(t.get('closeMax',[0.])),streamMissing=sum(t['streammissing']),
        streamExtra=sum(t['streamextra']),verified=sum(t.get('verifiedExtra',[])),gridMax=max(t['gridErr']),
        gap=max((t['gap'][i] for i in good),default=None),clear=min((t['clear'][i]for i in good),default=None))
def campaign(out):
    index={};refs=[];safety=[];work=[];limits=[];events=[];byEvent={};windows4=[];players=[]
    for rt,kw in matrix():
        if kw==dict(r=4096,size=32768):kw={}
        for arm in GROUP:
            name=title(arm,rt,**kw);d=read(out/'raw'/(name+'.json.gz'))
            assert d['code']==code() and d['id']==digest(code(),arm,d['config'],rt,d['reference'])
            t=d['trace'];s=basic(t);index[name]=s
            s['reserved']=d['memory']['full'];s['proof']=d.get('reproduced')
            assert s['gap'] is None or s['gap']<=.2501 and s['clear']>=.1
            assert s['peak']<=s['reserved']<=4499327 and not s['streamMissing'] and s['streamExtra']==s['verified']
            assert s['edge']<=.001 and s['gridMax']<=.0001 and all(y<=x for y,x in zip(t['triangles'],t['limit']))
            assert s['attempts']==s['ticks']+s['restricted'] and max(t.get('counts',[0]))<=7
            assert all(y in (0,x) for x,y in zip(t['limit'],t['discarded']))
            refs.append([name,s['ticks'],s['framesHit'],percent(s['credit']),percent(s['at30']),s['sent'],s['peak'],s['reserved'],s['restricted'],s['stall']])
            reasons=' · '.join(k+' '+str(n) for k,n in s['reasons'].items())
            safety.append([name,*blocked(s),percent(s['at30']),s['durationMs'],reasons or '—'])
            assert sum(s['reasons'].values())==s['denied']
            work.append([name,*[s[k]for k in ('decisions','flips','retreats','queued','pending','waiting','oldest','over')],round(s['jump'],5)])
            if kw.get('cap') or rt=='relief' or (not kw and rt in ('turn','arc','walk','edge','descent')):
                limits.append([name,*[percent(s[k])for k in ('near','middle','far','credit')],s['restricted'],s['attempts'],s['dry'],
                    3*s['dropped'],s['discardCells'],s['dryCells'],s['resampled'],s['waitLimit']])
            for event in d['events']:
                a,b=event['start'],event['end']
                g=groundStats(t['unsafe'][a:b])
                why=d['causes'].get(str(a+30),{}).get('primary',{})
                windows4.append([name,a,b,event['label'],percent(event['at30']),number(event['through']),*blocked(g),
                    ' · '.join(k+' '+str(n)for k,n in why.items()) or '—'])
                if rt not in P['suite'] or kw:continue
                due=read(out/'film'/('due-'+rt+'.json.gz'));hi=due['cases'][arm]
                j=due['frames'].index(a+30)
                assert event['at30']==hi['ratio48'][j]
                passed=event['at30']>=.95;held=event['through'] is not None and event['through']<=30
                byEvent.setdefault((rt,a,event['label']),{})[arm]=dict(a=event['at30'],b=hi['ratio'][j],
                    hit=t['hits'][a+30],pass48=passed,pass144=hi['ratio'][j]>=.95,held48=held,
                    min48=event['worst'][0],through=event['through'],reason=why)
    assert len(byEvent)==32 and sum(bool(s['proof']) for s in index.values())==84
    eventData=[]
    for (rt,i,label),aa in byEvent.items():
        eventData.append(dict(route=rt,start=i,label=label,cases=aa))
        events.append([rt,i+30,label,*[f"{percent(s['a'])} / {percent(s['b'])}"+(' ✓' if s['held48'] else '')for s in aa.values()],
                       *[percent(s['min48'])for s in aa.values()]])
    for arm in GROUP:
        print(arm,'events',[sum(x[arm][key]for x in byEvent.values())for key in ('pass48','held48','pass144')])
    clips=[];diffs={}
    for l in RANGES:
        m=read(out/'film'/(l+'.json.gz'));row=[f'[{l}](film/{l}.mp4)',m['frames'][0],len(m['frames'])]
        for a in GROUP:
            t=m['cases'][a];delta=[i for i,(x,y)in enumerate(zip(t['ratio48'],t['ratio']))if x!=None and y!=None and (x>=.95)!=(y>=.95)]
            diffs[a+'-'+l]=dict(changed=[m['frames'][i] for i in delta],skyMismatch=[m['frames'][i]for i,(x,y)in enumerate(zip(t['ratio48'],t['ratio']))if (x==None)!=(y==None)])
            row.append(f"{percent(ratio(t))} / {len(delta)}")
        clips.append(row)
    for k,d in read(out/'player.json.gz')['cases'].items():
        t=d['trace'];g=groundStats(t['blocked'])
        players.append([k,*blocked(g),round(t['distance'][-1],3),percent(t['ratio'][30]),g['durationMs']])
    dump(out/'metrics.json.gz',dict(key=code(),rows=index,events=eventData,differences=diffs,summary=sha(HOME/'summarize.py')))
    save(out/'EVENTS.md',['# Historical event vector','','Each cell gives the exact +30 percentages at 48² / 144². A check requires every valid 48² frame through the end of the window to pass, starting at +30. Last three columns give the minimum since +30. The short high-resolution windows are not extrapolated to a full run.','',
        *table('Track Tick Event B1 F1 C1 Min-B Min-F Min-C',events),'## Matched clips','',
        'Each cell gives pooled 144² credit in percent and the number of frame-level threshold disagreements with 48². Null sky is separate in metrics.json.gz. All videos are silent host ray views with one displayed pose per update.','',
        *table('Clip Start Length B1 F1 C1',clips)])
    save(out/'CASES.md',['# All trials','','Global hit-weighted credit, score at the original tick 30, maximum sent triangles, occupied and reserved modeled bytes, ticks with replacements and delayed-bank stall ticks. Every clock step is 1001/60000 s. Full trajectories include blocked ticks.','',*table('Trial Ticks Valid Credit% At30% MaxTri Occupied Reserved Repack Stall',refs)])
    save(out/'GROUND.md',['# Continuous safety','','The original start is tick zero. Stable means the first admission held through the last tick. Times include every locked tick. Count means returns to locked after admission. After counts all such ticks. Longest includes startup. Reasons are exclusive in runtime priority order. A dash means unreachable or no valid hit.','',
        '## Movement with actual refusals','','The distance integrates accepted stick travel only. Quality comes from the resulting camera at tick 30. Each trial has its own wall-independent simulation clock.','',
        *table('Trial First Stable Locked Wait-ms Count After Longest Metres At30% Total-ms',players),
        '## Unchanged trajectories','',*table('Trial First Stable Locked Wait-ms Count After Longest At30% Total-ms Causes',safety)])
    save(out/'WINDOWS.md',['# Every event window','','Start included, end excluded. All lags here are relative to that start. Held is the first 48² pass maintained to the end. Ground metrics use the same definition as GROUND.md. The final column classifies failures of credit at exactly +30 with the original priority, including permanently unpaired boundaries. The full overlap set is retained in the raw files.','',*table('Trial Start End Label At30% Held First Stable Locked Wait-ms Count After Longest Misses',windows4)])
    save(out/'WORK.md',['# Work and admission pressure','','Decision changes count symmetric differences. Flips are changes of phase direction. Retreat counts decreasing split-ticks. Queue and pending are maxima. Pending-total sums split-ticks. Oldest is in units of 1/3000000 s. Close samples above 0.25 m and maximum movement concern the displayed surface at fixed horizontal points.','',*table('Trial Decisions Flips Retreat Queue Pending Pending-total Oldest Close>0.25 Jump-m',work)])
    save(out/'LIMITS.md',['# Bounded publication','','Near ≤32 m, middle (32,192], far >192 m by horizontal reference distance. Ratios preserve the original hit denominator within each band. Repack counts pressure ticks. Attempts includes discarded writes. Dry is count-only traversals. Discarded is vertices, not triangles. FirstCells and DryCells include unsuccessful work. Project counts edge corrections including duplicate owners. Held is a guard denial for insufficient retained support.','',*table('Trial Near% Middle% Far% All% Repack Attempts Dry Discarded FirstCells DryCells Project Held',limits)])
    print('matrix',len(index),'frames',sum(s['ticks']for s in index.values()),'windows',len(windows4),'clips',sum(len(range(*x))for x in RANGES.values()))
if __name__=='__main__':campaign(Path(sys.argv[1]))
