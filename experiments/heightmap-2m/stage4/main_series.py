"""Reduce the light series. Compare matched charged envelopes to Stage 3."""
from screen import *

def reduce(w,tag):
    setup(w)
    p=read(S3/'results/primary.json')
    old=p['main']['Stage3']
    anchor=p['main']['Compact']
    src=archive3(w)
    dst=runs(w,tag)
    build=build_path(w,tag)/'build'
    sym=stat(build)
    load=load_size(build/'H2.elf')
    cost=max(0,load-anchor['load']-(sum(sym.values())-sum(anchor['symbols'].values())))
    game=dict(boots={},routes={},memory={},load=load,symbols=sym,zeros={})
    out=dict(tag=tag,elf=sha(build/'H2.elf'),main=game,events={},windows={},guard={},comparisons={})
    allRows=[]
    for route in ROUTES:
        zero=decode(dst/('zero-'+route))
        zp=game['zeros'][route]=process(load,zero)
        common=max(0,zp['floor']-anchor['zeros'][route]['floor'])
        cases=[k for k in MAIN if k.startswith(route+'-')]
        rows=[]
        for case in cases:
            a=decode(src/case)
            h,r,m,c,_=data=decode(dst/case)
            assert np.array_equal(a[3],c) and h['size']==a[0]['size']
            assert all(x['cut']==sum((x[f'tri{i}']//2)<<(2*i) for i in range(7))<=262144 for x in r)
            for name in ('H2.CFG','STAGE2.CFG'):
                assert (src/case/name).read_bytes()==(dst/case/name).read_bytes()
            b=game['boots'][case]=boot(h,r,c)
            assert b['camera']==old['boots'][case]['camera']
            dif=out['comparisons'][case]=compare(a[1],r)
            delta=np.array([v['work']-u['work'] for u,v in zip(a[1][1:],r[1:])])/MS
            dif.update(maxIncrease=float(delta.max()),where=int(1+delta.argmax()),slower50us=int((delta>.05).sum()),
                       faster50us=int((delta<-.05).sum()),faster=int((delta<0).sum()))
            dif['exceptions']=[dict(Stage3=event(a[1],int(i)),Stage4=event(r,int(i)))
                               for i in np.flatnonzero(delta>.05)+1]
            dif['firstPlanElapsed']={k:x['planEnd']-x['firstEnd'] for k,x in
                [('Stage3',old['boots'][case]['startup']),('Stage4',b['startup'])]}
            v=game['memory'][case]=paired(sum(sym.values()),data,zero)
            v['process']=process(load,data)
            # Charge both builds from the same pre-Stage-3 anchor. The baseline
            # already contains its original image correction.
            ref=p['guard'][case]['charged']
            assert ref==old['memory'][case]['envelope']+6468
            cap=ref*105//100
            charged=v['envelope']+cost+common
            out['guard'][case]=dict(reference=ref,sharedImage=cost,sharedHeap=common,charged=charged,
                limit=cap,percent=(charged/ref-1)*100,passed=charged<=cap)
            ev=out['events'][case]=dict(initial=event(r,b['startup']['firstPlan']))
            if route=='circuit':
                ev['turns']=pivots(r,c)
                assert [z['frame'] for z in ev['turns']]==[z['frame'] for z in p['events']['Stage3'][case]['turns']]
                ev['nearEdge']=int((np.abs(c[:,[0,2]]).max(axis=1)>=500).sum())
                ev['cellChanges']=int(np.any(np.diff(np.floor(c[:,[0,2]]/16),axis=0)!=0,axis=1).sum())
            if case.endswith('-1'):
                for key,x,y in WINDOWS[route]:out['windows'][key]=metrics(r[x:y])
            rows.extend(r[1:])
            print(case,round(b['times']['work']['mean'],5),round(b['times']['work']['max'],5),
                  charged,cap,dif['output'],dif['internal'],flush=True)
        game['routes'][route]=merge(rows,[game['boots'][k] for k in cases])
        allRows.extend(rows)
    game['pooled']=merge(allRows,game['boots'].values())
    assert game['pooled']['n']==64488 and len(out['guard'])==len(MAIN)
    print(tag,game['pooled']['times']['work'],game['pooled']['above10'],game['pooled']['times']['select'])
    save(w/'stage4/primary.json',out)

if __name__=='__main__':reduce(Path(sys.argv[1]).resolve(),sys.argv[2])
