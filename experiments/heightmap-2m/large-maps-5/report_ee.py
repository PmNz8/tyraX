"""Build the native tables from the sealed console logs. Run after verify5."""
from verify5 import D, OLD, load, store, np, sha
from collections import Counter
import re
OUT=D/'results'
SCREEN=set(load(D/'plan.json')['screen'])
TICKS=294912
PHASES='choose publish bake pack cpu copy send drain finish service begin end present whole'.split()
def table(lines,header):
    lines.extend(['','| '+' | '.join(header)+' |','|'+'---|'*len(header)])
def row(lines,*items):
    lines.append('| '+' | '.join(map(str,items))+' |')
def write(name,lines):
    (OUT/name).write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
def data(key):
    if key=='archive':
        old=load(OLD/'results/ee/measure.json.gz')
        old['rows']=[dict(x,limit=3000 if x['name']=='cap' else 7168,group=0)for x in old['rows'] if x['arm']=='C1']
        return old
    folder=OUT/'reserve' if '-long-' in key else OUT
    return load(folder/'native'/key/'measure.json.gz')
def measures(r,k):
    vals=np.array([v[k]for v in r])/TICKS
    rep=[np.mean([v[k]for v in r if v['pass']==j])/TICKS for j in (2,3,4)]
    assert len(set(Counter(v['pass']for v in r).values()))==1
    worst=r[int(np.argmax(vals))]
    return dict(n=len(vals),mean=float(vals.mean()),median=float(np.median(vals)),p95=float(np.percentile(vals,95)),
                p99=float(np.percentile(vals,99)),peak=float(vals.max()),sd=float(vals.std()),repeats=list(map(float,rep)),
                spread=float(max(rep)-min(rep)),over=int(sum(vals>10)),worst=[worst[x]for x in ['name','frame','pass']])
def groups(r):
    yield 'all',r
    yield 'screen',[x for x in r if x['name'] in SCREEN]
    if len(r)>=33*(3 if r[0]['pass'] else 1):
        yield 'old33',[x for x in r if not x['group']]
    if len(r)>=53*(3 if r[0]['pass'] else 1):
        yield 'short53',[x for x in r if x['group']<2]
    for cap in (7168,4500,3000):
        for label,f in [('old',lambda x:x['group']==0),('short',lambda x:x['group']<2),
                        ('screen',lambda x:x['name'] in SCREEN),('continuous',lambda x:x['group']==2)]:
            yield f'{label}-{cap}',[x for x in r if f(x) and x['limit']==cap]
    for k in dict.fromkeys(x['name'] for x in r):
        q=[x for x in r if x['name']==k]
        yield k,q
        if q[0]['group']==2:
            yield k+'-cold',[x for x in q if x['frame']<30]
            yield k+'-later',[x for x in q if x['frame']>=30]
        if k=='recovery':
            for a,b in [(0,52),(52,146),(146,361)]:
                yield f'recovery-{a}-{b-1}',[x for x in q if a<=x['frame']<b]
