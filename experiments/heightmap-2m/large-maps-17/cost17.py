"""Independent populations, paired frame costs, waits and optical accounting."""
import hashlib,struct,sys,collections,json,re
from itertools import groupby
import numpy as np
from matrix17 import PARENT,TIMED,ORACLE,PROOF,plan,medium,WORK,RESULTS,read_json,save,ready,rollup16
from lab16 import read,MS,GAME,NONE,sha
from stats16 import companion
from rollup16 import series

OUT=RESULTS/'tables'
MAIN=rollup16.TIMED
CYCLES='service interval choose io publish bake pack contact begin uv send drain finish align finishWait actorTicks objectTicks modelSend'.split()
QUANTITIES='moved asked reason resident n tri pressure heap bytesGS clip actors submitted decor n0 n1 n2'.split()
KEYS=['k','stage','scene','miss','reads','installed','bytes','evicts','cross','busy','denied','block','new']+CYCLES+QUANTITIES
def sc(s):return KEYS.index(s)
def digest(b):return hashlib.blake2b(b,digest_size=16).digest()
def row_values(r,stage,active,transitions):
    lost=max(0,round(r['interval']/MS/GAME)-1) if r['k'] else 0
    reading=r['start']!=NONE
    return [r['k'],stage,active,lost,int(reading),int(r['done']!=NONE),r['bytes'] if reading else 0,
            int(r['evicted']!=NONE),int(r['k'] in transitions),int(r['busy']!=NONE),
            int(bool(r['asked']) and not r['moved']),r['blocked'],r['new'],
            *[r[k]/MS for k in CYCLES],*[r.get(k,0) for k in QUANTITIES]]

def fingerprints(rows,side):
    view='x z eye h yaw pitch vx vz'.split()
    rider='px pz heading actorY clip sample phase dt actors'.split()
    fingerprints=[]
    for i,r in enumerate(rows):
        # The double conversion here is exact for all integer/float fields.
        c=struct.pack('<8d',*[r[k] for k in view])
        p=struct.pack('<9d',*[r[k] for k in rider])
        # Long flight timing is dense, but the original logger records full
        # cuts at admissions, turns, installs and periodic checkpoints only.
        g=(struct.pack('<5I',*[r[k] for k in ('n','cap','tri','pressure','kept')])+r['active'].tobytes()
           if 'active' in r else None)
        planned=r['plan'].tobytes() if 'plan' in r else None
        towns=bytes(v for pair in sorted(side['history'][i].items()) for v in pair) if side else b''
        fingerprints.append([digest(field) if field is not None else bytes(16) for field in (c,p,g,planned,towns)])
    return np.array(fingerprints,dtype='V16')

def at(a,l):
    p=OUT/'steps'/a/(l+'.npz')
    with np.load(p,allow_pickle=False) as data:return data['data'],data['keys']

