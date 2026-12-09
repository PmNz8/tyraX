"""Frozen replay matrix and independent observations. One static geometry context per worker."""
from runtime4 import Candidate,HOME
from runner3 import *
import scenario,build4
from reduce3 import pull
from collections import Counter
import zlib
PLAN=read(HOME/'plan.json')
GROUP=PLAN['arms']
original=scenario.route
def poses(rt,src):
    if rt=='swivel':
        ps=original('pressure',src)
        for i,p in enumerate(ps):
            p[4]=min(126,max(0,i-219)*2)
            p[5]=20 if i<295 else 80 if i<376 else max(20,80-(i-376)*.75)
            if i>=220:p[-1]={220:'yaw',295:'tilt',376:'return',480:'hold'}.get(i,'')
        return ps
    if rt=='breakwater':
        rng=np.random.default_rng(PLAN['seed'])
        x,z=map(float,rng.uniform(6144,24576,size=2));ps=[]
        for i in range(601):
            yaw=310+80*math.sin(i/77);speed=0 if 300<=i<373 or i>=530 else 31
            vx=speed*math.cos(math.radians(yaw));vz=speed*math.sin(math.radians(yaw))
            h=3+49*math.sin(i/190)**2
            view=yaw+(155 if 105<=i<173 else 0)
            ps.append([x,z,ground(src,x,z)+h,h,view,37+31*math.sin(i/63),vx,vz,
                {0:'move',105:'look',173:'back',300:'pause',373:'go',530:'brake'}.get(i,'')])
            x+=vx*1001/60000;z+=vz*1001/60000
        return ps
    return original('turn' if rt=='relief' else rt,src)
scenario.route=poses
def inputs(arm,rt,**kw):
    c=variant('F1' if arm=='C1' else arm,'pressure' if rt=='swivel' else 'turn' if rt=='relief' else rt,**kw)
    if arm=='C1':c.update(anchor=True,boost=True,predict=True)
    return c
def runtime(src,work,arm,rt,c):
    if arm=='C1':
        assert (work/'c1/source.txt').read_text()==build4.sources()
        return Candidate(src,work,c)
    return Run(src,work/'release' if rt=='relief' else work,c)
def advance(sim,i,p,rt,audit=True):
    if rt=='relief':
        a,b,cap=PLAN['release']
        if i in (a,b):
            sim.cfg['ceiling']=cap if i==a else 7168
            sim.lib.ceiling(sim.cfg['ceiling'])
    return sim.update(i,p,audit)
def title(arm,rt,**kw):
    return spool(arm,dict(inputs(arm,rt,**kw),route=rt))
def matrix():
    yield from matrix3()
    for rt in ('swivel','breakwater','relief'):yield rt,{}
    for rt in ('turn','walk','descent','arc','edge'):yield rt,dict(cap=4500)
@lru_cache(maxsize=1)
def code():
    return digest(sourceid(),build4.sources(),PLAN,sha(HOME/'campaign.py'),sha(HERE/'runner3.py'),sha(HERE/'contact.py'))
def bands(img,t):
    dist=img['reference'];mask=img['hit']
    for name,g in [('n',dist<=32),('m',(dist>32)&(dist<=192)),('f',dist>192)]:
        t[name+'Hits']=int((mask&g).sum());t[name+'Credit']=int((img['credit']&mask&g).sum())
    assert sum(t[x+'Hits'] for x in 'nmf')==t['hits']
    assert sum(t[x+'Credit'] for x in 'nmf')==t['credit']
