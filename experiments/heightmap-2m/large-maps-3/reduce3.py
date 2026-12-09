"""Lossless trace validation and compact per-case scorecards. No master needed."""
from qualify import *
from runner3 import identity
from common import name as oldname
import itertools
def pull(out,arm,rt,**kw):
    c=variant(arm,rt,**kw)
    f=out/'raw'/(spool(arm,c)+'.json.gz')
    data=read(f)
    assert data['config']==c and data['code']==sourceid() and data['id']==identity(c,data['reference']),f
    return data
def seq(a):
    x=np.asarray(a,dtype='f8')
    if not len(x):return None
    t=np.percentile(x,[50,95,99])
    return [len(x),float(x.sum()),float(x.mean()),*map(float,t),float(x.max()),int(x.argmax())]
def tables(title,headers,rows):
    return [title,'','| '+' | '.join(headers)+' |','|'+'---|'*len(headers),
            *['| '+' | '.join(map(str,row))+' |' for row in rows],'']
def pct(v):return '–' if v==None else f'{100*v:.3f}'
def number(v):return '–' if v==None else str(v)
def save(p,lines):p.write_text('\n'.join(lines).rstrip()+'\n',encoding='utf8',newline='\n')
def streak(x):
    runs=[];start=None
    for i,yes in enumerate(itertools.chain(x,[False])):
        if yes and start is None:start=i
        if not yes and start is not None:runs.append([start,i-start]);start=None
    return dict(n=len(runs),longest=max(runs,key=lambda v:v[1],default=None),first=runs[:3])
def score(t):
    nz=np.array(t['hits'])>0
    return dict(quality=sum(t['credit'])/sum(t['hits']) if sum(t['hits']) else None,
        passFrames=sum(r is not None and r>=.95 for r in t['ratio']),valid=int(nz.sum()),
        gate=next((i for i,x in enumerate(t['unsafe']) if not x),None),
        hold=streak(t['unsafe']),relapse=streak(t['relapse']),busy=streak(t['worked']),pending=streak(t['pendingSurface']),
        missing=streak(t['collisionWait']),overflow=streak(t['discarded']),pushback=streak(t['queued']),
        globalClear=min(t['clear']),firstCold=sum(t['unsafe'])-sum(t['relapse']),
        ioBlocked=sum(bool(q and full and not active) for q,full,active in zip(t['queued'],t['victimTests'] if 'victimTests' in t else [0]*len(nz),t['inFlight'])))
def concat(items):
    return {k:np.concatenate([q.get(k,np.zeros(len(q['hits']))) for q in items]) for k in set().union(*(q.keys() for q in items)) if k!='ratio'}
def summary3(t):
    result={k:seq(x)for k,x in t.items() if k!='ratio'}
    t={k:np.asarray(t[k])for k in ('scheduled','worked','blendVertices','surfaceBytes','packBytes','triangles')}
    for k in ('blendVertices','surfaceBytes','packBytes','triangles'):
        x=t[k]
        result[k+'Pairs']=seq(x[:-1]+x[1:])
        for label,mask in [('On',t['scheduled']),('Off',1-t['scheduled']),('Actual',t['worked']),('Idle',1-t['worked'])]:
            result[k+label]=seq(x[mask!=0])
    return result
def validate(baseline,rt):
    ref=read(B/'results/dense'/(oldname(finalist('belt',rt))+'.json.gz'))
    for k in ('hits','credit','built','settled','missingData','incomplete','tooCoarse','edgeMax','near','native','ratio'):
        assert baseline['trace'][k]==[z[k]for z in ref['samples']],(rt,k)
    for saved,actual in zip(ref['events'],baseline['events']):
        for k in ('start','end','label','at30','credit','through','last'):assert saved[k]==actual[k],(rt,k,saved,actual)