def check_one(a,l):
    p=RESULTS/a/l
    out=OUT/'steps'/a/(l+'.npz')
    leaf=out.with_suffix('.json')
    receipt=read_json(RESULTS/'stats16'/a/(l+'.json'))
    if leaf.is_file() and out.is_file() and read_json(leaf)['trace']==receipt['trace']:return read_json(leaf)
    meta,tail,rows=read(p)
    job=read_json(p/'run.json')
    b=read_json(p.parent/'build.json')
    assert job['elf']==b['elf'] and job['hostfs'] and '-elf' in job['flags']
    c=[int(s) for s in job['config'].split()]
    assert c[1:3]==[7168,1] and c[5]==0 and c[-1]==0 and b['logger']==1 and not b['validation']
    assert meta['height']==meta['width']==448 and meta['slots']==51*16960
    assert job['speed']['EECycleRate']==job['speed']['EECycleSkip']=='0' and job['speed']['fastCDVD']=='false'
    assert sha(p/'H6.bin.gz')==receipt['trace']
    assert not (receipt['reduced'] or receipt['dropped'])
    assert len(rows)==len(range(meta['prepare']+meta['frames']))
    side=companion(p,rows,True)
    transitions={x[0] for x in side['switches']} if side else set()
    values=[];events=[]
    novel=medium(a)!='base'
    origin=rows[0]['firstFlip']/MS
    # Stage 0 is fixed preroll. Stage 1 is the real panel after preroll.
    # Stage 2 stays visible in the absolute service aggregate.
    for i,r in enumerate(rows):
        assert i==r['k'] and r['tri']<=r['cap']<=7168 and r['resident']<=51 and r['n']<=192
        if novel and r['start']!=NONE:assert r['bytes']==18432
        stage=0 if i<meta['prepare'] else 1 if r['screen']&1 else 2
        eligible=stage==2 and (meta['route']<59 or i>=150)
        v=row_values(r,stage,int(eligible),transitions)
        values.append(v)
        if r['service']>MS*(GAME if c[7] else 10) or r['align']>MS*2 or v[3]:
            events.append(dict(k=i,section=('preroll','panel','visible')[stage],lost=v[3],
               **{k:r[k]/MS for k in ('service','interval','io','pack','bake','send','drain','finish','align','finishWait','modelSend')},
               **{k:r[k] for k in ('pressure','tri','decor','submitted','px','pz','resident','start','done','reason')}))
    data=np.asarray(values,dtype=np.float64)
    keys=fingerprints(rows,side)
    out.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(out,data=data,keys=keys)
    first=next((r['k'] for r in rows if not r['screen']&1),None)
    r=dict(trace=receipt['trace'],config=job['config'],profile=job['profile'],disc=job['disc'],
        elf=job['elf'],application=job['application'],firmware=job['bios'],route=meta['route'],
        parts=c[7],steps=len(rows),startFlip=origin,mount=meta['mount']/MS,firstVisible=first,
        switches=receipt.get('switches',0),reduced=receipt['reduced'],dropped=receipt['dropped'],
        countEvents=len(events),peakHeap=tail['heap'],stack=tail['stack'])
    if novel:
        log=p/'H17.log'
        raw=log.read_text() if log.exists() else (WORK/'runs'/a/l/'emulog.txt').read_text(errors='replace')
        m=re.search(r'mips=(\d+) resident=(\d+)',raw)
        if m:
            r.update(mips=int(m[1]),mipResident=int(m[2]))
            assert r['mipResident'] and (r['mips'] or a=='flat17')
        m=re.search(r'refreshed=(\d+)',raw)
        if m:r.update(bounds=int(m[1]))
    for pop,mask in [('all',np.ones(len(rows),bool)),('visible',data[:,1]==2)]:
        ref=receipt['pop'][pop];x=data[mask]
        assert ref['n']==len(x)
        if not len(x):continue
        for k in ['service','align','finish','pack','io']:
            assert abs(float(x[:,sc(k)].mean())-ref[k]['mean'])<1e-8
        assert ref['lost']==x[:,3].sum() and ref['readBytes']==x[:,6].sum()
    save(out.with_suffix('.incidents.json'),events)
    save(leaf,r)
    return r

def aggregate(x):
    if not len(x):return {'n':0}
    service=x[:,sc('service')]
    m=x.mean(axis=0);p95,p99=np.percentile(x,[95,99],axis=0);top=x.max(axis=0)
    late=service>GAME
    def total(k):return int(x[:,sc(k)].sum())
    info=dict(n=len(x),mean=float(service.mean()),p95=float(p95[sc('service')]),
      p99=float(p99[sc('service')]),peak=float(service.max()),over10=int((service>10).sum()),late=int(late.sum()),
      lost=total('miss'),overAlignment2=int((x[:,sc('align')]>2).sum()),reads=total('reads'),installs=total('installed'),
      readBytes=total('bytes'),evicts=total('evicts'),denied=total('denied'),blocked=total('block'),busy=total('busy'),
      metres=float(x[:,sc('moved')].sum()),pressure=int((x[:,sc('pressure')]>0).sum()),cross=total('cross'))
    for k in CYCLES[1:]+['n','tri','resident','decor','submitted','n0','n1','n2','heap','bytesGS']:
        for name,val in [('Mean',m),('P95',p95),('P99',p99),('Max',top)]:
            info[k+name]=float(val[sc(k)])
    return info

def route(l):
    return l.split('_')[0].split('-q')[0].replace('-case','')

