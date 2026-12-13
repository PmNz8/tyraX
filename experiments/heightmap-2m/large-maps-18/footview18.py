"""Replay selected risky placements, keeping the camera and post-cap terrain accountable.

The third view is a test of a different vertical placement in a single frame.
The playable program never snaps objects to the current level of detail.
"""
from paths18 import *
import collections,gzip,struct,numpy as np
import run18,release18 as rel,build18,campaign18,lab16
from measure18 import load
from score18 import OUT,csvfile
from ranges18 import capture
from facade18 import footprint

ARM='footview'
SOURCE=HERE/'results/offsets18.json'
SAMPLES=doc(SOURCE)
assert len(SAMPLES)==15

def selected():
    by=collections.defaultdict(list)
    for i,t in enumerate(SAMPLES):
        group=by[(t['test'],t['k'])]
        yield i,len(group),t
        group.append(i)

def jobs():
    for name in dict.fromkeys(t['test'] for t in SAMPLES):
        for take in range(1,6):
            items=[(i,t)for i,j,t in selected()if t['test']==name and j==(1 if take>=4 else 0)]
            if items:yield name+'_'+str(1000+take),take,sorted(items,key=lambda pair:pair[1]['k'])

HEADER="""
namespace study::flora::footview {
    struct Spot {
        unsigned route,k,second,level;
        float x,z,y,surface;
    };
    constexpr Spot cases[]={
@cases@
    };
    static int index=-1;
    static unsigned action=0,hits=0;
    static float screen[5]{};
    inline void set(unsigned route,unsigned k,unsigned take){
        action=take==1001?0:take==1002||take==1004?1:2;
        index=-1;hits=0;
        for(unsigned i=0;i<sizeof(cases)/sizeof(cases[0]);i++){
            const Spot& r=cases[i];
            if(route==r.route&&k==r.k&&r.second==unsigned(take>=1004))index=int(i);
        }
    }
}
"""

# The projector reads q.y through a vector load. Redirect only the selected
# entry. Do not edit the cached district, the height map or the pose history.
VISIT="""                const auto& original18=tile.p[k];
                alignas(16) Plant18 local18;
                const Plant18* selected18=&original18;
                if(footview::index>=0){
                    const auto& ref=footview::cases[footview::index];
                    if(ref.level==unsigned(individual?8:l)&&ref.x==original18.x&&ref.z==original18.z){
                        if(ref.y!=original18.y)abort();
                        ++footview::hits;
                        float dx18=ref.x-clip.x,dz18=ref.z-clip.z;
                        const float depth18=sprites.wx*dx18+sprites.wz*dz18;
                        const float y18=sprites.ux*dx18+sprites.uz*dz18;
                        const float x18=sprites.rx*dx18+sprites.rz*dz18;
                        for(unsigned it=0;it<2;it++){
                            float dy18=(it?ref.surface:ref.y)-clip.y;
                            float inverse18=1.f/(depth18+sprites.wy*dy18);
                            footview::screen[2*it]=224.f+(x18*inverse18)/16.f;
                            footview::screen[2*it+1]=224.f+((y18+sprites.uy*dy18)*inverse18)/16.f;
                        }
                        footview::screen[4]=original18.icon.bottom;
                        if(footview::action==1)continue;
                        if(footview::action==2){
                            local18=original18;
                            local18.y=ref.surface;
                            selected18=&local18;
                        }
                    }
                }
                const auto& q=*selected18;"""
SHOT=r"""        if(capture&&flora::footview::index>=0){
            using namespace flora::footview;
            printf("H18 FOOT %u %d %u %u %.5f %.5f %.5f %.5f %.5f\n",k,flora::footview::index,action,hits,
                screen[0],screen[1],screen[2],screen[3],screen[4]);
            photograph(k);
        }"""

# The EE toolchain can truncate a decimal literal to the previous float.
# Use the exact binary32 value and verify the linked table before any replay.
def f32(n):return float(np.float32(n)).hex()+'f'

def verify_table():
    records=b''.join(struct.pack('<4I4f',v['route'],v['k'],other,v['level'],
                          *(v[k]for k in ('x','z','y','surface')))for i,other,v in selected())
    image=(WORK/'builds'/ARM/'H6.elf').read_bytes()
    assert image.count(records)==1, 'linked coordinates differ from the original observations'
    return digest(records)

def build():
    saved=build18.inject
    def inject(units,options):
        saved(units,options)
        spec='\n'.join('        {%d,%d,%d,%d,%s},'%(v['route'],v['k'],other,v['level'],
                    ','.join(f32(v[k])for k in ('x','z','y','surface')))for i,other,v in selected())
        units['config.hpp']+=HEADER.replace('@cases@',spec).encode()
        def patch(path,old,new):
            units[path]=build18.change(units[path].decode(),old,new).encode()
        patch('walk18.inc','                const auto& q=tile.p[k];',VISIT)
        key='        if(parts==3)flora::forest.draw(s,media,shot);'
        patch('game.cpp',key,'        flora::footview::set(route,k,photos);\n'+key)
        patch('game.cpp','        if(capture&&(photos>1000?k%(photos-1000)==0:i>=0&&i%photos==0))photograph(k);',SHOT)
    try:
        build18.inject=inject
        build18.build(ARM,'verifyLight',rel.MODE,rel.WORLD,rel.ART,*rel.KNOBS)
    finally:build18.inject=saved
    compare_units()

