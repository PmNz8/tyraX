"""Supplementary high-pressure cameras. No changes to the selected landscape or historical drivers."""
from paths18 import *
import release18,campaign18,routes18,run18,lab16,build17,build18
POSITIONS=[
    # Northern rim, dense forest next to the high village.
    ('rimwalk',9224,104,48,13,2,.8,1050),
    ('rimturn',9224,104,60,14,9,.4,1050),
    ('rimhigh',9236,93,61,44,86,.49,1050),
    # North-east forests and eastern row of settlements.
    ('pinegate',31120,7112,58,14,7,.6,1050),
    ('pinewall',32200,7872,-51,20,12,.44,1050),
    ('pinepeak',31250,7281,52,48,88,.43,1050),
    # Southern edge looking toward the inner map and the town.
    ('heat',18280,32632,-163,14,6,.22,1050),
    ('sandbank',17969,32625,-114,39,88,.37,1050),
    # High camera kept over the inhabited forest, outside the coastal cases.
    ('bough',20584,13200,39,48,92,.40,1120),
    ('boughlow',20584,13200,39,39,11,.40,1120),
]
OLD=len(routes18.SHOTS)+98
assert OLD==145
original=routes18.install
def add(units,change):
    previous=routes18.SHOTS[:]
    try:
        routes18.SHOTS+=POSITIONS
        original(units,change)
    finally:routes18.SHOTS[:]=previous
    key='        p.legs=k/90;p.drive(dt,f,0,turn,look,toggle,fastChange,true,rise);'
    route=units['routes16.hpp'].decode()
    text="""        if(route>=145){
            turn=k<40?0.:k<222?1.:k<410?-1.:k<504?1.66:k<741?-1.31:.33;
            bool high=route==147||route==150||route==152||route==153;
            if(high||route==154)look=k<160?.062:k<390?-.066:k<590?.07:k<760?-.19:0;
            if(high)rise=k>=270&&k<324?-1:k>=646&&k<699?1:0;
            f*=k<95||k>690?1.:.068;
        }
"""
    units['routes16.hpp']=change(route,key,text+key).encode()

def jobs():
    for i,(name,*_)in enumerate(POSITIONS):
        for arm in (('rim18','rimC')if i%2 else ('rimC','rim18')):
            yield 'rim',arm,name+'-q1_10_1_3'

def configure():
    lab16.ROUTES.update({q[0]:(i+OLD,q[-1])for i,q in enumerate(POSITIONS)})
    campaign18.PAIRS['rim18']='rimC'
    if 'rimC' not in campaign18.CONTROLS:campaign18.CONTROLS.append('rimC')
    routes18.install=add

def prepare():
    configure()
    build17.metadata()
    for arm,mode in [('rimC','0'),('rim18',release18.MODE)]:
        path=RESULTS/arm/'build.json'
        if not path.exists():
            build18.build(arm,'light17',mode,release18.WORLD,release18.ART,*(release18.KNOBS if mode!='0'else []))
        b=doc(path)
        base=doc(RESULTS/('woods18' if arm=='rim18'else 'control18')/'build.json')
        assert b['settings18']==base['settings18']
        for k in ('pages18','library18','peaks18','material17','library','input','compiler'):
            assert b.get(k)==base.get(k)
        assert sorted(k for k in b['source']if b['source'][k]!=base['source'][k])==['game.cpp','routes16.hpp']
    save(RESULTS/'rim18.json',[dict(group=g,arm=a,test=l,config=lab16.config(l))for g,a,l in jobs()])

def acquire(frames=False):
    configure()
    for g,a,l in jobs():
        if frames:
            if l.split('-')[0]not in ('rimturn','pinegate','sandbank','bough','boughlow'):continue
            l+='_1015'
        if campaign18.complete(a,l):continue
        if (WORK/'hold18').exists():raise SystemExit('Paused before '+l)
        run18.job('candidate' if a=='rim18' else 'original',a,l)
        assert campaign18.complete(a,l)
        assert doc(RESULTS/a/l/'run.json')['config']==lab16.config(l)

def collect():
    configure()
    import collect18
    # Same trace rules as the other loaded turns. Keep separate group labels.
    for g,a,l in jobs():collect18.process('load',a,l)

if __name__=='__main__':
    for action in sys.argv[1:]:
        {'build':prepare,'test':acquire,'view':lambda:acquire(True),'check':collect}[action]()
