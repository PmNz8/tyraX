"""Supplemental visibility probe. Keep the house draw order, ranges and triangle counts."""
from paths18 import *
import release18 as rel,build18
import campaign18
import numpy as np
from ranges18 import capture,load
from score18 import csvfile,OUT

ON='bandsOn'
PROBE='facade18'
CASES=tuple(label+'-n360_10_1_3_1004'for label in campaign18.RANGE[-4:])
BANDS=[(0,600),(600,800),(800,1000),(1000,1100),(1100,1200),(1200,1300),(1300,1400),
       (1400,1500),(1500,1600),(1600,1700),(1700,1850),
       (600,1000),(1000,1500),(1500,1850),(1000,4097),(1300,4097),(1500,4097),
       (0,0),(0,4097)]

HEADER="""
namespace study::facade18 {
    struct Token {unsigned id,lod;float x,z,r2,box2;unsigned removed;};
    static_assert(sizeof(Token)==28);
    inline int take=-1;
    inline Token ledger[53][32]{};
    constexpr unsigned ranges[][2]={@ranges@};
    inline bool skip(int stage,unsigned j,float r2){
        if(stage>=20)return stage-20==int(j);
        if(stage<1)return false;
        const auto& d=ranges[stage-1];
        return r2>=d[0]*d[0]&&r2<d[1]*d[1];
    }
}
""".replace('@ranges@',','.join('{%d,%d}'%(lo,hi)for lo,hi in BANDS))

CORNERS="""
            // Always expand the current house before the diagnostic. This
            // also restores any positions changed for the previous capture.
            expand(q,s,item,false);
            if(facade18::take>=0){
                const int stage=facade18::take;
                if(stage>=53||j>=32)abort();
                const auto& site=data->site[id];
                float dx=site.x-c.x,dz=site.z-c.z,rr=dx*dx+dz*dz;
                const bool mask=facade18::skip(stage,j,rr);
                facade18::ledger[stage][j]={id+1,lod,site.x,site.z,rr,item.d2,unsigned(mask)};
                if(mask){
                    // Hide just these triangles, after visibility, LOD, ordering
                    // and capacity decisions. Keep every bag, UV and index.
                    auto* pos=village.pos+village.used;
                    for(U k=1;k<mesh(id,lod).corners;k++)
                        pos[k].set(pos[0].x,pos[0].y,pos[0].z,1);
                }
            }"""
SAVE="""
    {
        auto* file=fopen("host:H18.depth","wb");
        if(!file||fwrite(facade18::ledger,1,sizeof(facade18::ledger),file)!=sizeof(facade18::ledger)||fclose(file))abort();
    }"""

def build():
    saved=build18.inject
    def inject(units,options):
        saved(units,options)
        units['config.hpp']+=HEADER.encode()
        def patch(path,old,new):
            units[path]=build18.change(units[path].decode(),old,new).encode()
        before='        if(parts)scene.prepare(shot,a,s,dt);'
        patch('game.cpp',before,'        facade18::take=k>=148&&k%4==0?I((k-148)/4):-1;\n'+before)
        patch('game.cpp','    flora::forest.save();','    flora::forest.save();'+SAVE)
        patch('buildings16.inc','            if(Stats||!hit)expand(q,s,item,hit);',CORNERS)
    try:
        build18.inject=inject
        build18.build(PROBE,'light17',rel.MODE,rel.WORLD,rel.ART,*rel.KNOBS,*rel.OPTIONS[ON])
    finally:build18.inject=saved
    compare_units()

def compare_units():
    base,probe=[doc(RESULTS/a/'build.json')for a in (ON,PROBE)]
    delta=sorted(k for k in base['source']if base['source'][k]!=probe['source'][k])
    assert delta==['buildings16.inc','config.hpp','game.cpp'],delta
    for k in ('settings18','pages18','library18','peaks18','compiler','input','material17'):
        assert base[k]==probe[k]
    return dict(control=base['elf'],probe=probe['elf'],units={k:probe['source'][k]for k in delta})

def shoot():
    import run18
    compare_units()
    for label in CASES:
        for a in (ON,PROBE):
            if not campaign18.complete(a,label):run18.job('candidate',a,label)
            assert campaign18.complete(a,label)
        source=WORK/'runs'/PROBE/label/'elf/H18.depth'
        target=RESULTS/PROBE/label/'H18.depth'
        if not target.exists():write(target,source.read_bytes())
        assert entry(source)==entry(target)

def footprint(up,down):
    delta=np.abs(up[:,:,:3].astype('i2')-down[:,:,:3]).max(axis=2)
    y,x=np.nonzero(delta>=8)
    return dict(pixels=int(np.count_nonzero(delta)),eight=len(x),strong=int((delta>=24).sum()),
                most=int(delta.max()),xLo=int(x.min()) if len(x)else None,yLo=int(y.min()) if len(y)else None,
                xHi=int(x.max()) if len(x)else None,yHi=int(y.max())if len(y)else None)

