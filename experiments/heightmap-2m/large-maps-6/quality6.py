"""Reconstruct selected guest publications with corrected D2 and the unchanged observers."""
from trace6 import *
import math, ctypes as C, subprocess, zlib
from types import SimpleNamespace
sys.path.insert(0,str(D.parent/'large-maps-4'))
from campaign import Atlas, Contact
from proof import incidence
from common import CFG
ROOT=D/'results/runtime'
EVENTS={'start':[0,80],'fault':[0,4,43,145,320],'pressure':[0,100,215,235,330,385],
        'flight-1':[0,40,120,345,415,650,700],'holdout':[0,120,345,415,700],
        'checkFlight':[0,40,345,700],'checkWalk':[0],'checkCut':[0,100,215,345],
        'walk-1':[0],'walk3000-1':[0,160],'walk4500-1':[0,160],'traverse-1':[0,100,1700],
        'long':[0]}
def triple(k):return (int(k)>>24,(int(k)>>12)&4095,int(k)&4095)
def host(src,work):
    lib=C.CDLL(str(work/'resolve.dll'))
    ptr=C.c_void_p
    lib.rebuild.argtypes=[ptr,ptr,C.c_int,ptr,C.c_int,C.c_int]+[ptr]*7
    lib.rebuild.restype=None;lib.proof.argtypes=[ptr];lib.uncut.argtypes=[ptr]
    return SimpleNamespace(lib=lib,obs=Atlas(src,work),eye=Contact(work),
        base=np.fromfile(D/'media/base.f32','<f4'),pages=np.memmap(src/'pages64.bin','u1','r'),
        cfg={'radius':4096},domain=(0,0,32768),media=SimpleNamespace(cache=set()),
        tiles=np.empty((657,54),'<f4'),stream=np.empty((7168,3,8),'<f4'),
        unbounded=np.empty((48000,3,8),'<f4'),full=np.empty((657,54),'<f4'))
def select(rows,m,name):
    events=EVENTS[name].copy();prep=m['prepare']
    if prep and name=='traverse-1':events.insert(0,-prep)
    if name=='long':events.extend([r['i'] for j,r in enumerate(rows) if j and r['legs']!=rows[j-1]['legs']][:6])
    if name=='traverse-1':events.extend([r['i']for r in rows if r['i']>=0 and r['done']!=NONE][:3])
    samples={}
    for i in sorted(set(events)):
        k=prep+i
        if k+30>=len(rows):continue
        origin=rows[k]['ms']-rows[k]['whole']/MS
        guest=next(j for j in range(k,len(rows)) if rows[j]['ms']-origin>=500.5)
        for key,j in [('event',k),('+30',k+30),('500ms',guest)]:
            samples.setdefault(j,[]).append([i,key,round(rows[j]['ms']-origin,4)])
    return samples
def rebuild(sim,r,actual):
    pose=np.array([r['x'],r['z'],math.radians(r['yaw']),math.radians(r['pitch']),r['eye'],r['nx'],r['nz']],'f8')
    counts=np.zeros(4,'i4');ground=np.empty(2,'f8');stats=np.zeros(13,'i8')
    addr=lambda a:a.ctypes.data
    sim.lib.rebuild(addr(pose),addr(r['plan']),r['count'],addr(r['active']),r['n'],r['cap'],
        *map(addr,[sim.pages,sim.base,sim.tiles,sim.stream,counts,ground,stats]))
    assert tuple(counts[[0,2,3]])==(r['tri'],r['pressure'],r['kept']),(r['i'],counts,r['tri'],r['pressure'],r['kept'])
    sim.draw=sim.tiles[:counts[1]];sim.output=sim.stream[:counts[0]]
    assert stats[3]==stats[5]==0
    err=abs(ground-[r['visible'],r['nextVisible']])
    assert np.max(err)<=.0001,(r['i'],err)
    out=dict(checked=int(stats[0]),culled=int(stats[1]),clipped=int(stats[2]),survivors=int(stats[3]),vertices=int(stats[4]),
             unmatched=int(stats[5]),triangles=r['tri'],contactError=float(err.max()),i=r['i'],ms=r['ms'],cap=r['cap'])
    if actual is not None:
        assert np.array_equal(actual[:,:,[0,2,3]],sim.output[:,:,[0,2,3]]),(r['i'],'XZ')
        delta=np.abs(actual[:,:,1].astype('f8')-sim.output[:,:,1])
        out['maxY']=float(delta.max(initial=0));assert out['maxY']<=.0001,(r['i'],out['maxY'])
        if r['crc']:assert zlib.crc32(actual)==r['crc']
    return out
