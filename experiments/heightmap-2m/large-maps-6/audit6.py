"""Verify DVD contents, publication/ownership and accepted movement. Report empirical latencies."""
from report6 import *
from campaign6 import sha,names,CASES
from deferred6 import TESTS
from functools import lru_cache
from collections import defaultdict
@lru_cache(maxsize=1)
def pages(src):return np.memmap(src/'pages64.bin','<u4','r')
@lru_cache(maxsize=2048)
def payload(src,key):
    level=key>>24;x=(key>>12)&4095;z=key&4095
    dim=256>>level
    assert 0<=level<=6 and 0<=x<dim and 0<=z<dim
    index=sum((256>>i)**2 for i in range(level))+z*dim+x
    f=pages(src)[4240*index:4240*(index+1)]
    assert int(f[2])==(level<<24)+(z<<12)+x and int(f[3])==1
    h=2166136261
    for b in f[4:4229].tolist():h=(h^b)*16777619&NONE
    return h
def brief(seq):
    if not seq:return dict(n=0)
    return dict(n=len(seq),mean=float(np.mean(seq)),p95=float(np.percentile(seq,95)),max=max(seq))
def step(r):return r['ms']-r['whole']/MS
def io_time(r):return step(r)+(r['control']+r['choose']+r['io'])/MS
def check(src,m,t,rows):
    slot=[NONE]*51;gen=[0]*51;pin={};seen=set();request=None;latest={};records=[]
    previous=None;worst=0.;clear=1000.;requests={};abandons=0;last=0
    for r in rows:
        k=r['k'];pos=(r['x'],r['z'])
        if previous is not None and not r['jump']:assert previous==pos,(k,pos,previous)
        assert r['reason']&~63==0 and 0<=r['new']<=12
        if not r['reason']:
            gap=max(abs(r['visible']-r['ground']),abs(r['nextGround']-r['nextVisible']))
            margin=min(r['eye']-r['visible'],r['nextGround']+r['h']-r['nextVisible'])
            assert math.isfinite(gap) and gap<=.25 and margin>=.1 and r['asked']==r['moved']
            worst=max(worst,gap);clear=min(clear,margin)
            previous=(r['nx'],r['nz'])
        else:
            assert r['moved']==0
            previous=pos
        if r['jump']:requests.clear()
        if r['cancel']:
            assert request is not None;request['cancel']=k
        if r['late']or r['invalid']:
            if r['late']:assert 'cancel'in request
            if request is not None:
                request.update(end=k,endMs=io_time(r),state='late'if r['late']else 'error')
                request=None
        if r['done']!=NONE:
            a=r['slot'];key=r['done']
            assert request and key==request['page'] and request['start']<k and 'cancel'not in request
            assert key not in slot and 0<=a<51 and slot[a]==r['evicted'] and gen[a]+1==r['generation']
            assert pin.get(slot[a],-1)<=k
            assert payload(src,key)==r['hash'],(k,key)
            request.update(state='ready',end=k,endMs=io_time(r),generation=r['generation'],slot=a,
                evicted=slot[a],reload=key in seen,requested=requests.get(key,request['start']))
            latest.pop(slot[a],None);latest[key]=request;request=None;seen.add(key)
            slot[a]=key;gen[a]+=1
        assert r['resident']==51-slot.count(NONE)
        if r['start']!=NONE:
            assert request is None and r['start']not in slot
            request=dict(page=r['start'],start=k,startMs=io_time(r),state='open',bytes=r['bytes'])
            records.append(request)
        assert r['busy']==(NONE if request is None else request['page'])
        a=r['active'][:,0];p=r['plan'][:,0]
        def banks(a):
            return set((((a>>24)-2)<<24 | ((a>>3)&0x1ff000) | ((a>>3)&511)).tolist())
        active=banks(a);demand=banks(p)
        assert active<=latest.keys(),(k,active-latest.keys())
        assert not len(a)or (r['active'][:,1].min()>=1 and r['active'][:,1].max()<=16)
        # Reconstruct the demanded set, including current and forecast collision.
        def foot(x,z):return min(255,max(0,int(x)//128))*4096+min(255,max(0,int(z)//128))
        x,z=pos;demand.add(foot(x,z))
        if r['vx'] or r['vz']:demand.add(foot(x+.4*r['vx'],z+.4*r['vz']))
        elif x!=int(x)or z!=int(z):
            demand.update(foot(x+u,z+v)for u in (-.125,.125)for v in (-.125,.125))
        assert len(demand)==r['queued'] and len(demand-latest.keys())==r['missing'],(k,len(demand),r['queued'])
        for key in list(requests):
            if key not in demand or key in latest:
                if key not in demand and key not in latest:abandons+=1
                del requests[key]
        for key in demand-latest.keys():requests.setdefault(key,k)
        for key in active:
            pin[key]=k+4
            rec=latest[key]
            if 'used'not in rec:
                rec['used']=k;rec['usedMs']=io_time(r)+(r['publish']+r['bake'])/MS
    assert t['pending']==r['busy']
    ready=[q for q in records if q['state']=='ready']
    lat=[q['endMs']-q['startMs'] for q in ready]
    wait=[q['startMs']-step(rows[q['requested']]) for q in ready]
    delayed=[q['usedMs']-q['endMs']for q in ready if 'used'in q]
    assert all(t>=0 for t in lat+wait+delayed)
    meta=dict(pages=len(seen),loads=len(ready),reload=sum(q['reload'] for q in ready),evict=sum(q['evicted']!=NONE for q in ready),
              used=len(delayed),abandonedDemands=abandons,gap=worst,clear=clear,queue=brief(wait),latency=brief(lat),toBake=brief(delayed),
              issuedToBake=brief([q['usedMs']-q['startMs']for q in ready if 'used'in q]))
    return meta,records
def summarize(groups):
    rows=[r for g in groups for r in g]
    n=len(rows)
    def times(f):return [r[f]/MS for r in rows]
    metrics={f:brief(times(f))for f in 'control choose io publish bake pack contact begin uv send drain finish cpu end whole interval step'.split()}
    metrics['service']=stats([[r['service']/MS for r in g]for g in groups])
    over=[max(0,round(r['interval']/MS/(1001/60))-1)for r in rows]
    move=[r for r in rows if r['asked']>0]
    def held(r):return r['asked']>0 and r['reason']!=0
    ret=sum(sum(held(r)and not held(p) for p,r in zip(g,g[1:]))for g in groups)
    ioStarts=[(a,b)for g in groups for a,b in zip(g,g[1:]) if a['start']!=NONE]
    metrics.update(n=n,unique=len(groups[0]),reps=len(groups),simMs=sum(r['dt']*1000 for r in rows),
        requested=sum(r['asked']for r in move),moved=sum(r['moved']for r in move),
        blocked=sum(map(held,move)),waitMs=sum(r['dt']*1e3 for r in move if held(r)),returns=ret,
        blockedSpan=max((sum(1 for _ in g) for group in groups for k,g in itertools.groupby(group,key=held)if k),default=0),
        missed=sum(over),lateFrames=sum(v>0 for v in over),outside=brief([(b['step']-a['whole'])/MS for a,b in ioStarts]),
        perRun=[float(np.mean([r['service']/MS for r in g]))for g in groups],
        vertexBytes=sum(48*r['tri'] for r in rows),maxTri=max(r['tri'] for r in rows),meanTri=sum(r['tri']for r in rows)/n,
        pressure=sum(bool(r['pressure'])for r in rows),loading=sum(r['busy']!=NONE for r in rows),
        reads=sum(r['done']!=NONE for r in rows),evictions=sum(r['evicted']!=NONE for r in rows),
        new=sum(r['new']for r in rows),maxNew=max(r['new']for r in rows),peakHeap=max(r['heap']for r in rows),
        peakLive=max(r['live']for r in rows),peakBrk=max(r['brk']for r in rows),capacity=max(r['resident']for r in rows),
        triple=sum(r['busy']!=NONE and r['new']>0 and r['tri']>0 for r in rows),
        peakTriple=max((r['heap']for r in rows if r['busy']!=NONE and r['new']>0 and r['tri']>0),default=0),
        sums={f:sum(r[f] for r in rows) for f in 'bytes cancel late invalid blocked missing packets qwords unknown seq'.split()})
    return metrics

def benchmark(src):
    disc=json.loads((D/'game/disc.json').read_text())
    assert sha(src/'pages64.bin')==disc['files']['PAGES.BIN']['sha256']
    payloads={};reports={};trace={};latency={};laps=[];pairs={}
    lines=['# Native game service','','Primary timings use the same path with an extra 10 MiB diagnostic buffer (RAM logger). All bytes leave after the final flip. The shipping disc has no such buffer. Live logging writes HostFS after the flip. No warm-up rows enter gameplay results. Each repeat begins in a fresh emulator with empty slots. Route 7 uses a fixed input step, matched delivery holds and the same camera for color and texture. All other timed movement uses the measured guest step.','']
    lines+=table('Time through GS FINISH','Logger Route Steps Runs Mean P95 P99 Max >10 Share% Longest CPU End Interval MaxInterval Lost-refreshes Readies')
    details=table('Mean phase costs in ms','Logger Route Control Select DVD Publish Bake Pack Contact Begin UV Send Drain GS Service End Whole')
    residency=table('Requests and contact by launch, including preparation','Logger Run Distinct Reads Evictions Reloads Used Queue-ms Media-ms P95 Max ToBake-ms Gap-m Clear-m')
    motion=table('Movement after preparation, pooled','Logger Route Attempts-m Accepted-m Locked Wait-ms Relocks Longest Pressure New-grids Peak-slots')
    for folder,tests in [('deferred',TESTS),('runtime',names())]:
        groups=defaultdict(list)
        for test in tests:groups[test.split('-')[0]].append(test)
        for case,ordered in groups.items():
            runs=[];prep=[]
            for key in ordered:
                name=folder+'/'+key
                x=R/name;info=json.loads((x/'run.json').read_text())
                m,t,rows=read(x)
                arm='deferred'if folder=='deferred' else ('check'if m['check']else 'time')
                assert info['disc']==disc['sha256'] and info['elf']==sha(D/'game'/arm/'H6.elf')
                assert m['lba']==disc['files']['PAGES.BIN']['lba'] and info['config']==' '.join(map(str,CASES[case]))
                meta,req=check(src,m,t,rows);latency[name]=req
                z=rows[m['prepare']:];runs.append(z)
                if m['prepare']:prep.append(rows[:m['prepare']])
                obs=summarize([z])
                trace[name]=dict(meta=m,tail=t,hostSeconds=info['wallSeconds'],media=meta,controlled=obs,
                        preparationMs=step(z[0]) if m['prepare'] else 0,
                        firstReady=next((r['ms']for r in rows if r['done']!=NONE),None),
                        firstOpen=next((r['ms']for r in rows if not r['reason']),None),
                        full=next((r['ms']for r in rows if r['n']==192),None))
                row(residency,folder,key,meta['pages'],meta['loads'],meta['evict'],meta['reload'],meta['used'],
                    meta['queue'].get('mean'),meta['latency'].get('mean'),meta['latency'].get('p95'),meta['latency'].get('max'),
                    meta['toBake'].get('mean'),f"{meta['gap']:.6f}",meta['clear'])
                if case=='fault':assert obs['sums']['invalid'] and obs['sums']['late']and obs['sums']['cancel']and z[-1]['reason']==0
                if case=='pressure':assert z[214]['cap']==3000 and z[215]['cap']==7168 and z[214]['pressure']and not z[215]['pressure']
                if case=='traverse':assert obs['reads']>0 and obs['new']>0
                if case=='long':
                    assert meta['pages']>=153 and meta['evict']>0 and meta['reload']>0 and t['legs']>=6
                    for part in group(z,lambda r:r['legs']):
                        last=part[-1]
                        laps.append(dict(leg=last['legs'],frames=len(part),heap=last['heap'],live=last['live'],free=last['free'],
                            maxLive=max(r['live'] for r in part),brk=last['brk'],x=last['x'],z=last['z'],loads=sum(r['done']!=NONE for r in part),
                            evictions=sum(r['evicted']!=NONE for r in part),movement=sum(r['moved']for r in part),times=summarize([part])['service']))
                if case in ('color','texture','checkColor','checkTexture'):
                    def signature(q):
                        return (tuple(q[f]for f in 'x z eye h pitch yaw reason tri ready count done start pressure'.split() if f in q),
                                q['active'].tobytes(),q['plan'].tobytes(),q['crc'])
                    if 'olor'in case:pairs[folder,key.replace('Color','Texture').replace('color','texture')]=list(map(signature,rows))
                    else:assert pairs.pop((folder,key))==list(map(signature,rows)),name
            summary=summarize(runs)
            reports[folder+'/'+case]=dict(game=summary,warmup=summarize(prep)if prep else None)
            if case.startswith(('check','gs')):continue
            u=summary
            row(lines,folder,case,u['unique'],u['reps'],*timing(u['service']),u['cpu']['mean'],u['end']['mean'],u['interval']['mean'],u['interval']['max'],u['missed'],u['reads'])
            row(details,folder,case,*(u[k]['mean']for k in 'control choose io publish bake pack contact begin uv send drain finish service end whole'.split()))
            row(motion,folder,case,*(u[k] for k in 'requested moved blocked waitMs returns blockedSpan pressure new capacity'.split()))
    assert not pairs
    lines+=['','End includes present. Lost refreshes estimate the sum of rounded 1001/60 ms intervals less one per presentation, floored at zero. Service excludes waiting for the next presentation. Begin and input handling are included. P99 is withheld under 1,000 pooled measurements. Streaks stop at a repeat boundary. Warm-up, host seconds, queue lengths, read errors, pending demand, raw transfer bytes and timing by run are in B.json.','']
    lines+=details+['']+motion+['','Return counts exclude initial refusal. Trip lengths follow actual guest time. The same 800-input flight can cover different ground under a different logger. The long cache test uses live logging.','']+residency
    lines+=['','Queue goes from first observed demand to the accepted issue. Media ends at successful installation. ToBake is from that point to completion of the first grid pass referencing the generation. Contact-only pages may never feed a grid. Timestamps are bracketed at the end of DVD service, rounded by the polling interval. The event file records cancelled, superseded and still-open requests. In check and capture runs additional instrumentation invalidates clock comparisons.','']
    lines+=table('Long route, straight legs in order','Leg Frames End-X Ready Evict Live Free HeapHigh Brk PeakLive P95 Max')
    for q in laps:row(lines,*(q[k]for k in 'leg frames x loads evictions live free heap brk maxLive'.split()),q['times']['p95'],q['times']['max'])
    lines+=['']+table('Matched material costs after preparation','Path Steps Runs ST-ms Send-ms Service-ms Triangles XYZW-B/update STQ-B/update')
    for path in ('deferred','runtime'):
        for mat in ('color','texture'):
            q=reports[path+'/'+mat]['game'];size=q['vertexBytes']/q['n']
            row(lines,path+'-'+mat,q['unique'],q['reps'],q['uv']['mean'],q['send']['mean'],q['service']['mean'],q['meanTri'],size,size if mat=='texture'else 0)
    lines+=['','Commands counted only in the validation runs. Referenced bytes are the input streams, not a physical bus measurement. Clipping and repeated references need not transfer the exact same number of bytes.','']
    for case in ('checkColor','checkTexture'):
        q=reports['runtime/'+case]['game']
        assert q['sums']['unknown']==0
        lines.append(f"- {case} had {q['sums']['packets']:,} submissions and {q['sums']['qwords']:,} command qwords over {q['n']} controlled updates.")
    save('B.md',lines)
    data('B.json',dict(groups=reports,runs=trace,laps=laps))
    (R/'requests.json.gz').write_bytes(gzip.compress(json.dumps(latency,separators=(',',':')).encode(),mtime=0))
    for label in ('deferred/traverse','deferred/flight','runtime/long'):
        print(label,reports[label]['game']['service'])
if __name__=='__main__':benchmark(Path(sys.argv[1]))