def review():
    from stats16 import companion
    out=[];inventory={}
    for label in CASES:
        case=label.split('-')[0]
        short=label.replace('-n360','-n228')
        on,off=(capture(a,label) for a in (ON,PROBE))
        base,sites=load(RESULTS/ON/label)[2:]
        check,mask=load(RESULTS/PROBE/label)[2:]
        events=companion(RESULTS/ON/label,base,True)['history']
        assert events==companion(RESULTS/PROBE/label,check,True)['history']
        reference=capture(ON,short)
        bare=capture('bandsOff',short)
        entries=np.frombuffer((RESULTS/PROBE/label/'H18.depth').read_bytes(),
             dtype=np.dtype([(s,'<u4' if s in ('id','lod','removed')else '<f4')for s in ('id','lod','x','z','r2','box2','removed')])).reshape(53,32)
        assert len(on)==len(off)==90 and len(reference)==len(bare)==57
        n=base[148]['submitted']
        assert 0<n<=32 and np.all(entries[:,:n]['id']) and not np.any(entries[:,n:]['id'])
        assert len(set(entries[0,:n]['id']))==n
        films={}
        for arm in (ON,PROBE):
            p=WORK/'runs'/arm/label/'elf/H6.gs'
            films[arm]=entry(p)
        inventory[case]=dict(count=int(n),depth=entry(RESULTS/PROBE/label/'H18.depth'),rgb=films)
        for t in range(53):
            k=148+4*t
            r,q=base[k],check[k]
            assert not r['screen']&1 and not q['screen']&1
            for key in 'x z eye pitch yaw px pz actorY pose tri count active plan decor signature nearest farthest n0 n1 n2 submitted'.split():
                assert np.array_equal(r[key],q[key]),(label,k,key)
            assert not sites[k]['overflow']
            for key in sites.dtype.names:
                if key not in ('project','submit'):assert sites[k][key]==mask[k][key],(label,k,key)
            assert n==r['submitted']
            data=entries[t,:n]
            assert events[k]=={int(v['id'])-1:int(v['lod'])+1 for v in data}
            for key in ('id','lod','x','z','r2','box2'):
                assert np.array_equal(entries[0,:n][key],data[key]),(label,k,key)
            dist=np.sqrt(data['r2'].astype(float))
            verify=np.hypot(data['x'].astype(float)-r['x'],data['z'].astype(float)-r['z'])
            assert np.max(np.abs(dist-verify))<.005,(label,dist,verify)
            boxes=np.sqrt(data['box2'].astype(float))
            assert abs(float(boxes.min())-r['nearest'])<.002 and abs(float(boxes.max())-r['farthest'])<.002
            if t==0 or t==52:
                lo=hi=None;kind='same';expected=np.zeros(n,bool)
            elif t<20:
                lo,hi=BANDS[t-1];kind='ring'
                expected=(dist>=lo)&(dist<hi)
            else:
                lo=hi=None;kind='single' if t-20<n else 'empty'
                expected=np.arange(n)==t-20
            assert np.array_equal(data['removed'],expected)
            fp=footprint(on[k//4],off[k//4])
            if not np.any(expected):assert not fp['pixels'],(label,k,fp)
            if k<=224:
                assert np.array_equal(on[k//4,:,:,:3],reference[k//4,:,:,:3]),(label,k,'baseline')
            if k==224:
                assert np.array_equal(off[k//4,:,:,:3],bare[k//4,:,:,:3]),(label,k,'withhold all')
            index=np.flatnonzero(expected)
            row=dict(test=case,k=k,kind=kind,lo=lo,hi=hi,n=int(n),hidden=len(index),
                first=float(dist[index].min())if len(index)else None,last=float(dist[index].max())if len(index)else None,
                selected=' '.join(str(int(data[j]['id'])-1)for j in index),**fp)
            if kind=='single':
                j=t-20
                row.update(site=int(data[j]['id'])-1,lod=int(data[j]['lod']),distance=float(dist[j]),
                           box=float(boxes[j]),x=float(data[j]['x']),z=float(data[j]['z']))
            out.append(row)
        single=[v for v in out if v['test']==case and v['kind']=='single']
        print(case,n,[max([round(v['distance'],1)for v in single if v['eight']>=lim],default=None)
                       for lim in (1,4,10,20)],flush=True)
    identity=compare_units()
    csvfile('facade',out)
    save(OUT/'facade.json',dict(**identity,inputs=inventory,program=entry(Path(__file__))))

if __name__=='__main__':
    for action in sys.argv[1:]:
        {'build':build,'shoot':shoot,'review':review}[action]()
