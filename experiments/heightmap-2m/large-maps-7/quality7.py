"""Replay actual publications in the pinned host observer. No scheduling decisions here."""
from trace7 import *
import quality6 as q
def key(e,x,z):return e<<24 | int(x)<<12 | int(z)
def bank(k):
    e,x,z=q.triple(k)
    return key(e-2,x//8,z//8)
def observe(sim,r,n,without=None,fast=False):
    pose=tuple(r[k] for k in 'x z eye h yaw pitch vx vz'.split())+('',)
    if fast:
        h,_,img=sim.obs.assess(sim.draw,pose,4096,sim.domain,sim.media.cache,n)
        t=dict(h)
    else:
        t=dict(gap=abs(r['visible']-r['eye']+r['h']))
        sim.eye.prev=None
        h,img=sim.eye.see(sim.obs,sim,pose,t,n)
        assert not t['streammissing'] and not t['streamextra']
    assert t['edgeMax']<=.001
    hit=img['hit'];bad=hit&~img['credit'];source=bad&~img['available'];budget=np.zeros_like(hit)
    bins=np.array(q.CFG['visible']['maxStepByDistance'])
    limit=bins[np.searchsorted(bins[:,0],img['reference']),1]
    fits=(abs(img['step'])<=limit)&(img['step']!=0)
    accurate=img['vertical']<=np.maximum(.25,.008*img['reference'])
    geom=hit&fits&img['available']&img['shown']&accurate
    assert not (img['credit']&~geom).any()
    extra=geom&bad
    assert np.all(img['step'][extra]<0)
    data=sim.obs.last[0]
    # The observer evaluates spacing and height at the reference hit's XZ.
    trace=[]
    if n==48:
        mask=hit&img['shown']&(img['step']!=0)&(abs(img['step'])<=128)
        e=np.log2(abs(img['step'][mask])).astype('i8')+1
        x,z=np.clip(data[mask,4:6].astype('i8'),0,32767).T
        nodes=(e<<24) | ((x>>(e+2))<<12) | (z>>(e+2))
        bits=8*img['credit'][mask]+4*geom[mask]+2*(img['step'][mask]<0)+fits[mask]
        ids,amounts=np.unique((nodes<<4)|bits,return_counts=True)
        trace=[[k>>4,k>>3&1,k>>2&1,k>>1&1,k&1,n] for k,n in zip(ids.tolist(),amounts.tolist())]
    if without is not None:
        _,_,full=sim.obs.assess(without,pose,4096,sim.domain,sim.media.cache,n)
        budget=bad&~source&full['credit']
    rest=bad&~source&~budget
    lod=rest&(abs(img['step'])>limit)
    phase=rest&~lod&(img['step']<0)
    causes=dict(source=source,budget=budget,lod=lod,phase=phase,geometry=rest&~lod&~phase)
    assert sum(int(x.sum()) for x in causes.values())==t['hits']-t['credit']
    top=img['top'];ref=np.where(hit.any(0),hit.argmax(0),n)
    result=dict(n=n,hits=int(t['hits']),credit=int(t['credit']),geometric=int(geom.sum()),early=int(extra.sum()),
        phaseHeight=int((phase&~accurate).sum()),causes={k:int(x.sum())for k,x in causes.items()},
        edgeMax=float(t['edgeMax']),missing=int(t['missing']),extra=int(t['extra']),
        skyMax=int(abs(top-ref).max()),skyMean=float(abs(top-ref).mean()),stream=int(t.get('streammissing',-1)))
    if trace:result['nodes']=trace
    return result,top-ref
def pct(x,k='credit'):return round(100*x[k]/x['hits'],3) if x['hits'] else None
def sample(src,host,arm,case,kind):
    sim=q.host(src,host);folder=R/arm/case
    m,tail,rows=read(folder)
    name=case.split('-')[0];name=name+'-1' if name in ('flight','traverse','walk4500','walk3000','walk') else name
    if name=='turns':name='long'
    checkpoints=q.select(rows,m,name)
    if name=='long':
        for k,r in enumerate(rows):
            if k and r['legs']!=rows[k-1]['legs'] and k+30<len(rows):
                start=r['ms']-r['whole']/MS
                due=next(i for i in range(k,len(rows)) if rows[i]['ms']-start>=500.5)
                for j,tag in [(k,'event'),(k+30,'+30'),(due,'500ms')]:
                    if not any(row[1]==tag for row in checkpoints.get(j,[])):checkpoints.setdefault(j,[]).append([r['i'],tag,round(rows[j]['ms']-start,4)])
    xyz=np.frombuffer(blob(folder,'xyz'),'<f4').reshape(-1,3,4) if m['detail'] else np.empty((0,3,4))
    slots={};j=0;data=[];sky=None;last=-2
    for k,r in enumerate(rows):
        if r['done']!=NONE:slots[r['slot']]=q.triple(r['done'])
        if 'active' not in r:continue
        if k not in checkpoints and not r['witness'] and kind!='dense':continue
        if kind=='screen' and not any(tag[1]=='500ms' for tag in checkpoints[k]):continue
        sim.media.cache=set(slots.values());actual=None
        if r['witness']:actual=xyz[j:j+r['tri']];j+=r['tri']
        z=q.rebuild(sim,r,actual);z['events']=checkpoints.get(k,[])
        deep=bool(z['events'] or r['witness'])
        if deep and kind!='screen':
            length=sim.lib.proof(sim.unbounded.ctypes.data)
            z['closed']=q.incidence(sim.unbounded[:length])
        without=None
        if r['pressure']:without=sim.full[:sim.lib.uncut(sim.full.ctypes.data)]
        result,new=observe(sim,r,48,without,not deep)
        if sky is not None and k==last+1:result['jump']=int(abs(new-sky).max())
        sky=new;last=k
        z['obs']=[result]
        if z['events']:z['obs'].append(observe(sim,r,144,without)[0])
        data.append(z)
    assert j==len(xyz)
    dest=R/'quality'/arm;dest.mkdir(exist_ok=True,parents=True)
    (dest/(case+'.json.gz')).write_bytes(gzip.compress(json.dumps(data,default=lambda v:v.item(),separators=(',',':')).encode(),mtime=0))
    print(arm,case,len(data),'snapshots',j,'native triangles',[(x['i'],pct(x['obs'][0]),pct(x['obs'][0],'geometric'),pct(x['obs'][1]))for x in data if any(e[1]=='500ms' for e in x['events'])],flush=True)
if __name__=='__main__':
    src,host=map(Path,sys.argv[1:3])
    for case in sys.argv[5:]:sample(src,host,sys.argv[3],case,sys.argv[4])
