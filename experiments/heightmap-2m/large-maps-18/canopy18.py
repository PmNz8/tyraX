"""Selected after the rim tours to combine active terrain pressure, forest, settlement and turns."""
from paths18 import *
import release18,campaign18,routes18,run18,lab16,build17,build18,rim18
import numpy as np
from measure18 import load,EXTENDED
from receipt18 import translation
POSITIONS=[
    ('gables',19424,12966,46.76,49,93,0,870),
    ('spokes',19106,13137,24.38,46,93,0,870),
    ('watch',18944,13227,29.51,46,93,0,870),
    ('orchard',19371,13029,29.12,46,85,0,870),
    ('woodpass',18767,12669,51.32,52,93,0,870),
    ('millwood',21152,12196,68.25,49,93,0,870),
    ('wallwood',31291,7734,244.41,46,93,0,870),
    ('perch',9512,23804,20.7,48.1,85,0,870)
]
PHOTO=('gables','watch','wallwood','woodpass')
OLD=rim18.OLD+len(rim18.POSITIONS)
assert OLD==155
REFERENCE=HERE/'results/canopy18.json'

def install(units,change):
    previous=routes18.SHOTS[:]
    try:
        routes18.SHOTS+=rim18.POSITIONS+POSITIONS
        rim18.original(units,change)
    finally:routes18.SHOTS[:]=previous
    key='        p.legs=k/90;p.drive(dt,f,0,turn,look,toggle,fastChange,true,rise);'
    txt=units['routes16.hpp'].decode()
    extra="""        if(route>=155){
            // Look both ways, recross the start with the other stick
            // input, then move toward the same town with the camera free.
            turn=k<40?0.:k<77?1.:k<151?-1.:k<188?1.:
                 k<219?0.:k<277?-1.60:k<393?1.60:k<451?-1.60:
                 k<497?0.:k<561?1.:k<689?-1.:1.;
            f=k<451?0.:1.;
            fastChange=k==558;
            rise=k>=581&&k<667?-1:0;
        }
"""
    units['routes16.hpp']=change(txt,key,extra+key).encode()

def jobs():
    for i,(name,*_)in enumerate(POSITIONS):
        for a in (('canopyC','canopy18')if i%2==0 else ('canopy18','canopyC')):
            yield 'canopy',a,name+'-q1_10_1_3'

def configure():
    lab16.ROUTES.update({q[0]:(i+OLD,q[-1])for i,q in enumerate(POSITIONS)})
    campaign18.PAIRS['canopy18']='canopyC'
    if 'canopyC' not in campaign18.CONTROLS:campaign18.CONTROLS.append('canopyC')

def prepare():
    configure()
    routes18.install=install
    build17.metadata()
    for arm,mode in [('canopyC','0'),('canopy18',release18.MODE)]:
        path=RESULTS/arm/'build.json'
        if not path.exists():
            build18.build(arm,'light17',mode,release18.WORLD,release18.ART,*(release18.KNOBS if mode!='0'else []))
        b=doc(path)
        base=doc(RESULTS/('woods18' if arm=='canopy18'else 'control18')/'build.json')
        for k in ('settings18','pages18','library18','peaks18','material17','library','input','compiler'):
            assert b.get(k)==base.get(k)
        assert sorted(k for k in b['source']if b['source'][k]!=base['source'][k])==['game.cpp','routes16.hpp']
    save(RESULTS/'canopy18.json',[dict(group=g,arm=a,test=l,config=lab16.config(l))for g,a,l in jobs()])

def seal(init=False):
    proof=dict(arms={a:translation(a) for a in ('canopyC','canopy18')},cases=entry(RESULTS/'canopy18.json'))
    save(RESULTS/'envelope18.json',proof)
    if init:
        if REFERENCE.exists():raise FileExistsError(REFERENCE)
        save(REFERENCE,proof)
    assert proof==doc(REFERENCE)
    print('Selected pressure runs verified',sha(REFERENCE),flush=True)

def acquire(stills=False):
    configure()
    for g,a,l in jobs():
        if stills:
            if l.split('-')[0]not in PHOTO:continue
            l+='_1015'
        if not campaign18.complete(a,l):
            if (WORK/'hold18').exists():raise SystemExit('Paused before '+l)
            run18.job('candidate' if a=='canopy18' else 'original',a,l)
        assert campaign18.complete(a,l)
        p=RESULTS/a/l
        assert doc(p/'run.json')['config']==lab16.config(l)
        if a=='canopy18':
            m,t,x,v=load(p)
            assert v.dtype==EXTENDED and not v['overflow'].any()
            if stills:continue
            print('Concurrence',l,sum(j>=150 and r['pressure'] and r['submitted']>0 and int(y['tree1'])>=50
                  for j,(r,y) in enumerate(zip(x,v,strict=True))),flush=True)
            assert doc(RESULTS/'stats16'/a/(l+'.json'))['pop']['visible']['service']['p99']<=1001/60

def collect():
    configure()
    import collect18
    collect18.observe18.initialize()
    for g,a,l in jobs():collect18.process('load',a,l)

def report():
    import score18 as score
    configure()
    rows=[];aggregate={};series=[];events=[]
    for group,a,l in jobs():
        if a!='canopy18':continue
        x,fields=score.at(a,l);y,base=score.at('canopyC',l)
        m,t,steps,v=load(RESULTS/a/l)
        yaw=np.array([r['yaw'] for r in steps])
        angular=np.abs(np.diff(yaw,prepend=yaw[0]))*60000/1001
        assert len(steps)==len(x)==len(y)
        mask=(x[:,2]==1)&(x[:,score.sc('pressure')]>0)&(x[:,score.sc('submitted')]>0)&(v['tree1']>=50)
        strict=(y[:,2]==1)&(fields==base).all(1)&(fields[:,2]!=np.void(bytes(16)))
        active=mask&(angular>=90)
        label=l.split('-')[0]
        for j in np.flatnonzero(mask):
            r=steps[j]
            rows.append(dict(test=label,k=int(j),velocity=float(angular[j]),turn=int(active[j]),matching=int(strict[j]),
                service=x[j,score.sc('service')],baseService=y[j,score.sc('service')],trees=int(v[j]['tree1']),
                sprites=int(v[j]['gif']),buildings=r['submitted'],tri=r['tri'],cap=r['cap'],
                held=r['kept'],x=r['px'],z=r['pz'],yaw=r['yaw'],h=r['h'],pitch=r['pitch']))
        series.append(x[active]);events.append((x[active&strict],y[active&strict]))
        aggregate[label]=dict(overlap=int(mask.sum()),turning=score.aggregate(x[active]),paired=int((active&strict).sum()))
    result=dict(byRoute=aggregate,all=score.aggregate(np.vstack(series)),
        paired={name:score.aggregate(np.vstack([r[j]for r in events]))for j,name in enumerate(('H18','C17c'))})
    score.csvfile('canopy',rows)
    save(score.OUT/'canopy.json',result)
    print('Combined turns',[(k,v['overlap'],v['turning']['n'],v['paired'])for k,v in aggregate.items()],flush=True)
    for name,p in [('all',result['all']),*result['paired'].items()]:
        print(name,{k:p.get(k)for k in 'n mean p95 p99 peak late lost'.split()})
if __name__=='__main__':
    for action in sys.argv[1:]:
        {'build':prepare,'test':acquire,'view':lambda:acquire(True),'check':collect,'report':report,
         'seal':seal,'--init':lambda:seal(True)}[action]()
