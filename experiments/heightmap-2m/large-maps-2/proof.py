"""Independent geometric and adverse-media tests, plus a steady-cut rejection probe."""
from common import *
from surface import Cut,Counter
from schedule import finalist
from parity import grid_check
from channel import Paired
from checks import brute
from pages import sha
import hashlib,platform,subprocess,psutil,PIL
class Raster:
    def __init__(self,work):
        self.lib=C.CDLL(str(work/'verify.dll'))
        self.lib.inspect.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p]
    def check(self,sim,pose,img):
        n=len(img['hit'])
        out=np.zeros((n,n),'f8')
        x,z,y,_,a,b,*_=pose
        cam=np.array([x,z,y,math.radians(a),math.radians(b),sim.cfg['radius']],'f8')
        s=sim.output
        assert not self.lib.inspect(s.ctypes.data,len(s),cam.ctypes.data,n,out.ctypes.data)
        valid=out>=0;common=valid&img['shown']
        delta=abs(out[common]-img['depth'][common])
        return dict(rays=n*n,common=int(common.sum()),missing=int((img['shown']&~valid).sum()),extra=int((valid&~img['shown']).sum()),
                    maxDepth=float(delta.max(initial=0)),over=int((delta>.0001).sum()),p99=float(np.percentile(delta,99)) if len(delta) else 0.)

def incidence(stream):
    # All endpoints lie on the two-metre lattice. Canonical faces have positive signed XZ area.
    coords=stream[:,:,:3].astype('f8')
    x,y,z=coords.transpose(2,0,1)
    assert np.all(x%2==0) and np.all(z%2==0)
    area=(x[:,1]-x[:,0])*(z[:,2]-z[:,0])-(x[:,2]-x[:,0])*(z[:,1]-z[:,0])
    assert np.all(area>0)
    diff=float(abs(area.sum()*.5-np.ptp(x)*np.ptp(z)))
    assert diff<=1e-6
    k=((x+16384)*65536+z+16384).astype('i8')
    a=k.ravel();b=np.roll(k,-1,axis=1).ravel()
    f=a<b;order=np.lexsort((np.maximum(a,b),np.minimum(a,b)))
    lo=np.minimum(a,b)[order];hi=np.maximum(a,b)[order]
    twin=(lo[:-1]==lo[1:])&(hi[:-1]==hi[1:])
    assert not (twin[:-1]&twin[1:]).any()
    assert np.all(f[order[:-1][twin]]!=f[order[1:][twin]])
    single=order[~(np.r_[False,twin]|np.r_[twin,False])]
    boundary=np.zeros(len(a),bool)
    for v in (x,z):
        for lim in (v.min(),v.max()):boundary|=((v==lim)&(np.roll(v,-1,axis=1)==lim)).ravel()
    assert np.array_equal(np.sort(single),np.where(boundary)[0])
    v=k.ravel().argsort()
    error=abs(np.diff(y.ravel()[v]))[np.diff(k.ravel()[v])==0].max(initial=0.)
    assert error<=.001
    return dict(triangles=len(k),boundary=len(single),pairs=int(twin.sum()),maxY=error,areaError=diff)

def media(src):
    a,b,c=(0,12,17),(0,13,17),(0,14,17)
    m=Paired(src,64,'slow',{'pages':2})
    s=Counter();m.service(0,[a,b],set(),s);assert not m.cache and s['pairs']==1
    m.service(1,[a,b],set(),s,True)
    m.service(30,[a,b],set(),s);assert not m.cache and s['lateDrops']==2
    m.service(60,[a,b],set(),s);assert len(m.cache)==2
    tag=m.cache[a][0];seq=m.wanted[a][1]
    m.install(a,(0,m.epoch,seq-1,20480,0),61*STEP,s)
    assert m.cache[a][0] is tag and s['lateDrops']==3 and m.collision(30,40) is None
    m.service(62,[c],{a,b},s);assert not m.jobs and set(m.cache)=={a,b}
    m.service(63,[c],{b},s);m.service(100,[c],{b},s)
    assert set(m.cache)=={c,b} and s['evicted']==1
    m.f.close()
    return dict(staleRejected=s['lateDrops'],paired=s['pairs'],evictions=s['evicted'],protected=True,missingCollision=True)

def layout(src):
    meta=read(OLD/'data/pages.json');master=read(OLD/'data/master.json')
    assert sha(src/'gen/H2-32768.f32')==master['sha256']
    assert sha(src/'base.f32')==meta['base']['sha256']
    assert sha(src/'pages64.bin')==meta['64']['sha256']
    assert read(src/'pages.json')['64']['levels']==meta['64']['levels']
    result={}
    for name,levels in STUDY['ladder'].items():
        out=hashlib.sha256();size=0;segments=[]
        with (src/'pages64.bin').open('rb') as f:
            for a in meta['64']['levels']:
                if a['step'] not in levels:continue
                f.seek(a['offset']);remaining=a['paddedBytes']
                segments.append([a['step'],size,remaining])
                while remaining:
                    data=f.read(min(remaining,4<<20));assert data
                    out.update(data);size+=len(data);remaining-=len(data)
        result[name]=dict(compactHash=out.hexdigest(),pageBytes=size,includingBase=size+meta['base']['bytes'],segments=segments)
    assert result['full']['compactHash']==meta['64']['sha256']
    assert result['sparse']['includingBase']==1407882244
    return result