def result(out,partial=False):
    inventory={};route_rows=[];roll={};vectors={};events=[];detail=[];pressure=[]
    for arm in ARMS:
        main=[];central=[];vector=[];classes=[]
        for rt,kw in matrix3():
            c=variant(arm,rt,**kw);label=spool(arm,c)
            if not (out/'raw'/(label+'.json.gz')).exists() and partial:continue
            record=pull(out,arm,rt,**kw);t=record['trace'];n=len(t['hits'])
            assert all(len(a)==n for a in t.values())
            assert not sum(t['streammissing']) and not sum(t['overflow'])
            assert sum(t['streamextra'])==sum(t.get('verifiedExtra',[])) and max(t.get('contactGap',[0]))<=.0001
            assert max(t['triangles'])<=c['ceiling'] and max(t['usedBytes'])<=record['memory']['full']<=4499327
            assert np.all(np.array(t['records'])==3*np.array(t['triangles']))
            assert np.all(np.array(t['packBytes'])==96*np.array(t['triangles']))
            assert max(t['newWrites'])<=972 and max(t['edgeMax'])<=.001 and max(t['gridErr'])<=1e-4
            if c['delay']:
                base=pull(out,arm,rt)['trace']
                for k in base:
                    if k not in ('stall','bankLag'):assert base[k]==t[k],(k,rt,arm)
            if c['cadence']==2:
                baseline=pull(out,arm[0]+'1',rt,**kw)['trace']
                for k in ('requestedSplits','active','reads','bytes','resident','pins','newWrites','phaseReads','collisionWait','pendingSurface','completed','changedDecision'):
                    if k!='phaseReads':assert t[k]==baseline[k],(k,rt,arm)
            s=score(t);inventory[label]=dict(id=record['id'],sha256=sha(out/'raw'/(label+'.json.gz')),
                 summary=s,metrics=summary3(t),events=record['events'],memory=record['memory'],end=record['finalIO'],
                 rss=record['rss'],inspect=record['inspectSeconds'])
            mode=not c['delay'] and c['ceiling']==7168
            regular=mode and c['radius']==4096 and c['io']==('slow' if rt=='stress' else 'disc')
            if regular:central.append(t)
            if mode:classes.append(t)
            row=[label,n,pct(s['quality']),s['passFrames'],s['valid'],number(s['gate']),sum(t['relapse']),sum(t['collisionWait']),
                max(t['triangles']),max(t['storedTriangles']),max(t['blendVertices']),sum(t['reads']),sum(t['bytes']),
                max(t['usedBytes']),record['memory']['full'],sum(v>0 for v in t['discarded']),sum(t['stall'])]
            route_rows.append(row)
            if not mode:pressure.append(row)
            for e in record['events']:
                worst=e['worst'] or [None,None]
                detail.append([label,e['label'],e['start'],e['end'],pct(e['at30']),number(e['credit']),number(e['through']),
                            number(e['firstSafe']),e['failSafe'],pct(worst[0]),number(worst[1])])
            if regular and rt in P['suite']:
                if arm=='B1':validate(record,rt)
                main.append(t)
                for e in record['events']:
                    i=e['start']+30
                    vector.append(dict(rt=rt,frame=i,**e,pass30=e['at30']>=.95,hold=e['through'] is not None and e['through']<=30,
                        credited=t['credit'][i],hits=t['hits'][i],pending=t['pendingSurface'][i],motion=t['shownActive'][i],
                        why=record['causes'][str(i)]['primary']))
        assert len(vector)==32
        vectors[arm]=vector
        roll[arm]={}
        for tag,group in [('history',main),('core',central),('ordinaryLimits',classes)]:
            # Do not introduce pairs at the junction between unrelated trajectories.
            c=concat(group);stats=summary3(c)
            for k in ('blendVertices','surfaceBytes','packBytes','triangles'):
                stats[k+'Pairs']=seq(np.concatenate([np.add(a[k][:-1],a[k][1:]) for a in group]))
            roll[arm][tag]=dict(metrics=stats,quality=float(c['credit'].sum()/c['hits'].sum()),
                runLengths=[len(t['hits'])for t in group])
        print(arm,'events',sum(e['pass30'] for e in vector),sum(e['hold'] for e in vector),'cases',len(classes),flush=True)
    data=dict(cases=inventory,vectors=vectors,roll=roll,order='n sum mean p50 p95 p99 max firstMaxIndex',partial=partial,code=sourceid())
    path=Path(os.environ['TMP'])/'partial3.json.gz' if partial else out/'metrics.json.gz'
    dump(path,data)
    if partial:return
    assert len(inventory)==len(ARMS)*len(list(matrix3()))
    headers='Case Frames Credit% Pass Valid Gate Relapse NoCollision SentMax StoredMax WritesMax Reads Bytes UsedMax Reserved Fallback Stall'.split()
    save(out/'CASES.md',['# Full case index','','Gate is the first safe frame. Relapse counts locked ticks after it. Stall uses model display intervals. Pass and valid count frames with reference hits. Stored is before clipping for the published cover. Fallback counts unpublished attempts replaced in the same bank.','',
        *tables('## Baseline and final trial',headers,route_rows)])
    save(out/'WINDOWS.md',['# Exposure windows','','End is exclusive. First, held, safe and worst time are offsets in ticks. Worst covers the suffix beginning at the deadline. The gate never changes the raw camera sequence. A dash means no valid result in that window.','',
        *tables('## All windows','Case Event Start End +30% First Held Safe Locked Worst% At'.split(),detail)])
    threshold=read(out/'film/thresholds.json.gz')
    for j in range(32):
        e=vectors['B1'][j];row=[e['rt'],e['frame'],e['label']]
        for arm in ARMS:
            m=vectors[arm][j]
            r=threshold[arm+'-'+e['rt']]['samples'][str(e['frame'])]['ratio']
            row.append(pct(m['at30'])+' / '+pct(r)+' '+('✓' if m['hold'] else ''))
        events.append(row)
    save(out/'EVENTS.md',['# Historical event vector','','Each cell gives percent at 48 and 144 rays per side on the identical deadline. A check means sustained at 48 from +30 through the end. B uses the Stage 2 belt. F is the selected combination. The suffixes are M1, M2 offset zero and M2 offset one.','',
        *tables('## All 32 events',['Route','Frame','Event',*ARMS],events)])
if __name__=='__main__':result(Path(sys.argv[1]),'--partial' in sys.argv)
