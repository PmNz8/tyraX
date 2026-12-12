"""Charge loaded EE bytes once and keep the old terrain reserve visible."""
import sys,re
from collections import defaultdict
from build17 import SOURCE,WORK,RESULTS,BASE,BAKE,read_json,save,sha
from matrix17 import plan,ready
from rollup16 import series

STACK=131072
NET=20*1024**2
PROJECT_RESERVE=8*1024**2
GS=4*1024**2

def process(a,l):
    root=RESULTS/a
    assert not read_json(root/'build.json')['logger']
    sizes=read_json(root/'map.json')['sizes']
    obj=read_json(root/l/'summary.json')
    m,t,s=(obj[k] for k in ('meta','tail','record'))
    assert t['stack']<STACK and s['capacity']==0
    heap=t['heap']
    text=(root/l/'guest.txt').read_text(errors='replace')
    vram=max(map(int,re.findall(r'vram=(\d+)',text)))
    fixed=int(re.search(r'permanent=(\d+)',text)[1])
    return dict(arm=a,label=l,parts=int(l[-1]),loaded=sizes['loaded'],linked=sizes['linked'],
        bss=sizes['bss'],base=sizes['base'],initial=m['initialHeap'],renderer=m['rendererHeap'],
        material=m['materialHeap'],ready=m['readyHeap'],heap=heap,extra=heap-m['readyHeap'],
        at=s['highStep'],concurrent=s['concurrent'],joinedPeak=s['joinedPeak'],
        concurrentPeak=s['concurrentPeak'],stackMeasured=t['stack'],stackReserved=STACK,
        process=sizes['loaded']+STACK+heap,vram=vram,fixed=fixed)

def bound(standard,extended):
    ds=standard+extended
    main=max(standard,key=lambda p:p['process'])
    extra=max(extended or [main],key=lambda p:p['extra'])
    resident=max(p['ready'] for p in standard)
    ceiling=max(max(p['heap'] for p in ds),resident+extra['extra'])
    vram={str(parts):max((p['vram'] for p in ds if p['parts']==parts),default=0) for parts in (0,1,3)}
    assert len({p['fixed'] for p in ds})==1
    return dict(arm=main['arm'],peakNormal=main,highestExtra=extra,highWater=max(ds,key=lambda p:p['heap']),
        maxStack=max(p['stackMeasured'] for p in ds),initialMax=resident,boundedHeap=ceiling,loaded=main['loaded'],
        boundedProcess=main['loaded']+STACK+ceiling,maxGS=max(vram.values()),gs=vram,fixed=main['fixed'])

def symbols():
    text=(WORK/'build/play17/symbols.txt').read_text(errors='replace')
    result={}
    for n in ('pages17','staging17','native17','kinds17','shade17','changed17','paint17','blocks17',
              'segments17','uvSet17','coords17','bounds17','updates17','mipSends17','mipReady17','lodTexture17',
              'tight17','release17','until17','stored17','priorHot17','retry17','later17','inputs17',
              'low17','high17','priorEnd17','entered17'):
        m=re.search(r'^[0-9a-fA-F]+ +([0-9a-fA-F]+) [bBdD] study::'+n+'$',text,re.M)
        if m:result[n]=int(m[1],16)
    assert result['paint17']==7168*3*16 and result['shade17']==192*81*16
    assert result['pages17']==4544*51
    if read_json(RESULTS/'play17/build.json').get('indexed17'):
        assert result['later17']==(81+4*192)*12
        assert result['inputs17']==(81+4*192)*16
        assert sum(result[k] for k in ('low17','high17','priorEnd17','entered17'))==16
    return result

