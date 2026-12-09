"""Replay inputs are independent of audit references. Store only pages used by the local cut."""
from campaign import *
import struct,subprocess
from collections import defaultdict
def ident(k):return (k[0]<<24)|(k[1]<<12)|k[2]
def ints(data):return np.array(data,dtype='<u4').tobytes()
def crc(data):return zlib.crc32(data)
def capture(src,work,out):
    dst=out/'ee';dst.mkdir(parents=True,exist_ok=True)
    index={};pages=[];places=[];tapes=[];audit=[];expect={}
    assert sha(src/'gen/H2-32768.f32')==MASTER
    assert sha(src/'pages64.bin')=='71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23'
    base=(src/'base.f32').read_bytes()
    assert hashlib.sha256(base).hexdigest()=='a8ddff322b2bdc91a3b8dc9af7d2e8adfd6e25092b4388c36fda26975c220855'
    def page(sim,k):
        if k not in index:
            index[k]=len(pages)
            raw=sim.media.cache[k][0].tobytes();assert len(raw)==16900
            pages.append(raw)
            places.append(dict(key=k,step=2<<k[0],x=(128<<k[0])*k[1],z=(128<<k[0])*k[2],
                               source=sim.media.where(k)+16,sha256=hashlib.sha256(raw).hexdigest()))
        return index[k]
    # Reading back the exact planner cache avoids any assumptions about the yaw hysteresis.
    tap=work/'tap';tap.mkdir(exist_ok=True)
    (tap/'tap.cpp').write_text('''#include "bridge.cpp"
API void memo(I* q,float* values){
    q[0]=picker.x;q[1]=picker.z;q[2]=picker.dir;q[3]=picker.tilt;q[4]=picker.model;
    for(I i=0;i<core.n;i++){
        auto& g=core.grids[core.positions[i]];
        for(auto ptr:{g.h.data(),g.lo.data(),g.hi.data()})values=std::copy_n(ptr,81,values);
    }
}
''')
    for arm in GROUP:
        part=tap/arm;folder=part/('c1' if arm=='C1' else 'n1');folder.mkdir(parents=True,exist_ok=True)
        if arm=='C1':(folder/'source.txt').write_text(build4.sources())
        subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-static','-shared','-I'+str(HOME if arm=='C1' else HERE),
            str(tap/'tap.cpp'),'-o',str(folder/'engine.dll')],check=True)
        groups=defaultdict(list)
        for label,(rt,a,n,*opt) in PLAN['ee'].items():groups[rt,opt[0] if opt else 7168].append((label,a,n))
        for (rt,cap),windows4 in groups.items():
            c=inputs(arm,rt,cap=cap);sim=runtime(src,part,arm,rt,c)
            sim.lib.memo.argtypes=[C.c_void_p,C.c_void_p]
            golden=None if arm=='C1' else pull(HERE/'results',arm,rt,cap=cap)['trace']
            track=poses(rt,Atlas(src,work).src)
            for i,p in enumerate(track[:max(a+n for label,a,n in windows4)]):
                t=sim.update(i,p)
                for label,a,n in windows4:
                    if not max(a-1,0)<=i<a+n:continue
                    seed=i<a
                    if i==max(a-1,0):
                        aa=len(tapes);raw=bytearray();rows=[]
                        tapes.append((arm,label,rt,a,n,cap,raw,rows))
                    if golden:
                        for k in ('triangles','prepared','blendVertices','active','changedDecision','transition','discarded','gap'):
                            assert golden[k][i]==t[k],(arm,i,k)
                    count=len(sim.state);grids=np.empty((count,3,81),'<f4');memo=np.zeros(5,'<i4')
                    sim.lib.memo(memo.ctypes.data,grids.ctypes.data)
                    # Only intersection with the current active or requested set can affect this update.
                    ready=[k for k in dict.fromkeys(map(sim.bank,[*sim.state,*sim.wanted])) if k in sim.media.cache]
                    keys=[(ident(k),page(sim,k)) for k in ready]
                    state=ints([(ident(k),q)for k,q in sim.state.items()])
                    plan=ints([ident(k) for k in sim.wanted])
                    raw.extend(struct.pack('<8d',*p[:6],math.radians(p[4]),math.radians(p[5])))
                    raw.extend(ints([i,*[int(v)&0xffffffff for v in memo],len(keys),count,len(sim.wanted),crc(state),crc(plan),
                                     t['triangles'],t['blendVertices'],t['prepared'],int(seed),t['discarded']]))
                    raw.extend(ints(keys))
                    if seed:raw.extend(state)
                    row=dict(frame=i,seed=seed,pose=p,cache=memo.tolist(),state=crc(state),selection=crc(plan),
                        published=count,ready=keys,triangles=t['triangles'],prepared=t['prepared'],blend=t['blendVertices'],
                        discarded=t['discarded'],flips=t['flip'],evicted=t['evicted'],installs=t['completed'],
                        retired=t['retirements'],collision=sim.collision,under=sim.under,stream=crc(sim.output),
                        xz=crc(sim.output[:,:,::2].copy()),grid=crc(grids),y=crc(sim.output[:,:,1].copy()),
                        phase=crc(state),mapSlots=len(sim.media.cache))
                    rows.append(row)
                    if not seed:
                        key=f'{aa}_{i}'
                        expect[key+'_grid']=grids;expect[key+'_y']=sim.output[:,:,1].copy()
                        expect[key+'_xz']=sim.output[:,:,[0,2]].astype('<i2')
            sim.finish()
            print(arm,rt,cap,len(pages),flush=True)
    header=ints([0x48344545,len(tapes),len(pages),len(base)])
    blob=bytearray(header+base+b''.join(pages));blob+=bytes(-len(blob)%16)
    for idx,(arm,label,rt,a,n,cap,raw,rows) in enumerate(tapes):
        raw+=bytes(-len(raw)%16)
        audit.append(dict(id=idx,arm=arm,name=label,route=rt,first=a,n=n,limit=cap,offset=len(blob),size=32+len(raw),rows=rows))
        blob.extend(ints([idx,GROUP.index(arm),a,n,cap,len(raw),0,0])+raw)
    (dst/'replay.bin').write_bytes(blob)
    np.savez_compressed(dst/'witness.npz',**expect)
    dump(dst/'replay.json.gz',dict(tapes=audit,pages=places,master=MASTER,code=code(),fixture=sha(HOME/'fixtures.py'),
        pageImage=sha(src/'pages64.bin'),base=sha(src/'base.f32'),bytes=len(blob),sha256=sha(dst/'replay.bin')))
    print(len(audit),len(pages),len(blob))
if __name__=='__main__':capture(*map(Path,sys.argv[1:4]))