def timing():
    entries={'C1':'archive','C':'C-short-time','M':'M-screen-time','L':'L-short-time'}
    for k in ['V','R','P','D1','Float','D2']:
        entries[k+'-screen']=k+'-screen-time'
    entries.update(D1='D1-short-time',Float='Float-short-time',D2='D2-all-time',valley='D2-long-time')
    doc=['# Native measurements','',
         'PCSX2 2.8.2, R5900 Count / 294912 in modeled ms. One equal weight per non-seed tick per scored pass (2–4). Pass 1 is warm-up. Source-cold ticks recur on every pass. Seed reconstruction is outside scoring. Each group is evaluated independently. Do not combine overlapping groups. C1 is the stage 4 archive. C is the new counter-on control. D2-screen predates the envelope fix. Float fails qualification. Valley uses frozen D2 on separate input.','',
         'Service is selection through queue drain and GS FINISH. Whole adds Begin and End. Present is contained within End. Copy includes an empty timestamp boundary on direct banks. Each CPU interval runs through contact and bank preparation. Read [full distributions](distributions.json.gz) for per-phase means, medians, population deviations, P95/P99, peaks, repeat means, worst ticks and counts. [Validation workload](WORK.md) is separate.']
    table(doc,['Build','Group','N',*PHASES])
    dist={};tail=['# Distribution of terrain service','',
        'Each row uses three scored passes. Linear sample percentiles of the measured interval, independent of component percentiles. Worst identifies tape, logical tick and pass. The last column counts service samples above 10 ms.']
    table(tail,['Build','Group','N','CPU range of means','Service range of means','Median','P95','P99','Peak','Worst','>10'])
    for k,src in entries.items():
        raw=data(src)['rows'];dist[k]={}
        for label,r in groups([x for x in raw if x['pass']>=2]):
            if not r:continue
            phases={f:measures(r,f)for f in PHASES}
            dist[k][label]=phases
            s=phases['service']
            row(doc,k,label,len(r),*[f"{phases[f]['mean']:.4f}" for f in PHASES])
            def interval(v):return f"{min(v['repeats']):.4f}–{max(v['repeats']):.4f}"
            row(tail,k,label,len(r),interval(phases['cpu']),interval(s),
                *[f"{s[f]:.4f}" for f in ('median','p95','p99','peak')],'/'.join(map(str,s['worst'])),s['over'])
    store(OUT/'distributions.json.gz',dist)
    steps=['# Matched comparisons','',
        'Positive savings in modeled ms. Groups use identical tick lists, with one warm-up and three measured repetitions per executable. A reduction must exceed the larger within-build range of repeat means and have disjoint ranges. Overlap or a smaller difference remains unresolved. The last screen-to-final comparison changes the preceding run mix and layout too. Treat it as a robustness check.']
    table(steps,['From','To','Group','Phase','Before','After','Saving','Range A','Range B','Result'])
    for a,b in [('C1','C'),('C','M'),('M','L'),('C','L'),('L','V-screen'),('V-screen','R-screen'),
                ('R-screen','P-screen'),('P-screen','Float-screen'),('P-screen','D1-screen'),('D1-screen','D2-screen'),
                ('D2-screen','D2'),('L','D2'),('C1','D2'),('C','D2')]:
        for g in ['old33','screen','screen-7168','short-7168','cap','mid','still','near']:
            if not all(g in dist[t] for t in (a,b)):continue
            for f in ['bake','pack','copy','cpu','service']:
                x,y=dist[a][g][f],dist[b][g][f]
                if x['n']!=y['n']:continue
                savings=x['mean']-y['mean']
                spread=max(x['spread'],y['spread'])
                result='unresolved'
                if savings>spread and min(x['repeats'])>max(y['repeats']):result='lower'
                if savings<-spread and max(x['repeats'])<min(y['repeats']):result='higher'
                row(steps,a,b,g,f,*[f'{v:.5f}'for v in [x['mean'],y['mean'],savings,x['spread'],y['spread']]],result)
    write('EE.md',doc);write('TAIL.md',tail);write('DELTAS.md',steps)
    return dist

