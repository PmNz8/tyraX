"""Diagnostic switch after resource initialization. Keep every other subsystem active."""
from paths18 import *
import struct
import numpy as np
from receipt18 import translation
from measure18 import load,CYCLES
import release18,canopy18,rim18,lab16,build18,build17,run18,campaign18,cost17
from build17 import change
from score18 import csvfile,quant

ARMS=('layerOff','layerRun')
CASES='oak field frost tangle oak20 oak40 oakland marketspin downspin warpturn boughlow gables spokes millwood woodpass perch'.split()
TARGET=HERE/'results/layers18.json'
MODE=0x46534e40

def commands():
    rim18.configure()
    canopy18.configure()
    for i,name in enumerate(CASES):
        l=name+'-q1_10_1_3'
        for a in ARMS[::1 if i%2==0 else -1]:
            yield a,l

def build():
    build17.metadata()
    routes=canopy18.routes18
    routes.install=canopy18.install
    inject=build18.inject
    def add(units,settings):
        inject(units,settings)
        g=units['game.cpp'].decode()
        line='    if(parts==3)flora::forest.init();'
        g=change(g,line,line+f'''
    static volatile U layerVersion18=0x{MODE+arm:x}u;
    const bool render18=(layerVersion18&1u)&&parts==3;''')
        for s in ('draw','release'):
            g=change(g,'if(parts==3)flora::forest.'+s+'(','if(render18)flora::forest.'+s+'(')
        g=change(g,'flora::forest.record(k,parts==3,witness);','flora::forest.record(k,render18,witness);')
        units['game.cpp']=g.encode()
    build18.inject=add
    parent=doc(RESULTS/'canopy18/build.json')
    for arm,a in enumerate(ARMS):
        p=RESULTS/a/'build.json'
        if not p.exists():
            build18.build(a,'light17',release18.MODE,release18.WORLD,release18.ART,*release18.KNOBS)
        b=doc(p)
        for k in ('settings18','pages18','library18','peaks18','input','compiler','library','material17'):
            assert b[k]==parent[k],k
        assert [k for k in b['source']if b['source'][k]!=parent['source'][k]]==['game.cpp']
    build18.inject=inject
    routes.install=rim18.original
    save(RESULTS/'layers18.json',[dict(program=a,test=l,config=lab16.config(l))for a,l in commands()])

def seal(init=False):
    a,b=ARMS
    # Fixed-length arm names occur in assertion strings. The single low
    # bit in the initialized data segment must be the only other difference.
    left,right=[(WORK/'builds'/s/'H6.elf').read_bytes()for s in ARMS]
    before,after=[struct.pack('<I',MODE+i)for i in (0,1)]
    count=left.count(a.encode())
    assert left.count(before)==1
    assert left.replace(a.encode(),b.encode()).replace(before,after)==right
    products=dict(arms={s:translation(s)for s in ARMS},switchOffset=left.index(before),
                  names=count,cases=entry(RESULTS/'layers18.json'))
    save(RESULTS/'layersSeal18.json',products)
    if init:
        if TARGET.exists():raise FileExistsError(TARGET)
        save(TARGET,products)
    assert products==doc(TARGET)
    print('Layer switch checked',count,products['switchOffset'],sha(TARGET),flush=True)

def test():
    seal()
    for a,l in commands():
        if not campaign18.complete(a,l):
            if (WORK/'hold18').exists():raise SystemExit('Paused before '+l)
            run18.job('candidate',a,l)
        assert campaign18.complete(a,l)
        assert doc(RESULTS/a/l/'run.json')['config']==lab16.config(l)

def read(a,l):
    root=RESULTS/a/l
    m,t,rows,v=load(root)
    config=doc(root/'run.json')
    assert all(r['parts']==3 and not r['invalid']for r in rows)
    assert not v['overflow'].any()
    if a==ARMS[0]:assert not any(v.tobytes())
    else:assert v['project'].max()>0
    key=cost17.fingerprints(rows,cost17.companion(root,rows,True))
    def ms(k):return np.array([r[k]for r in rows],dtype=float)/CYCLES
    visit=np.array([r['k']>=150 and not r['screen']&1 for r in rows])
    return config,key,visit,dict(service=ms('service'),align=ms('align'),pack=ms('pack'),
        bake=ms('bake'),io=ms('io'),lost=np.maximum(0,np.rint(ms('interval')*60/1001)-1),
        direct=(v['project'].astype(float)+v['submit'])/CYCLES)

def report():
    table=[];absolute=[];events=[]
    for name in CASES:
        l=name+'-q1_10_1_3'
        x,y=[read(a,l)for a in ARMS]
        assert all(x[0][k]==y[0][k]for k in ('config','profile','application','bios','speed','gs','disc'))
        mask=x[2]&y[2]
        same=(x[1]==y[1])
        paired=mask&same.all(1)
        assert paired.any(),name
        for arm,(_,_,take,data) in zip(ARMS,[x,y]):
            for k in np.flatnonzero(take):
                if data['service'][k]>1001/60 or data['lost'][k] or data['align'][k]>2:
                    events.append(dict(program=arm,route=name,k=k,**{key:value[k]for key,value in data.items()}))
            absolute.append(dict(program=arm,route=name,n=int(take.sum()),
                lost=int(data['lost'][take].sum()),late=int((data['service'][take]>1001/60).sum()),
                **quant(data['service'][take])))
        off=x[3];on=y[3]
        price=on['service'][paired]-off['service'][paired]
        row=dict(route=name,common=int(mask.sum()),matched=len(price),**quant(price),
                 off=off['service'][paired].mean(),on=on['service'][paired].mean(),
                 direct=on['direct'][paired].mean(),minimum=price.min())
        table.append(row)
        print(name,row['matched'],row['common'],*(round(row[k],3)for k in ('off','on','mean','direct')),flush=True)
    csvfile('layers',table)
    csvfile('layersRuns',absolute)
    csvfile('layersEvents',events)

if __name__=='__main__':
    for action in sys.argv[1:]:
        {'build':build,'--init':lambda:seal(True),'seal':seal,'test':test,'report':report}[action]()