def ledger(strict=True):
    rows=[];arms=defaultdict(list)
    for _,a,l in plan(('memory','optical')):
        if not ready(a,l):
            if strict:raise FileNotFoundError((a,l))
            continue
        r=process(a,l)
        rows.append(r);arms[a].append(r)
    dest=RESULTS/'tables'
    dest.mkdir(exist_ok=True,parents=True)
    if not rows:return
    series(dest/'memory.csv',rows)
    if not strict and not all(ready(a,'pressure-mem_10_1_3') for a in ('minC','play17')):
        print('Partial ledger',len(rows),'rows. Waiting for the common terrain size checks.')
        return
    if not arms['play17'] or not arms['minC']:return
    old=bound(arms['minC'],arms['minCX'])
    new=bound(arms['play17'],arms['minX17'])
    ref=read_json(SOURCE/'memory16.json')
    declared=ref['totals']
    bare=ref['arms']['bareB']
    prior=bare['runs'][bare['peakRun']]
    assert declared['terrain']==sum(prior[k] for k in ('terrainHeap','terrainBss','base','linked','shared'))==4188909
    # Account the old planner, 51 FP32 slots, banks and UV array exactly once.
    # All changes, including any code growth and new transient peak, are
    # assigned to appearance. Keep the prior 1,710,638-byte shared reserve.
    labels=['pool','planner','surface','bank','tiles','cache','slots','drive','staging','uv','view','pipe','reserve']
    sizes={}
    for a in ('minC','play17'):
        r=read_json(RESULTS/a/'pressure-mem_10_1_3/summary.json')['meta']
        sizes[a]={k:r[k] for k in labels}
    assert sizes['minC']==sizes['play17'],sizes
    arrays=symbols()
    material=dict(palette=4096,rootAndAlignment=16704,texture=65536,clut=1024,mips=32768,actor=33025)
    assert sum(material.values())==read_json(RESULTS/'play17/build.json')['materialBytes17']
    bs=new['peakNormal']['bss']-old['peakNormal']['bss']
    inc=new['boundedProcess']-old['boundedProcess']
    increase=new['loaded']-old['loaded']
    heap=new['boundedHeap']-old['boundedHeap']
    detail=dict(loadedDelta=increase,bssDelta=bs,arrays=arrays,bssOther=bs-sum(arrays.values()),
                material=material,otherLoaded=increase-bs-sum(material.values()),heapDelta=heap)
    assert inc==increase+heap
    anchor=declared['eeBound']
    limits=dict(eeIncrement=2**20,gsIncrement=131072,dvdIncrement=134217728,terrain=4499327)
    disc=lambda root:read_json(root/'candidate.json')
    cost=disc(WORK)['bytes']-disc(BASE)['bytes']
    totals=dict(eeBaseline=old['boundedProcess'],eeReference=anchor,ee=new['boundedProcess'],eeIncrement=inc,
        vsPublished=new['boundedProcess']-anchor,net=NET,projectReserve=PROJECT_RESERVE,
        eeRemaining=NET-new['boundedProcess'],featureHeadroom=limits['eeIncrement']-inc,
        gsBaseline=old['maxGS'],gs=new['maxGS'],gsGrowth=new['maxGS']-old['maxGS'],gsRemaining=GS-new['maxGS'],
        baseTerrain=declared['terrain'],baseSpare=limits['terrain']-declared['terrain'],
        terrainPlusGraphics=declared['terrain']+inc,
        discBaseline=disc(BASE)['bytes'],disc=disc(WORK)['bytes'],discGrowth=cost,
        pageGrowth=disc(WORK)['files']['PAGES.BIN']['bytes']-disc(BASE)['files']['PAGES.BIN']['bytes'])
    if strict:
        assert old['maxGS']==declared['gs']
        for arm,boundary in [('C16',old),('C17',new)]:
            for p in (RESULTS/'stats16'/arm).glob('*.json'):
                row=read_json(p)['pop']['all']
                assert row['bytesGS']['peak']<=boundary['maxGS']
    save(dest/'memory.json',dict(totals=totals,baseline=old,selected=new,limits=limits,unchanged=sizes,
         decomposition=detail,prior=prior,priorHash=sha(SOURCE/'memory16.json')))
    print('Memory',len(rows),totals)
if __name__=='__main__':ledger('--partial' not in sys.argv)