def reason(sim,t,p):
    x,z=p[:2]
    if t['collisionWait']:return 'source'
    if t['clear']<.1:return 'clearance'
    if not t['unsafe']:return ''
    if t.get('supportWait'):return 'budget'
    if t.get('anchorWait') or t.get('predictWait'):return 'forecast'
    D=sim.draw
    row=D[(D[:,0]<=x)&(x<=D[:,0]+4*D[:,2])&(D[:,1]<=z)&(z<=D[:,1]+4*D[:,2])][0]
    e=int(row[2]).bit_length()
    if t['discarded'] and (e-1,int(row[0])//(4<<int(e-1)),int(row[1])//(4<<int(e-1))) in sim.state:return 'budget'
    if e<=8 and sim.state.get((e,int(row[0])//(4<<e),int(row[1])//(4<<e)),16)<16:return 'morph'
    if t['discarded']:return 'limited'
    return 'resolution'
def run(src,work,out,arm,rt,kw):
    start=tick();name=title(arm,rt,**kw)
    c=inputs(arm,rt,**kw);folder=out/'raw';dest=folder/(name+'.json.gz')
    obs=Atlas(src,work);ps=obs.bind(rt,c['radius'],c['world'])
    uid=digest(code(),arm,c,rt,obs.refid)
    if dest.exists():
        saved=read(dest)
        if saved['id']==uid and len(ps)==len(saved['trace']['hits']):return 'verified '+name
        raise RuntimeError('Stale trace '+name)
    check=(Sky if rt=='edge' else Contact)(work);history=History()
    sim=runtime(src,work,arm,rt,c);reservation=json.loads(json.dumps(sim.mem))
    rows=[];why={};oracleNs=0
    due={i+30 for i,p in enumerate(ps) if p[-1]}
    special={i+k for i,p in enumerate(ps) if p[-1] for k in (0,1,7,15,16,30)}|set(range(0,len(ps),120))|{len(ps)-1}
    for i,p in enumerate(ps):
        t=advance(sim,i,p,rt);mark=tick()
        history.record(i,sim,t,False);history.done.clear()
        q,img=check.see(obs,sim,p,t)
        bands(img,t);t['reason']=reason(sim,t,p)
        t['limit']=sim.cfg['ceiling']
        t['attempts']=1+int(t['discarded']>0)
        t['crc']=zlib.crc32(sim.output)
        if i in due:why[i]=classify(obs,img,sim,sim.state,q,t)
        if i in special:t['gridN'],t['gridTerminal'],t['gridErr']=grid_check(sim)
        assert t['unsafe'] or (not t['collisionWait'] and t['gap']<=.2501 and t['clear']>=.1)
        assert t['triangles']<=t['limit'] and t['counts']<=7
        rows.append(t);oracleNs+=tick()-mark
    data=dict(id=uid,code=code(),reference=obs.refid,config=c,arm=arm,route=rt,contract=P['contract'],
        memory=reservation,finalIO=sim.finish(),trace=cols(rows),events=windows(ps,rows),causes=why,
        inspectSeconds=oracleNs/1e9,elapsed=(tick()-start)/1e9)
    if arm!='C1' and rt not in ('swivel','breakwater','relief') and kw.get('cap')!=4500:
        ref=pull(HERE/'results',arm,rt,**kw)
        assert ref['reference']==obs.refid and ref['events']==json.loads(json.dumps(data['events'])),name
        for k,a in ref['trace'].items():assert data['trace'][k]==a,(name,k)
        data['reproduced']=ref['id']
    dump(dest,data)
    return (name,len(ps),round(data['elapsed'],2),sum(t['discarded']>0 for t in rows),sum(t['relapse'] for t in rows))
def raw(out,a,r,**kw):
    data=read(out/'raw'/(title(a,r,**kw)+'.json.gz'))
    assert data['code']==code()
    return data
def main(src,work,out,args):
    if args and args[0]=='one':
        print(run(src,work,out,args[1],args[2],json.loads(args[3]) if len(args)>3 else {}));return
    obs=Atlas(src,work)
    for rt,r,w in [*tracks(),*((rt,4096,32768)for rt in ('swivel','breakwater','relief'))]:
        ps=obs.bind(rt,r,w,create=True)
        if rt in ('breakwater','swivel'):dump(out/'cameras'/(rt+'.json.gz'),ps)
    jobs=[(a,r,k) for r,k in matrix() for a in GROUP if not args or a in args]
    jobs.sort(key=lambda t: -{'exchange':4,'long':3,'descent':2,'lap':1}.get(t[1],0))
    errors=[]
    with ProcessPoolExecutor(6) as pool:
        futures={pool.submit(run,src,work,out,*j):j for j in jobs}
        for f in as_completed(futures):
            try:print(f.result(),flush=True)
            except Exception as fault:
                print(futures[f],fault.__cause__,flush=True);errors.append(futures[f])
    if errors:raise RuntimeError(errors)
if __name__=='__main__':main(*map(Path,sys.argv[1:4]),sys.argv[4:])
