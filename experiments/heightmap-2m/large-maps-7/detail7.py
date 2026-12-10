"""Link objective view events, page generations and independent sampled surface hits."""
from metrics7 import *
def detail(arm,case):
    m,t,rows=read(R/arm/case);prep=m['prepare']
    data=loadz(R/'quality'/arm/(case+'.json.gz'))
    obs={x['i']:x for x in data}
    events=loadz(R/'events'/arm/(case+'.json.gz'))
    def state(i):return rows[i+prep]
    def when(i,phase):
        if i is None:return None
        r=state(i)
        if phase=='flip':return r['ms']
        if phase=='start':return origin(r)
        return origin(r)+sum(r[f] for f in PHASE[:PHASE.index(phase)+1])/MS
    # Active lifetimes are independent of page lifetime. A returning key on
    # the same slot generation can start a distinct transition.
    dense=len(data)==len(rows);links=[];byFrame={};missing=0
    if dense:
        current={};planned={};resident={}
        for request in events['requests']:
            if request['state']=='installed':resident[request['installed']]=request
        seen={}
        for r in rows:
            i=r['i']
            if i in resident:
                rec=resident[i];seen.pop(r['evicted'],None);seen[rec['page']]=rec
            active=dict(r['active'].tolist());plans=set(r['plan'][:,0].tolist())
            planned={k:planned.get(k,i) for k in plans}
            for k in current.keys()-active.keys():links[current.pop(k)]['retire']=i
            for k,phase in active.items():
                if k not in current:
                    rec=seen[bank(k)]
                    current[k]=len(links)
                    links.append(dict(node=k,page=bank(k),slot=rec['slot'],generation=rec['generation'],
                        queue=rec['queued'],queueMs=rec['queueMs'],issue=rec['start'],issueMs=rec['submitMs'],
                        observed=rec['poll'],pollMs=rec['pollMs'],install=rec['installed'],installMs=rec['installMs'],
                        collision=rec['collision'],plan=planned.get(k),built=i,builtMs=when(i,'bake'),
                        firstPhase=phase,visible=None,adequate=None,credit=None,full=None,retire=None))
                item=links[current[k]]
                if phase==16 and item['full'] is None:item['full']=i
            byFrame[i]={}
            for k,ok,good,partial,fit,n in obs[i]['obs'][0].get('nodes',[]):
                if k not in current:
                    missing+=n;continue
                idx=current[k];item=links[idx]
                if item['visible'] is None:item['visible']=i
                if good and item['adequate'] is None:item['adequate']=i
                if ok and item['credit'] is None:item['credit']=i
                if not ok and partial and fit:
                    x=byFrame[i].setdefault(idx,[0,0]);x[0]+=n;x[1]+=n*good
        for item in links:
            for k in ['visible','adequate','credit','full','collision','plan']:
                item[k+'Ms']=when(item[k],dict(full='publish',plan='choose',collision='contact').get(k,'flip'))
    deadlines=[]
    for z in data:
        for index,tag,ms in z['events']:
            if tag=='event':continue
            baseMs=origin(state(index))
            sample=dict(event=index,tag=tag,step=z['i'],elapsed=ms)
            for x in z['obs']:
                sample[str(x['n'])]={k:v for k,v in x.items()if k!='nodes'}|dict(original=pct(x),geometry=pct(x,'geometric'))
            if dense:
                for column in ('credit','geometric'):
                    def passAt(j):
                        y=obs[j]['obs'][0]
                        return y['hits'] and y[column]>=.95*y['hits']
                    start=z['i']
                    first=next((j for j in range(index,len(rows)-prep)if passAt(j)),None)
                    after=next((j for j in range(start,len(rows)-prep)if passAt(j)),None)
                    sample[column+'First']=None if first is None else when(first,'flip')-baseMs
                    sample[column+'Recovery']=None if after is None else when(after,'flip')-baseMs
                    sample[column+'Deficit']=None if after is None else when(after,'flip')-when(start,'flip')
                paths=[]
                for idx,(n,early) in sorted(byFrame[z['i']].items(),key=lambda x:-x[1][0]):
                    item=links[idx];ph=dict(state(z['i'])['active'].tolist())
                    path=dict(link=idx,node=item['node'],pixels=n,alreadyAdequate=early,atDeadline=ph[item['node']],
                              parents=[[a,ph[a]] for a in deps(item['node'])])
                    # A fully transitioned node can later fade, then rise again.
                    # Keep both the first full phase and the next one after this sample.
                    end=item['retire'] if item['retire'] is not None else len(rows)-prep
                    future=next((j for j in range(z['i'],end) if dict(state(j)['active'].tolist()).get(item['node'])==16),None)
                    path['nextFullMs']=None if future is None else round(when(future,'publish')-baseMs,4)
                    for k,v in item.items():
                        if k.endswith('Ms'):path[k]=None if v is None else round(v-baseMs,4)
                    paths.append(path)
                sample['paths']=paths
            deadlines.append(sample)
    report=dict(deadlines=deadlines,unresolvedBoundaryHits=missing,cohorts=events['report'])
    if dense:
        report.update(nodes=len(links),neverSeen=sum(k['visible'] is None for k in links),unfinished=sum(k['full'] is None for k in links))
        savez(R/'paths'/arm/(case+'.json.gz'),links)
        game=[x['obs'][0] for x in data if x['i']>=0]
        report['samples']=dict(peakSky=max(x['skyMax']for x in game),peakSkyChange=max(x.get('jump',0)for x in game),
             meanSkyError=statistics.mean(x['skyMean']for x in game),frames=len(game),
             originalPass=sum(x['hits'] and x['credit']>=.95*x['hits'] for x in game),
             geometryPass=sum(x['hits'] and x['geometric']>=.95*x['hits'] for x in game),
             longestDeficit=max((len(list(g))for ok,g in groupby(game,lambda x:bool(x['hits']and x['credit']>=.95*x['hits']))if not ok),default=0))
    return report
