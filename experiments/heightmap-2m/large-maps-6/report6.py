"""Recompute the aggregate tables from immutable raw files, without an emulator."""
from trace6 import *
from collections import Counter
import math
R=D/'results'
def load(path):return json.loads(gzip.decompress(path.read_bytes()))
def stats(groups):
    v=[n for run in groups for n in run]
    if not v:return None
    over=lambda run:max((sum(1 for _ in g)for f,g in itertools.groupby(run,key=lambda x:x>10) if f),default=0)
    return dict(n=len(v),mean=float(np.mean(v)),p95=float(np.percentile(v,95)),p99=float(np.percentile(v,99)) if len(v)>=1000 and max(map(len,groups))>=300 else None,
        max=max(v),over=sum(x>10 for x in v),share=100*sum(x>10 for x in v)/len(v),streak=max(map(over,groups)))
def table(title,heads):
    keys=heads.split()
    return ['## '+title,'','| '+' | '.join(keys)+' |','|'+'---|'*len(keys)]
def row(out,*a):
    def fmt(x):return '—' if x is None else f'{x:.3f}' if isinstance(x,float)else str(x)
    out.append('| '+' | '.join(map(fmt,a))+' |')
def save(name,lines): (R/name).write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
def data(name,value):
    (R/name).write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=1)+'\n',encoding='utf-8',newline='\n')
def group(rows,key):
    return [list(g) for k,g in itertools.groupby(rows,key)]