def workload():
    def span(p):return min(32,(int(p)+4096)//1024+1)-max(0,(int(p)-4096)//1024)
    rootsAt={(t['name'],x['frame']):span(x['pose'][0])*span(x['pose'][1])
             for t in load(D/'ee/replay.json.gz')['tapes'] for x in t['rows']}
    lines=['# Validation work','',
        'Totals on one instrumented pass. C also supplies the algorithmic workload for M and L. Visits include internal nodes, first writes, count traversals and the prefix index. For C derive visits from leaves and roots in the complete four-way forest. Detail cells include the first, dry/index and final tests. Plane counters change meaning at V, from FP64 cell tests to guarded FP32 plane tests. Fallback counts ambiguous XZ and 3D tests. Empty counts rejected nodes and first-time empty leaves in V and later. Reject counts masked cells of visited final leaves only.','',
        'Queries include table reads. Count walks exclude audit-only recounts. In D2 a reduced limit always builds one index and the compatibility rejection signal never counts as a discarded write. New is rebuilt grids, Y is updated height samples, seams are additional triangles. Commands and qwords come from the submit wrappers.']
    table(lines,'Build Group N Visits Tiles DetailCells Planes Fallback Empty Reuse Reject Full CountWalk Index Queries LostRecords New Y Projected Seams Tri Commands Qwords'.split())
    accuracy=['# Native validation by tape','',
        'Separate witness run. Errors are maxima in metres. Pad is the observed minimum distance from an active grid value to either rounded bound. Empty grids have no margin measurement. The construction allowance is 0.0005 m. The original maximum height error is 0.0001 m. All listed rows match publication, choices, phases, XZ, ordered count and the corresponding timing CRC. Float is disqualified by the extended comparison.']
    table(accuracy,'Build Tape Steps GridSamples Records GridY StreamY Low High Pad Contact Over Verdict'.split())
    for key in ['C-short','V-screen','R-screen','P-screen','Float-screen','D1-screen','D2-screen','D1-short','Float-short','D2-all','D2-long']:
        check=data(key+'-check');r=check['rows'];idx=key.startswith('D2')
        for label,samples in groups(r):
            if not samples:continue
            def total(k):return sum(x[k] for x in samples)
            indexes=sum(idx and x['limit']<7168 for x in samples)
            visits=total('visited')
            if key=='C-short':
                for x in samples:
                    roots=rootsAt[x['name'],x['frame']]
                    if x['discarded']:assert x['tiles']==roots+3*x['kept']
                    leaves=x['tiles']+x['dryTiles']+(roots+3*x['active'] if x['discarded'] else 0)
                    assert 0<roots<=81 and (4*leaves-roots*(x['attempts']+x['counts']))%3==0
                    visits+=(4*leaves-roots*(x['attempts']+x['counts']))//3
            row(lines,key,label,len(samples),visits,total('tiles'),total('firstCells')+total('cells')+total('countCells'),
                total('planes'),total('uncertain'),total('tileReject')if key!='C-short'else '—',total('reuse'),
                total('rejected'),total('attempts'),0 if indexes else total('counts'),indexes,total('counts'),
                3*sum(x['discarded']for x in samples if not idx or x['limit']==7168),
                *[total(k)for k in 'new writes projected seams tri packets qwords'.split()])
        for name in ['all',*dict.fromkeys(x['name']for x in r)]:
            tests=[t for t,q in zip(check['checks'],r,strict=True) if name=='all' or q['name']==name]
            peak=lambda k:max(t[k]for t in tests)
            pad=min(t['padding']for t in tests)
            over=sum(x['over']for x in tests)
            ok=max(peak('grid'),peak('stream'),peak('contact'))<=.0001 and not over
            assert ok or key.startswith('Float')
            row(accuracy,key,name,len(tests),sum(t['vertices']for t in tests),sum(t['records']for t in tests),
                *[f'{peak(k):.9g}'for k in ('grid','stream','lo','hi')],f'{pad:.9g}' if pad!=1 else '—',
                f"{peak('contact'):.9g}",over,'PASS' if ok else 'FAIL')
    write('WORK.md',lines);write('ACCURACY.md',accuracy)
def resources():
    lines=['# Memory and linked code','',
        'Bytes. Pool already includes both guarded banks, planner, grid descriptors, nodes, scratch and mask/index storage. Positions is a separate conversion array. Static is LOAD memory. Total is end break minus 0x100000 plus the SDK thread reservation of 131072. The 51-slot subtotal keeps the original fixed engine reservation and unit prices. Read the [ledger](../MEMORY.md) for additional stress estimates.']
    table(lines,'Build Pool Tiles Positions GridUsable Data51 WithEngine Replay Static HeapInit HeapPrepared HeapPeak EndBreak Total'.split())
    calls=['# Static call sites','',
        'Direct jal sites summed across emitted study functions and the guest sequence and links functions, including clones and inlining. Counts are not execution frequencies. FP64 remains in camera setup, fallback, planning and contact. Raw disassembly examples, per-function sites, map excerpts and stack usage are in [audit.json](audit.json).']
    table(calls,['Build','Guest object without BSS or input','__fixsfdi','__floatdisf','__adddf3','__muldf3','__divdf3','add.s','mul.s'])
    for k,obj in load(OUT/'audit.json').items():
        counts=sum([Counter(v)for v in obj['sites'].values()],Counter())
        row(calls,k,obj['ownNonBssExcludingReplay'],*[counts[f]for f in '__fixsfdi __floatdisf __adddf3 __muldf3 __divdf3 add.s mul.s'.split()])
    for p in [*sorted((OUT/'native').iterdir()),*sorted((OUT/'reserve/native').iterdir())]:
        k=p.name;z=data(k);m=z['meta'];a=z['tail'];rec=load(p/'build.json')
        segment=next(x for x in rec['layout'].splitlines()if x.strip().startswith('LOAD')).split()
        static=int(segment[5],16)
        subtotal=sum(m[v]for v in 'pools vertices usable bags info paint color model'.split())+3*m['vec']+66564+51*17024
        row(lines,k,m['pools'],m['tiles'],m['vertices'],m['usable'],subtotal,subtotal+1710638,m['replay'],static,
            m['initialized'],m['prepared'],a[4],a[5],a[5]-1048576+131072)
    write('ALLOCATIONS.md',lines);write('SITES.md',calls)
if __name__=='__main__':
    timing();workload();resources()