def main():
    reports={};lines=['# Detail at the actual camera','','Observer values are percentages of reference hits. A dash denotes no observation. The geometry column retains every test except completion of M1. Parent dependency, collision, visible hits and phase times are separate. No trial is used to provide input to another.']
    lines+=table('External checkpoints','Arm Test Origin Clock Step Elapsed-ms Old48 Geometry48 Old144 Geometry144 Phase48 Early48')
    for arm in ['control','final']:
        for name in ['flight-1','traverse-1','start','pressure','walk4500','walk3000','holdout','fault','turns']:
            if not (R/'quality'/arm/(name+'.json.gz')).exists():continue
            report=detail(arm,name);reports[arm+'/'+name]=report
            for x in report['deadlines']:
                a=x['48'];b=x['144']
                row(lines,arm,name,x['event'],x['tag'],x['step'],x['elapsed'],a['original'],a['geometry'],b['original'],b['geometry'],a['causes']['phase'],a['early'])
    lines+=table('Flight misses at 500.5 ms','Arm Event Hits Old Extra Source Budget LOD Phase Height PhaseOutsideTolerance FirstPass-ms Recovery-ms')
    for arm in ['control','final']:
        for x in reports[arm+'/flight-1']['deadlines']:
            if x['tag']!='500ms':continue
            a=x['48']
            row(lines,arm,x['event'],a['hits'],a['credit'],a['early'],*[a['causes'][k] for k in ('source','budget','lod','phase','geometry')],a['phaseHeight'],x['creditFirst'],x['creditRecovery'])
    lines+=table('Largest sampled phase group per deadline','Arm Event PixelHits Page Slot Gen Node Phase Queue Issue Poll Install Collision Plan Built Visible Adequate First-full Next-full')
    for arm in ['control','final']:
        links=loadz(R/'paths'/arm/'flight-1.json.gz')
        for x in reports[arm+'/flight-1']['deadlines']:
            if x['tag']!='500ms' or not x['paths']:continue
            y=x['paths'][0];rec=links[y['link']]
            row(lines,arm,x['event'],y['pixels'],hex(rec['page']),rec['slot'],rec['generation'],hex(rec['node']),y['atDeadline'],
                *['-'if y[k+'Ms'] is None else y[k+'Ms'] for k in ['queue','issue','poll','install','collision','plan','built','visible','adequate','full','nextFull']])
    lines+=['','Times in the last table are relative to the external command. Negative means earlier. Demand entry uses the start of the service phase. The Count epoch is bracketed by the IO interval. The event audit records its uncertainty per run. Collision is the first step touching the page for ground or forward admission, timed by the end of the contact phase. Built is the end of Bake. Full is the node reaching phase 16. Its edges can still depend on neighbours. Visible, adequate and credited are first 48-square sampled surface observations on that node lifetime. Rays move with the eye. These are not measurements of the first physical display pixel. Unobserved transitions remain null. Recovery is the first qualifying sample at or after the deadline, measured from the input. A later view can recover while its original node is no longer visible.','','[All event groups](detail.json) link to the phase lifetimes by zero-based index. Each dense run also has its complete list under paths. Each actual generation and all cancelled, failed and open requests are retained in events. On the long run the complete-cut fields are sampled only around starts and reversals. Treat missing uses there as unobserved, never as evidence of wasted prefetch.']
    save(R/'detail.json',reports)
    write('DETAIL.md',lines)
if __name__=='__main__':main()
