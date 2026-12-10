"""Build the native input and a separate, reproducible host witness from unmodified C1."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
OLD=D.parent/'large-maps-4'
sys.path.insert(0,str(OLD))
from fixtures import *
STUDY=read(D/'plan.json')
def capture5(src,work,dst):
    dst.mkdir(parents=True,exist_ok=True)
    inputs4=read(OLD/'MANIFEST.json')['omitted']
    for name,r in inputs4.items():assert sha(src/name)==r['sha256']
    base=(src/'base.f32').read_bytes()
    tap=work/'golden';lib=tap/'c1';lib.mkdir(parents=True,exist_ok=True)
    (lib/'source.txt').write_text(build4.sources())
    (lib/'memo.cpp').write_text('''#include "bridge.cpp"
API void memo(I* q,float* values){
    q[0]=picker.x;q[1]=picker.z;q[2]=picker.dir;q[3]=picker.tilt;q[4]=picker.model;
    for(I i=0;i<core.n;i++){
        auto& g=core.grids[core.positions[i]];
        for(auto ptr:{g.h.data(),g.lo.data(),g.hi.data()})values=std::copy_n(ptr,81,values);
    }
}
''')
    subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-static','-shared','-I'+str(OLD),
        str(lib/'memo.cpp'),'-o',str(lib/'engine.dll')],check=True)
    frozen=read(OLD/'ee/replay.json.gz')
    old={x['name']:x for x in frozen['tapes'] if x['arm']=='C1'}
    pages=[];places=[];index={}
    def page(sim,k):
        if k not in index:
            index[k]=len(pages)
            data=sim.media.cache[k][0].tobytes();assert len(data)==16900
            pages.append(data)
            places.append(dict(key=k,step=2<<k[0],x=(128<<k[0])*k[1],z=(128<<k[0])*k[2],
                               source=sim.media.where(k)+16,sha256=hashlib.sha256(data).hexdigest()))
        return index[k]
    windows={**PLAN['ee'],**STUDY['additional']}
    groups=defaultdict(list)
    for name,(rt,a,n,*opt) in windows.items():groups[rt,opt[0] if opt else 7168].append((name,a,n))
    samples={};bodies={};previous=0
    source=np.memmap(src/'gen/H2-32768.f32','<f4','r',shape=(16385,16385))
    for (rt,cap),cuts in groups.items():
        c=inputs('C1',rt,cap=cap)
        sim=runtime(src,tap,'C1',rt,c);sim.lib.memo.argtypes=[C.c_void_p,C.c_void_p]
        reference=raw(OLD/'results','C1',rt,cap=cap)['trace']
        poses4=poses(rt,source)
        for i,p in enumerate(poses4[:max(a+n for label,a,n in cuts)]):
            boost=not sim.admitted and p[6]*p[6]+p[7]*p[7]>=400 and p[3]<=16
            t=advance(sim,i,p,rt)
            assert crc(sim.output)==reference['crc'][i] and t['unsafe']==reference['unsafe'][i],(rt,i)
            for label,a,n in cuts:
                if not max(a-1,0)<=i<a+n:continue
                seed=i<a
                if i==max(a-1,0):
                    samples[label]=[];bodies[label]=bytearray()
                body=bodies[label]
                count=len(sim.state);grids=np.empty((count,3,81),'<f4');memo=np.zeros(5,'<i4')
                sim.lib.memo(memo.ctypes.data,grids.ctypes.data)
                ready=[k for k in dict.fromkeys(map(sim.bank,[*sim.state,*sim.wanted])) if k in sim.media.cache]
                keys=[(ident(k),page(sim,k)) for k in ready]
                state=ints([(ident(k),q)for k,q in sim.state.items()])
                plan=ints([ident(k) for k in sim.wanted])
                body.extend(struct.pack('<8d',*p[:6],math.radians(p[4]),math.radians(p[5])))
                body.extend(ints([i,*[int(v)&0xffffffff for v in memo],len(keys),count,len(sim.wanted),crc(state),crc(plan),
                    t['triangles'],t['blendVertices'],t['prepared'],int(seed),t['discarded'],sim.cfg['ceiling'],int(boost)]))
                body.extend(ints(keys))
                if seed:body.extend(state)
                y=sim.output[:,:,1].copy().tobytes();xz=sim.output[:,:,[0,2]].astype('<i2').tobytes()
                row=dict(frame=i,seed=seed,pose=p,cache=memo.tolist(),state=crc(state),selection=crc(plan),
                    published=count,ready=keys,triangles=t['triangles'],prepared=t['prepared'],blend=t['blendVertices'],
                    discarded=t['discarded'],flips=t['flip'],evicted=t['evicted'],installs=t['completed'],
                    collision=sim.collision,under=sim.under,stream=crc(sim.output),grid=crc(grids),y=crc(y),xz16=crc(xz),
                    slots=len(sim.media.cache),limit=sim.cfg['ceiling'],boost=bool(boost),blocked=t['unsafe'],kept=t['kept'],
                    projected=t['projected'],counts=t['counts'],motion=t['motion'],hits=reference['hits'][i],credit=reference['credit'][i])
                if label in old:
                    r=next(q for q in old[label]['rows'] if q['frame']==i)
                    for key in ('pose','cache','state','selection','triangles','prepared','blend','discarded','stream','grid','y'):
                        assert r[key]==row[key],(label,i,key)
                    assert [(k,frozen['pages'][idx]['sha256'])for k,idx in r['ready']]==[(k,places[idx]['sha256'])for k,idx in keys]
                    previous+=int(not seed)
                samples[label].append(row)
                if not seed:
                    with (tap/(label+'.ref')).open('wb' if i==a else 'ab')as f:
                        f.write(grids.tobytes());f.write(y);f.write(xz)
        sim.finish();print(rt,cap,len(pages),flush=True)
    assert previous==33
    blob=bytearray(ints([0x48354545,len(windows),len(pages),len(base)])+base+b''.join(pages))
    blob+=bytes(-len(blob)%16);tapes=[]
    with (work/'witness.bin').open('wb') as ref:
        for i,(name,(rt,a,n,*opt)) in enumerate(windows.items()):
            body=bodies[name];body+=bytes(-len(body)%16)
            group=2 if name in STUDY['long'] else int(name not in old)
            tapes.append(dict(id=i,name=name,route=rt,first=a,n=n,group=group,offset=len(blob),ref=ref.tell(),rows=samples[name]))
            blob.extend(ints([i,group,a,n,opt[0] if opt else 7168,len(body),int(name in STUDY['screen']),0])+body)
            with (tap/(name+'.ref')).open('rb') as f:shutil.copyfileobj(f,ref)
    (dst/'replay.bin').write_bytes(blob)
    dump(dst/'replay.json.gz',dict(tapes=tapes,pages=places,source=inputs4,code=code(),fixture=sha(D/'tape.py'),
        plan=sha(D/'plan.json'),witness=sha(work/'witness.bin'),bytes=len(blob),sha256=sha(dst/'replay.bin')))
    print('Exact legacy C1',previous,'tapes',len(tapes),'payloads',len(places),'bytes',len(blob),'witness',(work/'witness.bin').stat().st_size)
if __name__=='__main__':
    import shutil
    capture5(*map(Path,sys.argv[1:4]))
