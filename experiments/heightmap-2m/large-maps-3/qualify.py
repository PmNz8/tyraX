"""Fresh, dense qualification. Run one simulation at a time per process."""
from choice import *
from measure import *
from run import History
from concurrent.futures import ProcessPoolExecutor,as_completed
from functools import lru_cache
import psutil,time
DEPENDENCIES={
    HERE:'bridge.cpp surface.hpp picker.hpp build3.py scenario.py protocol.json runtime3.py motion.cpp choice.py measure.py qualify.py causes.py',
    B:'study.json common.py schedule.py build.py verify.cpp proof.py parity.py surface.py run.py channel.py',
    O:'contract.json bench.py drive.py layout.py pages.py observe.py oracle.cpp routes.py simulation.py data/master.json data/pages.json'}
@lru_cache(maxsize=1)
def sourceid():
    return digest({base.name+'/'+s:sha(base/s) for base,files in DEPENDENCIES.items() for s in files.split()},P['base'])
def key(c,ref):
    return digest(sourceid(),c,ref,MASTER,P,CFG,STEP)
def spool(arm,c):
    return arm+'-{route}-{io}-r{radius}-w{world}'.format(**c)+('-delay' if c['delay'] else '')+(
        '-cap'+str(c['ceiling']) if c['ceiling']!=7168 else '')
def matrix3():
    for rt,r,size in tracks():yield rt,dict(r=r,size=size)
    for io in ('ideal','fast','slow'):
        for rt in ('turn','ridge','pressure'):yield rt,dict(io=io)
    for rt in ('turn','arc'):yield rt,dict(delay=True)
    for rt in ('edge','arc','turn','descent','walk'):yield rt,dict(cap=3000)
def cols(rows):
    return {k:[row.get(k,0)for row in rows] for k in sorted(set().union(*(row.keys()for row in rows))) if not k.endswith('Ns')}
def windows(ps,rows):
    starts=[i for i,p in enumerate(ps) if p[-1]]+[len(ps)];all=[]
    for a,b in zip(starts,starts[1:]):
        seq=[(i-a,rows[i])for i in range(a,b) if rows[i]['hits']]
        event=dict(start=a,end=b,label=ps[a][-1],at30=rows[a+30]['ratio'] if a+30<b else None,
                   last=seq[-1][1]['ratio'] if seq else None)
        for k in ('data','built','settled','credit'):
            event[k]=next((i for i,t in seq if t[k]>=.95*t['hits']),None)
        last=max((i for i,t in seq if t['ratio']<.95),default=-1)
        event['through']=next((i for i,t in seq if i>last),None)
        event['worst']=min(((t['ratio'],i)for i,t in seq if i>=30),default=None)
        event['firstSafe']=next((j-a for j in range(a,b) if not rows[j]['unsafe']),None)
        event['failSafe']=sum(t['unsafe'] for t in rows[a:b])
        all.append(event)
    return all
def qualify(src,work,out,arm,rt,kw):
    before=tick()
    c=variant(arm,rt,**kw);name=spool(arm,c);dest=out/'raw'/(name+'.json.gz')
    obs=Atlas(src,work);ps=obs.bind(rt,c['radius'],c['world'])
    uid=key(c,obs.refid)
    if dest.exists():
        saved=read(dest)
        if saved['id']==uid and len(ps)==len(saved['trace']['hits']):return 'verified '+name
        raise RuntimeError('Stale trace. Use another output directory: '+name)
    check=Inspection(work);history=History()
    sim=Run(src,work,c);reservation=json.loads(json.dumps(sim.mem))
    rows=[];why={};oracleNs=0;extractNs=0
    due={i+30 for i,p in enumerate(ps) if p[-1]}
    special={i+k for i,p in enumerate(ps) if p[-1] for k in (0,1,7,15,16,30)}
    special.update(range(0,len(ps),120))
    special.add(len(ps)-1)
    for i,p in enumerate(ps):
        t=sim.update(i,p)
        mark=tick()
        history.record(i,sim,t,False);history.done.clear()
        q,img=check.see(obs,sim,p,t)
        if i in due:
            why[i]=classify(obs,img,sim,sim.state,q,t)
        if i in special:
            t['gridN'],t['gridTerminal'],t['gridErr']=grid_check(sim)
        oracleNs+=tick()-mark
        rows.append(t)
    finish=sim.finish()
    data=dict(id=uid,code=sourceid(),reference=obs.refid,config=c,arm=arm,contract=P['contract'],
        memory=reservation,finalIO=finish,trace=cols(rows),events=windows(ps,rows),causes=why,
        rss=psutil.Process().memory_info().rss,inspectSeconds=oracleNs/1e9,elapsed=(tick()-before)/1e9)
    dump(dest,data)
    return (name,len(ps),round(data['elapsed'],2),sum(t['discarded']>0 for t in rows),sum(t['relapse'] for t in rows))
if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4])
    args=sys.argv[4:]
    if args and args[0]=='one':
        print(qualify(src,work,out,args[1],args[2],json.loads(args[3]) if len(args)>3 else {}))
    else:
        jobs=[(a,r,k)for r,k in matrix3() for a in ARMS if not args or a in args]
        with ProcessPoolExecutor(6) as pool:
            futures=[pool.submit(qualify,src,work,out,*j)for j in jobs]
            for f in as_completed(futures):print(f.result(),flush=True)
