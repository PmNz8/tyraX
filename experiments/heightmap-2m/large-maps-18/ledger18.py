"""Never add a nested buffer twice. Charge all growth to decoration, including new drive staging."""
from paths18 import *
import inspect,re
import ledger17,build18,campaign18
from score18 import csvfile,OUT

def symbols():
    text=(WORK/'build/play18/symbols.txt').read_text(errors='replace')
    def length(n):
        return int(re.search(r'^\w+ +([0-9a-fA-F]+) [bBdDrR] '+re.escape(n)+'$',text,re.M)[1],16)
    values={name:length('study::'+name)for name in ['flora::forest','flora::catalogue','covers18']}
    assert values['covers18']==51*(512+16384)
    queue={k:int(n,16) for n,k in re.findall(r'^[0-9a-fA-F]+ +([0-9a-fA-F]+) [bBdD] post17::(\w+)$',text,re.M)}
    assert queue==doc(SOURCE17/'results/qcheck17.json')['memory']['symbols']
    assert queue['lines']==8192 and 'study::flora::samples' not in text
    code=inspect.getsource(ledger17.symbols).replace('play17','play18')
    ctx=dict(vars(ledger17));exec(compile(code,'<terrain17>','exec'),ctx)
    return values,queue,ctx['symbols']()

def static():
    before,units,folder=build18.load_base('play17')
    base=folder.parent.parent
    b=doc(RESULTS/'play18/build.json')
    assert b['queued17'] and b['logger']==b['validation']==0
    assert b['material17']==before['material17'] and b['input']==before['input']
    changed=[k for k in before['source']if before['source'][k]!=b['source'][k]]
    assert sorted(changed)==['budget.hpp','config.hpp','dvd.hpp','game.cpp','morph17.inc',
                             'numbers.hpp','page17.inc','residency.hpp','surface.hpp']
    other=doc(base/'builds/play17/map.json')['sizes']
    lens=doc(RESULTS/'play18/map.json')['sizes']
    ref=doc(SOURCE17/'results/qcheck17.json')['memory']
    assert other['loaded']==ref['bound']['loaded']
    arrays,queue,terrain17=symbols()
    old,new=(doc(RESULTS/a/'speed20-q1_10_1_3/summary.json')['meta']for a in ('C17','standard18'))
    for field in ('pool','planner','surface','bank','tiles','slots','material','uv','player','pad','adapter','view','pipe','reserve'):
        assert old[field]==new[field]
    staging=new['staging']-old['staging']
    assert staging==7*2048==new['drive']-old['drive']==new['cache']-old['cache']
    arrays['staging']=staging
    assert new['slots']==51*16960
    end=doc(WORK/'candidate.json')
    start=doc(base/'candidate.json')
    bss=lens['bss']-other['bss']
    growth=lens['loaded']-other['loaded']
    atlas=b['library18']['bytes'];peaks=b['peaks18']['bytes']
    fixed=dict(loadedIncrease=growth,arrays=arrays,bss=bss,
               otherBss=bss-sum(arrays.values()),library=atlas,peaks=peaks,
               codeAndOther=growth-bss-atlas-peaks)
    cfg=b['settings18']
    buffers=(cfg['LEAF']+cfg['STONE'])*48
    frame=arrays['flora::forest']
    gif=(8+2304*3)*16
    reorder=448*3*16+2*(448+48)
    reserved=dict(streams=buffers,direct=gif,reorder=reorder,otherFrame=frame-gif-reorder-buffers)
    assert len(terrain17)>8
    gs=dict(localMap=512**2,distantAndStone=512*256,cluts=2*1024)
    disc=dict(original=start['bytes'],current=end['bytes'],growth=end['bytes']-start['bytes'],
        pageGrowth=end['files']['PAGES.BIN']['bytes']-start['files']['PAGES.BIN']['bytes'],
        elfGrowth=end['files']['TYRAX.ELF']['bytes']-start['files']['TYRAX.ELF']['bytes'])
    return dict(previous=other,program=lens,delta=fixed,disc=disc,insideFrame=reserved,queue=queue,
                terrain17=terrain17,changed=sorted(changed),texturePayload=gs)

def verify():
    static_sizes=static()
    ref=doc(SOURCE17/'results/qcheck17.json')['memory']
    old=ref['bound']
    boot=doc(RESULTS/'play18/disc/run.json')
    live=doc(RESULTS/'dvd18/session.json')
    heap=max(v['maxHeap']for v in live.values())
    rows=[]
    for g,a,l in campaign18.plan(campaign18.HEAP):
        assert campaign18.complete(a,l)
        info=doc(RESULTS/a/l/'run.json')
        assert info['elf']==doc(RESULTS/a/'build.json')['elf']
        assert all(info[n]==boot[n]for n in ('disc','application','bios','speed','gs'))
        rows.append(ledger17.process(a,l))
    bound=ledger17.bound([r for r in rows if r['arm']=='play18'],[r for r in rows if r['arm']=='minX18'])
    # Use the maximum of all direct and minimal modes for GS, even if a
    # logged route happens to touch a material that the memory tours did not.
    peak=0;direct={}
    for path in (RESULTS/'stats16').glob('*/*.json'):
        if 'pages18' not in doc(RESULTS/path.parent.name/'build.json'):continue
        row=doc(path)['pop']['all']
        if row['bytesGS']['peak']>peak:
            peak=int(row['bytesGS']['peak'])
            direct=dict(arm=path.parent.name,route=path.stem)
    gs=max(peak,bound['maxGS'])
    ee=bound['loaded']+ledger17.STACK+max(heap,bound['boundedHeap'])
    growth=ee-ref['total']
    graphics=ref['graphicsAndTerrain']+growth
    assert ref['total']==7569408 and ref['baseTerrain']==4188909
    assert growth==static_sizes['delta']['loadedIncrease']+max(heap,bound['boundedHeap'])-old['boundedHeap']
    ceilings=dict(eeDelta=3<<20,gsDelta=448<<10,discDelta=96<<20,terrain=4499327)
    t=dict(ee=ee,eeGrowth=growth,heapDelta=max(heap,bound['boundedHeap'])-old['boundedHeap'],
           eeRemaining=ledger17.NET-ee,net=ledger17.NET,reserve=ledger17.PROJECT_RESERVE,
           terrain=ref['baseTerrain'],baseRemaining=ceilings['terrain']-ref['baseTerrain'],
           terrainWithExtensions=graphics,gs=gs,gsRemaining=ledger17.GS-gs,gsGrowth=gs-old['maxGS'],
           volume=static_sizes['disc']['current'],volumeGrowth=static_sizes['disc']['growth'])
    save(OUT/'memory.json',dict(totals=t,limits=ceilings,baseline=old,measured=bound,
        controllerHeap=heap,loggedGS=peak,case=direct,composition=static_sizes))
    csvfile('memory',rows)
    print('EE/GS/DVD',t)
if __name__=='__main__':
    if '--static'in sys.argv:
        d=static()
        print(d['delta'],d['insideFrame'],d['disc'])
    else:verify()