def timing(z):return tuple(z[k] for k in ('mean','p95','p99','max','over','share','streak'))
def a():
    raw={};cost={};refs={}
    for tape in load(D/'ee/replay.json.gz')['tapes']:
        for r in tape['rows']:
            if not r['seed']:refs[tape['name'],r['frame']]=r
    for folder in sorted((R/'bench').iterdir()):
        raw[folder.name]=load(folder/'measure.json.gz')
    checks={}
    k=lambda r:(r['name'],r['frame'])
    for arm in ['D2','Both']:
        c=raw[arm+'-all-check']
        checks[arm]={k(r):r for r in c['rows']}
        assert len(checks[arm])==len(refs)==2120
        assert max(x['stream'] for x in c['checks'])<=.0001 and not sum(x['over']for x in c['checks'])
    for j,x in checks['Both'].items():
        y=checks['D2'][j]
        assert all(x[f]==y[f] for f in ('crc','tri','under','seams','new','active','ready','kept','discarded','limit'))
    names=list(dict.fromkeys(r['name'] for r in checks['Both'].values()))
    out=['# Native geometry replay','','Modelled milliseconds through GS completion. One complete warm-up then three measured repeats per input. The original 33 are a subset of Main. The 21 screen observations overlap the walk and are excluded from Main. Pressure means the full cut really exceeds the cap. A skipped frame, pass change or tape boundary ends a streak. P99 requires 1,000 observations and a continuous group of at least 300. Scores use total credit over hits from the matched 48² witness.','']
    out+=table('Matched service and tails','Trace Arm Steps Reps Mean P95 P99 Max >10 Share% Longest CPU Bake Pack Tri Seams Score%')
    for test in ['Main','Original33',*names,*[name+'-'+suffix for name in ('walk7168','walk4500','walk3000','recovery')for suffix in ('first30','steady','pressure','fits')]]:
        name,_,part=test.partition('-')
        for arm in ('D2','Both'):
            def want(r):
                if r['pass']<2:return False
                if test=='Main':return r['name']!='test4500'
                if test=='Original33':return r['group']==0
                if r['name']!=name:return False
                return dict(first30=r['frame']<30,steady=r['frame']>=30,pressure=bool(checks[arm][k(r)]['discarded']),fits=not checks[arm][k(r)]['discarded']).get(part,True)
            rr=[r for r in raw[arm+'-all-time']['rows'] if want(r)]
            if not rr:continue
            groups=group(list(enumerate(rr)),lambda a:(a[1]['pass'],a[1]['name'],a[1]['frame']-a[0]))
            z=stats([[x['service']/MS for _,x in g]for g in groups])
            tick='begin choose publish bake pack copy cpu send drain finish service end present whole'.split()
            phases={f:float(np.mean([x[f]/MS for x in rr]))for f in tick}
            work={f:float(np.mean([checks[arm][k(x)][f]for x in rr]))for f in 'tri seams new active moving vertices cells countCells planes visited writes kept discarded packets qwords'.split() if f in rr[0]}
            work['pressure']=sum(bool(checks[arm][k(x)]['discarded']) for x in rr)//3
            hits=sum(refs[k(x)]['hits']for x in rr)
            score=100*sum(refs[k(x)]['credit']for x in rr)/hits if hits else None
            repeat=[float(np.mean([x['service']/MS for x in rr if x['pass']==p]))for p in (2,3,4)]
            cost.setdefault(test,{})[arm]=dict(service=z,score=score,work=work,phases=phases,repeats=repeat)
            row(out,test,arm,len(rr)//3,3,*timing(z),phases['cpu'],phases['bake'],phases['pack'],work['tri'],work['seams'],score)
    out+=['','Times below include extra probes. Index includes classification calls and lookups. Emit includes both face paths, visibility and adjacency. Individual columns overlap and cannot be summed.','']
    bands='Linkage Envelope Blend Order IndexBuild Emit Classify Adjacency SplitFace SimpleFace CostQuery'.split()
    out+=table('Inclusive timing by instrumented region','Trace Arm '+' '.join(bands))
    sections={}
    for name in ('near','test4500','still','turn','mid','cap'):
        for arm in ('ProfileD','ProfileF'):
            tag=arm+'-screen-time';rr=raw[tag]['rows']
            matrix=np.fromfile(R/'bench'/tag/'H6.profile','<u4').reshape(len(rr),len(bands),2)
            idx=[i for i,x in enumerate(rr)if x['name']==name and x['pass']>1]
            if not idx:continue
            mean=matrix[idx].mean(axis=0)
            row(out,name,arm,*(mean[:,0]/MS).tolist())
            sections[name,arm]=dict(zip(bands,[dict(ms=a/MS,visits=b)for a,b in mean]))
    out+=['']+table('Single changes and combined candidate','Trace Arm Steps Mean P95 Max Bake Pack Min-repeat Max-repeat')
    for name in ('test4500','near','turn','still','mid','cap'):
        for arm in ('D2','Emit','Bounds','List','Both'):
            tag=arm+('-all-time'if arm=='D2' else '-screen-time')
            rr=[x for x in raw[tag]['rows']if x['name']==name and x['pass']>1]
            if not rr:continue
            z=stats([[x['service']/MS for x in g] for g in group(rr,lambda x:x['pass'])])
            repeats=[np.mean([x['service']for x in g])/MS for g in group(rr,lambda x:x['pass'])]
            row(out,name,arm,len(rr)//3,z['mean'],z['p95'],z['max'],*(np.mean([x[f]for x in rr])/MS for f in ('bake','pack')),min(repeats),max(repeats))
    save('A.md',out)
    data('A.json',dict(tables=cost,probes={k+'-'+a:v for (k,a),v in sections.items()}))
    for label in ('Main','Original33','walk7168','walk4500','walk3000','near'):
        print(label,[round(cost[label][t]['service']['mean'],4)for t in ('D2','Both')])
def pc():
    old=D.parent/'large-maps-5/results/pc'
    p=R/'pc';allcases=sorted((p/'raw').glob('*.json.gz'))
    out=['# Paired PC regression','','Replayed the unchanged stage 4 policy and control drivers. Compared stage 6 against the corrected stage 5 delivery at every step. Columns for counter instrumentation, lookup work and guard fallbacks may differ. The compatibility key C1 names the driver in the file and the 144² column.','']
    out+=table('All traces','Trial Steps CRC Decisions Cells Clipped Survivors Mismatch Peak-edge')
    totals=Counter()
    for f in allcases:
        x=load(f);y=load(old/'raw'/f.name);t=x['trace']
        assert x['arm']=='Both'and y['arm']=='D2' and x['stage5']==y['id']
        assert x['events']==y['events'] and x['causes']==y['causes']
        for field in ('crc','triangles','hits','credit','ratio','unsafe','gap','clear','kept','discarded','active','missingData'):
            assert t[field]==y['trace'][field]
        n=len(t['crc']);totals.update(ticks=n,cases=1,events=len(x['events']))
        sums=[sum(t[k]) for k in ('checked','clipped','survived','visibilityMismatch')]
        assert sums[-2:]==[0,0] and max(t['edgeMax'])<=.001
        row(out,f.name[3:-8],n,'same','same',*sums,f"{max(t['edgeMax']):.8f}")
    out+=['']+table('Original event decisions at 95 percent','Trace Tick Event D2-48 Both-48 D2-144 Both-144 Held48')
    for f in sorted((p/'film').glob('*.json.gz')):
        x=load(f);y=load(old/'film'/f.name)
        assert x['frames']==y['frames'] and x['cases']['C1']['ratio']==y['cases']['C1']['ratio']
        totals.update(frames144=len(x['frames']))
        if not f.name.startswith('due-'):continue
        label=f.name[4:-8];path='C1-'+label+'-disc-r4096-w32768.json.gz'
        for ev in load(p/'raw'/path)['events']:
            a=ev['at30'];b=x['cases']['C1']['ratio'][x['frames'].index(ev['start']+30)]
            ok=lambda v:v is not None and v>=.95
            held=ok(a) and ev['through'] is not None and ev['through']<=30
            totals.update(decisions=1,due48=ok(a),due144=ok(b),held=held)
            fmt=lambda v:'—' if v is None else f"{100*v:.4f} {'P' if ok(v)else 'F'}"
            row(out,label,ev['start'],ev['label'],fmt(a),fmt(a),fmt(b),fmt(b),'P'if held else 'F')
    assert [totals[k]for k in 'cases ticks decisions due48 due144 held'.split()]==[50,46198,32,20,20,15],totals
    save('PC.md',out);data('PC.json',totals);print(totals)
if __name__=='__main__':a();pc()