def price(group,a,l,b):
    # Pair only exact frame numbers with identical camera, character, actual
    # and requested cuts, site identifiers and levels. Never use these
    # filters to discard incidents from either absolute distribution.
    x,i=at(a,l);y,j=at(b,l)
    n=min(len(x),len(y))
    both=(x[:n,2]==1)&(y[:n,2]==1)
    eq=(i[:n]==j[:n])
    row=dict(group=group,reference=a,arm=b,label=l,route=route(l),parts=int(l[-1]),
             baseline=int(x[:,2].sum()),candidate=int(y[:,2].sum()),both=int(both.sum()))
    zero=np.void(bytes(16))
    evidence=(i[:n,2]!=zero)&(j[:n,2]!=zero)
    row['missingCut']=int((both&~evidence).sum())
    valid=both&evidence
    for col,name in enumerate(('camera','rider','geometry','request','towns')):
        subset=both&evidence if col in (2,3) else both
        row[name+'Mismatch']=int((subset&~eq[:,col]).sum())
        valid&=eq[:,col]
    row['matched']=int(valid.sum())
    if not valid.any():return row,None,None
    u=x[:n][valid];v=y[:n][valid]
    for part in ('service','align','send','io','uv','pack','bake','contact','objectTicks','actorTicks','finish'):
        A=u[:,sc(part)];B=v[:,sc(part)]
        row[part+'A']=float(A.mean());row[part+'B']=float(B.mean())
        row[part+'Delta']=float((B-A).mean())
    for i,f in ((95,'p95'),(99,'p99'),(100,'max')):
        A=u[:,sc('service')];B=v[:,sc('service')]
        row[f+'A']=float(np.percentile(A,i));row[f+'B']=float(np.percentile(B,i))
        row[f+'Delta']=row[f+'B']-row[f+'A']
        row[f+'OfDifference']=float(np.percentile(B-A,i))
    return row,u,v

def process(groups=TIMED,strict=True):
    OUT.mkdir(exist_ok=True,parents=True)
    records={};incidents=[];routecost=[];matches=[];active=collections.defaultdict(list)
    for g,a,l in plan(groups):
        if not ready(a,l):
            if strict:raise FileNotFoundError((a,l))
            continue
        r=check_one(a,l)
        records[a,l]=r
        x,_=at(a,l)
        side='C16b' if medium(a)=='base' else 'C17'
        key=dict(group=g,edition=side,arm=a,label=l,route=route(l),parts=r['parts'])
        for name,mask in [('all',np.ones(len(x),bool)),('preroll',x[:,1]==0),('panel',x[:,1]==1),
                          ('visible',x[:,1]==2),('route',x[:,2]==1),('moving',(x[:,1]==2)&(x[:,sc('moved')]>0))]:
            if mask.any():routecost.append(dict(**key,pop=name,**aggregate(x[mask])))
        events=read_json(OUT/'steps'/a/(l+'.incidents.json'))
        incidents.extend(dict(**key,**t) for t in events)
        if g=='ablate':continue
        if g in MAIN and r['parts']==3:
            active['main',side].append(x[x[:,1]==2])
            active['moving',side].append(x[(x[:,1]==2)&(x[:,sc('moved')]>0)])
            active['preroll',side].append(x[x[:,1]==0])
            active['panel',side].append(x[x[:,1]==1])
            active['pressureFull',side].append(x[(x[:,1]==2)&(x[:,sc('pressure')]>0)])
        if g in ('world','short','dvd') and r['parts']==3 and not l.startswith('nw-'):
            active['representativeAll',side].append(x[x[:,1]==2])
        if g=='regions':active['regional',side].append(x[x[:,1]==2])
        if r['parts']==0:
            active['terrain',side].append(x[x[:,1]==2])
            active['pressureTerrain',side].append(x[(x[:,1]==2)&(x[:,sc('pressure')]>0)])
        if r['parts'] in (0,3) and (l.startswith('nw-') or l.startswith('speed') or l.startswith('dense')):
            active[route(l)+'-'+str(r['parts']),side].append(x[x[:,2]==1])
    for g,a,l in plan(groups):
        if (a,l) not in records:continue
        b=PARENT.get(a) if g!='regions' else ('light17' if a=='control17' else None)
        if not b or (b,l) not in records:continue
        for key in ('config','profile','application','firmware'):
            assert records[a,l][key]==records[b,l][key],(a,b,l,key)
        rec,x,y=price(g,a,l,b)
        matches.append(rec)
        if x is None:continue
        if g in MAIN and l.endswith('_3'):
            active['mainMatched','C16b'].append(x);active['mainMatched','C17'].append(y)
        if g in ('short','dvd','world') and l.endswith('_3') and not l.startswith('nw-'):
            active['representative','C16b'].append(x);active['representative','C17'].append(y)
        if l.endswith(('_0','_3')):
            for side,data in [('C16b',x),('C17',y)]:
                active[route(l)+'Matched-'+l[-1],side].append(data)
                pressure=data[:,sc('pressure')]>0
                if pressure.any():active['loadedMatched-'+l[-1],side].append(data[pressure])
    if 'ablate' in groups:
        for _,a,l in plan(('ablate',)):
            if (a,l) not in records:continue
            base='X17' if route(l) in ('walkway','dense','soar') else 'C17'
            if (base,l) not in records:continue
            rec,x,y=price('ablate',a,l,base)
            matches.append(rec)
            if x is not None:
                active['control-'+a+'-'+l[-1],a].append(x)
                active['control-'+a+'-'+l[-1],'C17'].append(y)
    summary={}
    for (name,side),lst in active.items():
        total=np.concatenate(lst)
        summary.setdefault(name,{})[side]=aggregate(total)
    save(OUT/'distributions.json',summary)
    save(OUT/'measurements.json',{a+'/'+l:r for (a,l),r in records.items()})
    save(OUT/'steps.json',dict(columns=KEYS,stages=['Preroll','Panel','Visible'],
        scene='Visible, after the 150-step launch hold for village and light tours',
        fingerprints=['camera','rider','post-budget inputs','requested cut','site and level map']))
    for filename,items in [('populations',routecost),('incidents',incidents),('paired',matches)]:
        if items:series(OUT/(filename+'.csv'),items)
    print('Service',len(records),'pairs',len(matches),'events',len(incidents),flush=True)
    for name in ('main','representative','speed20Matched-3','speed40Matched-3','denseMatched-3','terrain'):
        if name in summary:
            for a,r in summary[name].items():print(name,a,*[round(r[k],4) for k in ('n','mean','p95','p99','peak','over10','late','lost')])