def compare_units():
    base,probe=[doc(RESULTS/a/'build.json')for a in ('witness18',ARM)]
    delta=sorted(k for k in base['source']if base['source'][k]!=probe['source'][k])
    assert delta==['config.hpp','game.cpp','walk18.inc'],delta
    for k in ('settings18','pages18','library18','peaks18','compiler','input','material17'):
        assert base[k]==probe[k]
    return dict(control=base['elf'],probe=probe['elf'],units={k:probe['source'][k] for k in delta},
                samples=entry(SOURCE),table=verify_table())

def shoot():
    compare_units()
    cases=doc(RESULTS/'campaign18.json')
    for l,take,items in jobs():
        if not campaign18.complete(ARM,l):run18.job('candidate',ARM,l)
        assert campaign18.complete(ARM,l)
        p=RESULTS/ARM/l
        actual=doc(p/'run.json')['config'].split()
        ref=items[0][1]
        expected=cases[ref['reference']+'/'+ref['test']]['config'].split()
        assert actual[:-1]==expected[:-1] and int(actual[-1])==1000+take
        assert len(capture(ARM,l))==len(items)
        assert (p/'H6.xyz.gz').is_file()

def retrieve(arm,label):
    directory=RESULTS/arm/label
    _,_,rows,plants=load(directory)
    with gzip.open(directory/'H6.xyz.gz') as f:
        vertices={}
        for r in rows:
            if r['witness']:
                v=f.read(r['tri']*48)
                assert len(v)==r['tri']*48
                vertices[r['k']]=digest(v)
        assert not f.read(1)
    return rows,plants,vertices

def checks(a,b,k):
    r,p,h=a
    s,q,t=b
    fields='x z eye pitch yaw px pz actorY pose tri count active plan decor signature nearest farthest submitted'.split()
    different=[f for f in fields if not np.array_equal(r[k][f],s[k][f])]
    if h.get(k)!=t.get(k)or k not in t:different.append('vertices')
    return different

def review():
    results=[];data={};logs={}
    for l,take,items in jobs():
        pair=retrieve(ARM,l)
        raw=capture(ARM,l)
        assert len(raw)==len(items)
        messages=[s.split() for s in (RESULTS/ARM/l/'H18.log').read_text().splitlines() if s.startswith('FOOT ')]
        assert len(messages)==len(items),(l,messages)
        logs[l]=dict(trace=entry(RESULTS/ARM/l/'H6.bin.gz'),rgb=entry(WORK/'runs'/ARM/l/'elf/H6.gs'))
        for offset,((i,obj),msg) in enumerate(zip(items,messages)):
            _,step,idx,op,count,*numbers=msg
            assert int(step)==obj['k'] and int(idx)==i
            assert int(op)==(0 if take==1 else 1 if take in (2,4) else 2)
            assert int(count)in (0,1),(l,i,count)
            data[l,offset]=(pair,raw[offset],int(count),list(map(float,numbers)))
    # The same reference frame may contain two risky objects. For the second,
    # use the same intact render but its own hide / move pair.
    def trial(i,take):
        selected=SAMPLES[i]
        t=selected['test']
        label=t+'_'+str(1000+take)
        index=next(j for l,mode,items in jobs()if l==label for j,(s,y)in enumerate(items)if y['k']==selected['k'])
        return (label,index,*data[label,index])
    baselines={}
    for i,second,obj in selected():
        k=obj['k']
        ref=obj['reference'],obj['test']
        if ref not in baselines:baselines[ref]=retrieve(*ref)
        a,b,c=(trial(i,t) for t in (1,2+2*second,3+2*second))
        before=checks(baselines[ref],a[2],k)
        omit=checks(a[2],b[2],k)
        move=checks(a[2],c[2],k)
        row=dict(**obj,i=i,before=' '.join(before),omit=' '.join(omit),move=' '.join(move),
                 base=a[0],baseIndex=a[1],without=b[0],withoutIndex=b[1],seated=c[0],seatedIndex=c[1],
                 hitsOff=b[4],hitsDown=c[4])
        ok=not (omit or move) and b[4]==c[4]==1 and b[5]==c[5]
        for triple in (a,b,c):assert not triple[2][1][k]['overflow']
        if ok:
            x,y,gx,gy,bottom=b[5]
            old=footprint(a[3],b[3]);new=footprint(c[3],b[3]);shift=footprint(a[3],c[3])
            # An opaque pixel in a column does not establish a 3D foot contact.
            # Report both raw screen positions and what actually survived GS.
            def bottom_row(full):
                changed=(np.abs(b[3][:,:,:3].astype('i2')-full[:,:,:3]).max(2)>=8)
                z,u=np.nonzero(changed)
                near=z[np.abs(u+.5-x)<=2.5]
                if not len(near):return None
                return float(gy-1-max(near))
            row.update(px=x,py=y,groundX=gx,groundY=gy,iconBase=bottom,
                       offsetPx=float(np.hypot(x-gx,y-gy)),remaining=bottom_row(a[3]),after=bottom_row(c[3]))
            for name,d in [('old',old),('new',new),('shift',shift)]:
                row.update({name+n.title():v for n,v in d.items()})
        print(i,ref[1],k,'reference',before,'comparable',ok,'old / new / shifted',
              [row.get(z+'Eight')for z in ('old','new','shift')],flush=True)
        results.append(row)
    csvfile('footview',results)
    save(OUT/'footview.json',dict(**compare_units(),records=results,identities=logs,script=entry(Path(__file__))))

if __name__=='__main__':
    for action in sys.argv[1:]:
        {'build':build,'shoot':shoot,'review':review}[action]()