def controls(src,work,obs):
    from simulation import Media
    # Native plane in a tiny window of the real input, with all native vertices and one missing token.
    u,v=19456,13312;size=64
    draw=np.ones(((size//8)**2,54),'<f4')
    for k,row in enumerate(draw):
        j,i=divmod(k,size//8);x=u+8*i;z=v+8*j
        row[:3]=x,z,2
        row[4:29]=obs.src[z//2:z//2+5,x//2:x//2+5].ravel()
    x,z=u+24,v+24;h=2
    pose=[x,z,ground(obs.src,x,z)+h,h,0,45,0,0,'']
    dom=(u,v,size)
    cache={(0,u//128,v//128)}
    score=lambda d,keys:obs.assess(d,pose,24,dom,keys)[0]
    q=score(draw,cache);assert q['hits']==q['credit']>0
    q0=score(draw,set());assert q0['history']==q['hits'] and not q0['credit']
    temp=draw.copy();temp[:,29:]=0
    assert not score(temp,cache)['credit']
    # Preserve edge agreement while corrupting a single interior native target.
    temp=draw.copy();temp[0,16]+=.01
    try:score(temp,cache)
    except ValueError:pass
    else:raise AssertionError('counterfeit native target')
    return dict(nativeHits=q['hits'],missingToken=q0['credit'],incomplete=0,counterfeitRejected=True)

def extremes(src,work,obs):
    result={}
    for mode,units in [('cone',144),('hull',192),('belt',192)]:
        result[mode]={}
        for rt in ('turn','ridge','lap','walk','jitter','stress','high','edge','pressure','orient','scale','long','valley'):
            c=case(mode,rt,units=units,io='ideal',steps=1,work=40000,bias=3)
            c['yawGuard']=mode!='cone'
            sim=Cut(src,work,c,domain(32768));mx=[]
            for i,p in enumerate(cameras(rt,obs.src)):
                if i%80 and not p[-1]:continue
                sim.state={};sim.address={};sim.mem['pages']=200
                try:t=sim.update(0,p);n=t['triangles']
                except OverflowError as e:n=sum(e.args[0][1:])
                mx.append((n,i,p[5]))
            result[mode][rt]=dict(peak=max(mx),samples=mx)
            sim.finish()
    return result

def topology(src,work,obs):
    reports={}
    for ladder in STUDY['ladder']:
        c=case('whole','turn',b=2,units=144,ladder=ladder,steps=16,io='disc')
        sim=Cut(src,work,c,domain(32768))
        pose=cameras('turn',obs.src)[119]
        grid=checks=points=twos=fours=reversals=cancelled=0;worst=contact=0.
        samples=[];versions=[];end=[]
        for i in range(261):
            p=list(pose);p[4]=180 if 14<=i<24 or 105<=i<171 else 0
            t=sim.update(i,p)
            twos+=t['joins2'];fours+=t['joins4'];reversals+=t['reversals'];cancelled+=t['cancelled']
            assert {2<<k[0] for k in sim.media.seen}<=set(STUDY['ladder'][ladder])
            assert t['storedTriangles']==t['triangles']
            chk=obs.trace(sim.draw,(p[0],p[1],p[2],0,.2,4096,*sim.domain),1)[1]
            contact=max(contact,chk[0]);points+=int(chk[1])
            if i<36 or i%7==0 or 104<=i<=126 or 170<=i<=192 or i==260:
                row=incidence(sim.output);samples.append([i,row])
                vertices,complete,error=grid_check(sim)
                grid+=vertices;checks+=complete;worst=max(worst,error)
            if i in (99,103,251,260):
                versions.append(hashlib.sha256(sim.output).hexdigest())
                end.append((t['transition'],t['pendingSurface']))
        sim.finish()
        assert len(set(versions))==1 and not any(a or b for a,b in end),end
        assert reversals and (fours if ladder!='full' else twos)
        reports[ladder]=dict(frames=261,gridVertices=grid,terminal=checks,worst=worst,maxEdge=contact,contacts=points,
            joins2=twos,joins4=fours,reverseSteps=reversals,cancellations=cancelled,returnHashes=versions,probes=samples)
        print(ladder,grid,worst,contact,twos,fours,reversals,flush=True)
    return reports

if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4]);obs=Judge(src,work)
    details=dict(host=platform.platform(),cpu=__import__('os').environ.get('PROCESSOR_IDENTIFIER'),
        gcc=subprocess.check_output(['g++','--version']).decode().splitlines()[0],python=sys.version,
        numpy=np.__version__,pillow=PIL.__version__,psutil=psutil.__version__)
    evidence=dict(versions=details,adapter=controls(src,work,obs),brute=brute(obs),tokens=media(src))
    evidence['geometry']=topology(src,work,obs)
    evidence['steady']=extremes(src,work,obs)
    evidence['source']=layout(src)
    dump(out/'proof.json.gz',evidence)
    print(details,evidence['adapter'],evidence['tokens'])