def geometry(groups=ORACLE,strict=True):
    quality=[];arrivals=[];streams=[];totals=collections.defaultdict(collections.Counter)
    OUT.mkdir(exist_ok=True,parents=True)
    for g,a,l in plan(groups):
        verified=RESULTS/'verified17'/a/(l+'.json')
        if not verified.exists():
            if strict:raise FileNotFoundError(verified)
            continue
        q,s,t,stats=(read_json(RESULTS/d/a/(l+'.json')) for d in ('quality13','stream13','timing14','stats16'))
        assert q['source']==t['source']==stats['trace']==read_json(verified)['trace']
        treatment='C16b' if medium(a)=='base' else 'C17'
        key=dict(group=g,edition=treatment,arm=a,label=l,route=route(l),parts=int(l[-1]))
        pop=stats['pop']['visible']
        v=t['groups']['visible']['service']
        assert pop['n']==v['n']
        if pop['n']:
            assert pop['lost']==v['lost'] and pop['late' if key['parts'] else 'over10']==v['over']
            for f in ('mean','p95','p99','peak'):assert abs(v[f]-pop['service'][f])<1e-8
        allrows=stats['pop']['all']
        assert allrows['reads']==s['stats'].get('issues',0) and allrows['readBytes']==s['bytesIssued']
        for name in ('shown','moving','panel','preparation','last256'):
            h=q['frames'][name];m=q['M1'][name]
            if not (h['passed'] or h['failed'] or h['na']):continue
            quality.append(dict(**key,pop=name,passed=h['passed'],failed=h['failed'],na=h['na'],longest=h['longest'],
                rays=h['hits'],correct=h['correct'],otherM1Passed=m['passed'],otherM1Failed=m['failed'],
                witnesses=q['witnessTriangles'],maxContact=q['maxContact'],maxSeam=q['maxSeam'],maxY=q['maxHeightWitness'],
                **h['badCauses']))
            if name=='shown' and g in MAIN and key['parts']==3:
                totals[treatment].update({k:h[k] for k in ('passed','failed','na','hits','correct')})
        for i,e in enumerate(q['entry']):
            item=dict(**key,start=e['start'],phase='startup' if not i else 'relocation',request=e['requestMainMs'])
            for k in ('ready','reveal','firstG95','accepted'):
                step=e.get(k)
                item[k+'Step']=step[0] if step else None
                item[k+'Ms']=step[1] if step else None
                item[k+'SinceRequestMs']=step[1]-e['requestMainMs'] if step else None
            arrivals.append(item)
        streams.append(dict(**key,**s['stats'],bytesIssued=s['bytesIssued'],bytesInstalled=s['bytesInstalled'],
             bytesAtCompletedPoll=s['bytesAtCompletedPoll'],payload=s['bytesRequestedPayload'],returns=len(s['reread']),
             longestWant=s['longestUnmetWant'],maxWaiting=s['maxWaiting'],peakSlots=s['maxSlots'],
             remaining=s['terminal']['missing'],pending=s['terminal']['inFlight']))
    for name,rows in [('quality',quality),('arrival',arrivals),('stream',streams)]:
        if rows:series(OUT/(name+'.csv'),rows)
    save(OUT/'G95.json',totals)
    print('G95',dict(totals),flush=True)
if __name__=='__main__':
    args=[x for x in sys.argv[1:] if not x.startswith('--')]
    strict='--partial' not in sys.argv
    if '--quality' in sys.argv:geometry(args or ORACLE,strict)
    else:process(args or TIMED+('ablate',),strict)
