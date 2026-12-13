"""Stop a camera on the actual clock of a late page and measure its GS contribution.

This observer uses the existing optical request order. No forced page, second
source of terrain, staged pose texture or transfer shortcut. At the selected
step the tour stops. In a separate take, omit only the named decoration page.
All terrain reads and any other scenery continue normally.
"""
from paths18 import *
import numpy as np
import run18,release18,rim18,build18,build17,lab16,campaign18
from measure18 import load
from ranges18 import capture
from score18 import csvfile

# For tours with fixed input after 150, the frame budget selects the point
# to hold. The low bit selects whether to suppress a page after that point.
EARLY='--initial' in sys.argv
ARM='still18' if EARLY else 'focus18'
CHECKS=[
    ('third18','pan',284,100671490),
    ('woods18','thicket',332,100663296),
    ('woods18','thicket',335,100663296),
    ('woods18','thicket',338,100663296),
]
OUT=RESULTS/('freeze18' if EARLY else 'focus18')
def labels(name,k):
    return [f'{name}-n{2*k+84+i}_10_1_3_1012'for i in range(2)]

def choices():
    for a,name,k,key in CHECKS:
        ref=name+'-q1_10_1_3'
        c=lab16.config(ref)
        route=int(c.split()[0])
        assert route>=59
        yield a,name,k,key,ref,route

def patched(units,settings):
    original(units,settings)
    change=build18.change
    view=units['scenery18.hpp'].decode()
    view=change(view,'namespace s=seed18;','namespace s=seed18;\nstatic U omitOnHold=none;')
    view=change(view,'            const auto& slot=media.slots[i];U key=slot.key;',
        '            const auto& slot=media.slots[i];U key=slot.key;\n            if(key==omitOnHold)continue;')
    g=units['game.cpp'].decode()
    g=change(g,'        if(route>=59)settlement.update(a,route,arrival.pending,dt);',
        '''        const unsigned holdAt=(unsigned(frames)-84u)/2u;
        if(k>holdAt){}else if(route>=59)settlement.update(a,route,arrival.pending,dt);''')
    if not EARLY:
        # Merely stopping the input can cancel a predicted read, or leave
        # the previous velocity active. Continue the recorded turn for 28
        # steps. Then replay a copy of the exact pilot state on every step.
        g=change(g,'        if(k>holdAt){}else if(route>=59)',
                 '        if(route>=59)')
        marker='        shot.px=a.x;shot.pz=a.z;shot.trip=a.distance;shot.heading=a.heading;'
        g=change(g,marker,'''        static Pilot held18;
        if(k==holdAt)held18=a;
        if(k>holdAt+28)a=held18;
'''+marker)
    conditions=''.join('            if(route==%d&&holdAt==%d)flora::omitOnHold=%du;\n'%(route,k,key)
                   for a,name,k,key,ref,route in choices())
    g=change(g,'        if(parts==3)flora::forest.draw(s,media,shot);',
        '        if(k>holdAt&&(frames&1u)){\n'+conditions+'        }\n        if(parts==3)flora::forest.draw(s,media,shot);')
    if not EARLY:g=change(g,'if(k>holdAt&&(frames&1u))','if(k>holdAt+28&&(frames&1u))')
    units['scenery18.hpp']=view.encode()
    units['game.cpp']=g.encode()
original=build18.inject
def build():
    build17.metadata()
    build18.inject=patched
    path=RESULTS/ARM/'build.json'
    if not path.exists():
        build18.build(ARM,'light17',release18.MODE,release18.WORLD,release18.ART,*release18.KNOBS)
    b=doc(path)
    base=doc(RESULTS/'rim18/build.json')
    assert b['settings18']==base['settings18']
    for k in ('pages18','library18','peaks18','material17','library','input','compiler'):assert b[k]==base[k]
    assert sorted(k for k in b['source']if b['source'][k]!=base['source'][k])==['game.cpp','scenery18.hpp']
    for a,name,k,key,ref,route in choices():
        assert f'if(route=={route}&&holdAt=={k})flora::omitOnHold={key}u;'in (WORK/'build'/ARM/'src/game.cpp').read_text()
    save(OUT/'registry.json',dict(elf=b['elf'],cases=CHECKS,settings={l:lab16.config(l)for a,n,k,h in CHECKS for l in labels(n,k)}))

def shoot():
    for a,name,k,key,ref,route in choices():
        for l in labels(name,k):
            if (WORK/'hold18').exists():raise SystemExit('Paused before '+l)
            if not campaign18.complete(ARM,l):run18.job('candidate',ARM,l)
            assert campaign18.complete(ARM,l)
            assert doc(RESULTS/ARM/l/'run.json')['config']==lab16.config(l)

def presence(seq,key):
    slots=set();active=[]
    for q in seq:
        if q['done']!=0xffffffff:
            if q['evicted']!=0xffffffff:slots.remove(q['evicted'])
            slots.add(q['done'])
        active.append(key in slots)
    return np.array(active)

def review():
    results=[]
    for a,name,k,key,ref,route in choices():
        original=load(RESULTS/a/ref)[2]
        x=original[k]
        one,two=labels(name,k)
        _,_,r,l=load(RESULTS/ARM/one)
        _,_,s,h=load(RESULTS/ARM/two)
        assert not l['overflow'].any() and not h['overflow'].any()
        assert len(r)+1==len(s)==2*k+85
        u,v=(capture(ARM,t)for t in (one,two))
        old=presence(original,key)
        assert not old[k],(name,k,key)
        av=presence(r,key)&presence(s,key)[:len(r)]
        def same(o,p,fields):return all(np.array_equal(o[i],p[i])for i in fields.split())
        camera='x z eye pitch yaw px pz actorY'
        equal='active signature plan tri count pose clip submitted decor'
        idx=k//12
        if same(r[idx*12],s[idx*12],camera+' '+equal):assert np.array_equal(u[idx,:,:,:3],v[idx,:,:,:3])
        rows=[]
        for i in range(idx+1,len(u)):
            j=i*12
            if (not EARLY and j<=k+28)or not av[j]:continue
            if not same(r[j],s[j],camera+' '+equal):continue
            delta=np.max(np.abs(u[i,:,:,:3].astype('i2')-v[i,:,:,:3]),axis=2)
            move=max(abs(r[j][q]-x[q])for q in 'x z eye px pz'.split())
            q=dict(arm=a,test=name,hold=k,key=key,step=j,move=move,
                angle=max(abs(r[j][c]-x[c])for c in ('yaw','pitch')),
                waited=int(j-k),different=int(np.count_nonzero(delta)),
                eight=int(np.count_nonzero(delta>=8)),strong=int(np.count_nonzero(delta>=24)),
                peak=int(delta.max()),sprites=int(l[j]['gif'])-int(h[j]['gif']),
                terrain=int(r[j]['tri']),referenceTerrain=int(x['tri']))
            rows.append(q)
        print(name,k,int(av.sum()),'identical camera pairs',len(rows),str(rows[:1]),flush=True)
        results+=rows
    csvfile('paused',results,OUT)
if __name__=='__main__':
    rim18.configure()
    for job in [q for q in sys.argv[1:]if q!='--initial']:{'build':build,'shoot':shoot,'review':review}[job]()
