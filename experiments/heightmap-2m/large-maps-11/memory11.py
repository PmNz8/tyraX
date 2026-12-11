"""Generate numerical appendices from the immutable traces. All times are guest ms."""
from lab11 import *
from metrics7 import loadz
def memory(primary=False):
    out={};limits=dict(terrain=4499327,process=10*1024**2,stack=131072,shared=1710638)
    for folder in sorted(R.glob('*/map.json')):
        arm=folder.parent.name
        if primary and arm in ('oldmore','big','more','full','idbase','idlive','ids'):continue
        sizes=load(R/arm/'map.json')['sizes']
        trials={}
        for p in (R/arm).glob('*/summary.json'):
            x=load(p);m=x['meta'];t=x['tail'];s=x['record']
            n=x['n'];peak=t['heap'];assert s['heapPeak']<=peak and t['stack']<112*1024
            process=sizes['loaded']+peak+limits['stack']
            rec=dict(loaded=sizes['loaded'],heap=peak,initialHeap=m['initialHeap'],renderer=m['rendererHeap'],
                material=m['materialHeap'],ready=m['readyHeap'],files=m['logHeap'],allocatorAtPeak=s['high'],
                peakLive=s['livePeak'],liveAtPeak=s['live'],end=s['end'],peakStep=s['highStep'],
                mountMs=m['mount']/MS,stackSeen=t['stack'],stackBudget=limits['stack'],process=process,recorder=s['capacity'],
                joined=s['joined'],joinedHeap=s['joinedPeak'],joinedProcess=sizes['loaded']+limits['stack']+s['joinedPeak'] if s['joined'] else None,
                concurrent=s['concurrent'],concurrentHeap=s['concurrentPeak'],
                concurrentProcess=sizes['loaded']+limits['stack']+s['concurrentPeak']if s['concurrent']else None,
                cache=m['cache'],drive=m['drive'],staging=m['staging'],slots=m['slots'],grids=m['reserve'],
                pilot=m['player'],pool=m['pool'],materialBss=m['material'],peakDuringPlay=s['heapPeak'],
                processAtStartup=sizes['loaded']+limits['stack']+m['readyHeap'],
                frames=n,mean=s['service']/MS/n,peak=s['maxService']/MS,installs=s['installs'],evictions=s['evicts'],
                moved=s['moved'],denied=s['denied'],host=load(p.parent/'run.json')['wallSeconds'])
            if arm in ('bare','terrain'):
                bss=sizes['bss']-m['view']-m['pipe']
                charge=bss+sizes['linked']+sizes['base']+limits['shared']+peak-m['rendererHeap']
                rec.update(privateBss=bss,terrainCharge=charge,terrainMargin=limits['terrain']-charge)
            if arm in ('play','original','terrain','bare','oldmore','big'):assert not s['capacity']
            trials[p.parent.name]=rec
        out[arm]=dict(layout=sizes,trials=trials)
    a=max(out['terrain']['trials'].values(),key=lambda x:x['terrainCharge'])
    b=max(out['play']['trials'].values(),key=lambda x:x['process'])
    cc=load(R/'short.json')['live40']['work']['bytesGS']['max']
    gs=dict(front=448*448*4,back=448*448*4,z32=448*448*4,postFxA=16384,postFxB=16384,noise=16384,
            actor=262144,village=262144,ground=16384)
    assert sum(gs.values())==cc
    out.update(limits=limits,terrainCharge=a['terrainCharge'],terrainMargin=a['terrainMargin'],process=b['process'],
         headroom=limits['process']-b['process'],sceneVsTerrain=b['process']-a['process'],vram=gs,vramTotal=cc,vramFree=4194304-cc)
    ref=max(out['original']['trials'].values(),key=lambda x:x['process'])
    out.update(measuredControl=ref['process'],netDelta=b['process']-ref['process'],
        relativeToStage10=b['process']-6209536,allowance=6209536+131072,margin=6209536+131072-b['process'])
    if not primary:
        for arm in ['oldmore','big']:
            assert max(x['process']for x in out[arm]['trials'].values())<limits['process']
    assert a['terrainMargin']>=0 and out['margin']>=0 and cc<=2998272
    save(R/('primary-memory.json' if primary else 'memory.json'),out)
    return out
if __name__=='__main__':memory('--primary'in sys.argv)
