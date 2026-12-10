"""Observer of the terrain alone, before any actor or scenery occlusion."""
from lab10 import *
from metrics7 import bank,deps,origin
from detail8 import ok,gaps
from quality7 import q,observe,pct
def marks(name,m,rows):
    tag=name.split('_')[0].split('-')[0];g=rows[m['prepare']:]
    if tag.startswith('speed') or tag=='blind':
        length=640+48*math.pi
        return [next(i for i,r in enumerate(g)if r['trip']>=at)for at in [0,160,240,320,320+24*math.pi,length-320,length-240,length-160]]
    if tag.startswith('long'):
        return [0]+[i for i in range(1,len(g)) if g[i]['legs']!=g[i-1]['legs']or (not g[i]['vx']and g[i-1]['vx'])]
    return dict(pivot=[0,45,90],mix=[0,58,60,154,183,190,210,240,315,334,366,428,475],
        watch=[0,58,60,154,183,190,210,240,315,334,366,428,475],
        walk=[0,100,1700],reserve=q.EVENTS['holdout'],diagonal=q.EVENTS['holdout'],flight=q.EVENTS['flight-1'],pressure=q.EVENTS['pressure'],
        start=q.EVENTS['start'],fault=q.EVENTS['fault'])[tag]
def assess(arm,name,kind):
    folder=R/arm/name
    out=R/'observer'/arm/(name+'.json')
    if out.exists():
        rec=load(out)
        assert rec['input']==sha(folder/'H6.bin.gz') and rec['kind']==kind
        if 'preparation' in rec:return
    m,_,rows=read(folder);prep=m['prepare'];g=rows[prep:]
    keys=marks(name,m,rows)
    samples={}
    for i in keys:
        if i+30>=len(g):continue
        start=origin(g[i]);due=next(j for j in range(i,len(g)) if g[j]['ms']-start>=500.5)
        for tag,j in [('event',i),('prior',due-1),('500ms',due),('+30',i+30)]:
            if 'plan'in g[j]:samples.setdefault(j,[]).append([i,tag,g[j]['ms']-start])
    sim=q.host(SRC,HOST);slots={};data=[];xyz=None;j=0
    if m['detail']:xyz=np.frombuffer(blob(folder,'xyz'),'<f4').reshape(-1,3,4)
    for r in rows:
        i=r['i']
        if r['done']!=NONE:slots[r['slot']]=q.triple(r['done'])
        if 'active' not in r:continue
        # Include every saved publication and cut in the long trace. Deep
        # validation remains confined to event windows and actual witnesses.
        if not (i in samples or r['witness'] or kind in ('dense','route')):continue
        sim.media.cache=set(slots.values());actual=None
        if r['witness']:actual=xyz[j:j+r['tri']];j+=r['tri']
        z=q.rebuild(sim,r,actual);z['events']=samples.get(i,[])
        deep=bool(z['events'] or r['witness'])
        if deep:
            n=sim.lib.proof(sim.unbounded.ctypes.data)
            z['closed']=q.incidence(sim.unbounded[:n])
        without=None if not r['pressure']else sim.full[:sim.lib.uncut(sim.full.ctypes.data)]
        z['obs']=[observe(sim,r,48,without,not deep)[0]]
        if z['events']:z['obs'].append(observe(sim,r,144,without)[0])
        data.append(z)
    if xyz is not None:assert j==len(xyz)
    full=kind=='dense';valid=[r for r in data if r['i']>=0]
    if full:assert len(valid)==len(g)
    rec=dict(kind=kind,input=sha(folder/'H6.bin.gz'),controlled=len(g),observed=len(valid),visits=len(data),
        maxY=max([r.get('maxY',0)for r in data]),maxSeam=max(o['edgeMax']for r in data for o in r['obs']),
        witnessFrames=sum('maxY'in r for r in data),nativeTriangles=j,
        survivors=sum(r['survivors']for r in data),unmatched=sum(r['unmatched']for r in data),deadlines=[])
    assert rec['maxY']<=.0001 and rec['maxSeam']<=.001 and not rec['unmatched']and not rec['survivors']
    for metric in ('credit','geometric'):
        passed=[ok(r['obs'][0],metric)for r in valid];bad=gaps(passed)
        values=[pct(r['obs'][0],metric)for r in valid]
        rec[metric]=dict(passed=sum(passed),below=len(passed)-sum(passed),minimum=min(values),
            worst=valid[values.index(min(values))]['i'])
        if full:rec[metric].update(longest=max((b-a+1 for a,b in bad),default=0),gaps=bad)
    prepData=[r for r in data if r['i']<0]
    rec['preparation']=dict(n=len(prepData),passed=sum(ok(r['obs'][0],'geometric')for r in prepData))
    rec['visitsAtInstallation']=sum(rows[z['i']+prep]['done']!=NONE for z in data)
    rec['missSamples']=[r['i'] for r in valid if not ok(r['obs'][0],'geometric')]
    for z in data:
        for index,tag,ms in z['events']:
            a=dict(event=index,tag=tag,step=z['i'],elapsed=ms)
            for o in z['obs']:
                a[str(o['n'])]=dict(hits=o['hits'],geometry=pct(o,'geometric'),credit=pct(o),geomOK=ok(o,'geometric'),
                    oldOK=ok(o,'credit'),causes=o['causes'],early=o['early'])
            if tag=='500ms' and full:
                start=origin(g[index]);due=z['i']
                for metric in ['geometric','credit']:
                    success=[ok(x['obs'][0],metric)for x in valid]
                    first=next((k for k in range(due,len(g)) if success[k]),None)
                    stable=1+max((k for k in range(due,len(g))if not success[k]),default=due-1)
                    since=lambda k:g[k]['ms']-start if k!=None and k<len(g) else None
                    a[metric]=dict(continuous=all(success[index:]),first=since(first),stable=since(stable),
                        subsequentFailures=sum(not x for x in success[first:]) if first!=None else None)
            rec['deadlines'].append(a)
    for tag in ['prior','500ms','+30']:
        a=[x for x in rec['deadlines'] if x['tag']==tag]
        rec[tag]=dict(n=len(a),geometry=[sum(x[k]['geomOK']for x in a)for k in ('48','144')],
                      credit=[sum(x[k]['oldOK']for x in a)for k in ('48','144')])
    dst=R/'quality'/arm/(name+'.json.gz');dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_bytes(gzip.compress(json.dumps(data,default=lambda v:v.item(),separators=(',',':')).encode(),mtime=0))
    save(out,rec)
    print(arm,name,len(valid),rec['geometric']['passed'],rec['geometric'].get('longest'),rec['geometric']['minimum'],rec['500ms'],flush=True)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    jobs=[(sys.argv[1],name,sys.argv[2])for name in sys.argv[3:]]
    with ProcessPoolExecutor(min(int(os.environ.get('H10_JOBS','2')),len(jobs)))as pool:
        for fut in [pool.submit(assess,*v)for v in jobs]:fut.result()