def see(sim,r,n,without):
    pose=tuple(r[k]for k in 'x z eye h yaw pitch vx vz'.split())+('',)
    t=dict(gap=abs(r['visible']-r['eye']+r['h']))
    sim.eye.prev=None
    h,img=sim.eye.see(sim.obs,sim,pose,t,n)
    assert t['edgeMax']<=.001 and t['streammissing']==t['streamextra']==0
    hit=img['hit'];bad=hit&~img['credit'];source=bad&~img['available'];budget=np.zeros_like(hit)
    if without is not None:
        _,_,full=sim.obs.assess(without,pose,4096,sim.domain,sim.media.cache,n)
        budget=bad&~source&full['credit']
    rest=bad&~source&~budget
    bins=np.array(CFG['visible']['maxStepByDistance'])
    limit=bins[np.searchsorted(bins[:,0],img['reference']),1]
    level=rest&(abs(img['step'])>limit)
    morph=rest&~level&(img['step']<0)
    error=rest&~level&~morph
    causes={key:int(value.sum())for key,value in dict(source=source,lod=level,morph=morph,geometry=error,budget=budget).items()}
    assert sum(causes.values())==t['hits']-t['credit']
    return dict(n=n,hits=t['hits'],credit=t['credit'],ratio=t['ratio'],missing=t['missing'],extra=t['extra'],
        edgeMax=t['edgeMax'],edges=t['edgePoints'],streamMissing=t['streammissing'],streamExtra=t['streamextra'],
        streamMaxDepth=t['streammaxDepth'],causes=causes)
def qualify(src,work,name):
    destname=name
    directory=ROOT
    if name.startswith('ram-'):directory=ROOT.parent/'deferred';name=name[4:]
    sim=host(src,work);folder=directory/name
    m,tail,rows=read(folder)
    xyz=np.frombuffer(blob(folder,'xyz'),'<f4').reshape(-1,3,4) if m['detail'] else np.empty((0,3,4))
    samples=select(rows,m,name);slot={};j=0;data=[]
    # Dense short windows, plus every native witness and both deadlines.
    adjacent={idx+off for idx in samples for off in range(-2,3)}
    for k,r in enumerate(rows):
        if r['done']!=NONE:slot[r['slot']]=triple(r['done'])
        if k not in adjacent and not r['witness']:continue
        sim.media.cache=set(slot.values())
        actual=None
        if r['witness']:actual=xyz[j:j+r['tri']];j+=r['tri']
        z=rebuild(sim,r,actual)
        z['events']=samples.get(k,[])
        length=sim.lib.proof(sim.unbounded.ctypes.data)
        z['closed']=incidence(sim.unbounded[:length])
        without=None
        if r['pressure']:without=sim.full[:sim.lib.uncut(sim.full.ctypes.data)]
        z['observations']=[see(sim,r,n,without)for n in ([48,144] if k in samples else [48])]
        data.append(z)
    assert j==len(xyz)
    def convert(val):return val.item()
    dest=D/'results/quality';dest.mkdir(exist_ok=True)
    (dest/(destname+'.json')).write_text(json.dumps(data,default=convert,separators=(',',':'))+'\n',newline='\n')
    print(name,len(data),'snapshots',j,'native triangles',max((r.get('maxY',0)for r in data)),flush=True)
if __name__=='__main__':
    src,work=map(Path,sys.argv[1:3])
    for name in sys.argv[3:]or EVENTS:qualify(src,work,name)
