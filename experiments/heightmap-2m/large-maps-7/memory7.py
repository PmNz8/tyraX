"""Reconcile private static allocations, arena high-water and fixed diagnostic reservations."""
from metrics7 import *
def budget(arm,case):
    folder=R/arm/case;m,t,_=read(folder);s=summary(folder);r=memory(arm,case)
    bank=m['bank']*(1 if s['variant']&1 else 2)
    assert m['slots']==51*16960 and m['uv']==7168*48 and m['staging']==20480
    part=dict(positions=bank,planner=m['planner'],surface=m['surface'],tiles=m['tiles'],
        links=m['pool']-bank-m['planner']-m['surface']-m['tiles'],slots=m['slots'],drive=m['drive'],
        residency=m['cache']-m['slots']-m['drive'],uv=m['uv'],otherMaterial=m['material']-m['uv'],
        pad=m['pad'],recorder=r['recorder'])
    part['otherBss']=r['private']-sum(part.values())
    assert min(part.values())>=0
    scoped=dict(**part,base=r['base'],linked=r['linked'],heapGrowth=r['growth'],shared=1710638)
    assert sum(scoped.values())==r['runtimeCharge']
    return {**r,'scope':scoped,'rendererHeap':m['rendererHeap'],'logger':s['logger'],'steps':m['frames'],
        'peakStep':s['highStep'],'work':s['work'],'service':s['service']/MS/m['frames'],'over':s['over'],
        **{k:s[k]for k in ('installs','evicts','denied','asked','moved','late')}}
def main():
    report={}
    for arm,names in dict(controlMin=['long','texture'],control=['texture','turns','long','flight-1'],
            controlHeap=['long'],dvd=['texture','turns'],final=['texture','turns','flight-1','start','pressure','fault','traverse-1'],
            heap=['turns'],check=['flight-1','traverse-1','fault','pressure'],sites=['turns']).items():
        for case in names:report[arm+'/'+case]=budget(arm,case)
    assert len({r['work']for k,r in report.items()if k.endswith('/texture')})==1
    short=report['controlMin/long'];dvd=report['dvd/turns']
    lines=['# Resident memory and measurement costs','','All quantities are bytes unless indicated. The shipping executable is measured with scripted controls and minimal counters. The same executable boots the disc. Renderer and pipeline objects are excluded from private BSS. The renderer initialization high-water is subtracted once. The historical shared reservation is then retained in full. Every static byte of the guest translation unit, including its private code and data, is accounted for.']
    lines+=table('Charge by owner','Owner Control-min DVD Delta')
    for key,v in short['scope'].items():
        x=dvd['scope'][key]
        row(lines,key,v,x,x-v)
    for k in ('runtimeCharge','margin','process'):row(lines,k,short[k],dvd[k],dvd[k]-short[k])
    lines+=['','The matched control contains 21,700 updates. The finalist continues to 23,700 for the seventh reversal and reached its final arena size at absolute step '+str(dvd['peakStep'])+' including preparation. The stage 6 delivery charged 5,172,252 B. Control-min removes live playback logging and retains both banks. Grid buffers reserve 191,232 usable heap bytes across 576 vectors from initialization. The 20,480-byte staging area is inside the drive. It cannot provide resident samples. The recorded simultaneous condition requires an install, an outstanding request, new grids and submitted triangles in one update. The high-water at those observations already includes the fixed grid reservation on the heap.']
    lines+=table('Process, heap and instrumentation','Arm Route Steps LOAD Heap0 HeapMax Growth LogBytes PeakWithStack StackUsed Joined JoinedHeap Log-us Work Mean-ms Over')
    for k,r in report.items():
        row(lines,*k.split('/'),*[r[c]for c in ('steps','loaded','rendererHeap','high','growth','recorder','process','stackWater','simultaneous','simultaneousHeap','perFrameLogUs','work','service','over')])
    census={}
    lines+=table('Allocator snapshots','Arm Phase Live Free Arena Entries Box-storage Spare-vector-elements-B Packet-storage')
    for arm,name in [('controlHeap','long'),('heap','turns')]:
        s=summary(R/arm/name)
        census[arm]={k:s[k]for k in PHASES}
        for key in PHASES:row(lines,arm,key,*[s[key][c] for c in ('live','free','arena','entries','boxes','spare','packets')])
    lines+=['','High and live correspond to the first observed arena peak and largest observed live heap after flips. These can be different steps. Box and packet storage are included in live bytes. Free space in the arena is charged. The drive, material, grid and file boundaries increase live heap by 480, 16,784, 193,536 and 48 B on both census runs. The 191,232 B usable capacity is inside the grid increase. Later growth includes renderer structures and allocator overhead. The 11 MiB observation buffer cannot serve media requests. Allocation tracing uses a separate pair of 8,192-entry tables totalling 196,608 B, already inside its LOAD.']
    lines+=table('Caller samples at peak live heap','Arm Step Live Classified Unknown Replacements Unmatched-frees Cached-copies')
    for arm,name in [('allocation','flight-1'),('leaseSites','flight-1'),('sites','turns')]:
        f=R/arm/name/'allocation.json';s=json.loads(f.read_bytes())
        row(lines,arm,*[s[k]for k in ('step','peak','peakSitesBytes','unattributed','replaced','unknownFrees')],
            sum(n for k,n,c in s['peakSites']if 'fillCachedPackage'in k))
    lines+=['','See [baseline](allocation/flight-1/allocation.json), [borrowed flight](leaseSites/flight-1/allocation.json) and [final long run](sites/turns/allocation.json). The site probe samples live usable blocks. Generic aligned allocations remain generic. No subtraction for unknown bytes. Site, census and arena samples are separate runs and must never be added together.','','The fixed 320-step workload and preparation share one digest across all four binaries, including triangles, active count, installed ID and admission reason. The digest is a workload check, not a vertex CRC. Guest-clock long runs have total requested and accepted distances within one millimetre, one denial, seven turns and 1,150 installations with both finalist loggers. Their digests differ. Use timed rows for tails and minimal summaries for the aggregate perturbation. Record time covers post-flip accounting and excludes the final file dump. Validation also hashes vertices and reads them back. Its time is ineligible.','','Process peak is LOAD plus heap high-water plus the full 131,072 B stack reservation. The main-thread watermark scans a 112 KiB probe. The whole-EE envelope excludes OS memory. The automated player uses the scripted path. The pad is connected on the separate boot smoke test. VRAM has two 448 by 448 RGBA buffers (1,605,632 B), a depth allowance of 802,816 B and 16,384 B of texture before page rounding. No additional IOP cache or custom module. The ROM drive and pad service heaps and internal DMA scratch were not independently measured.']
    write('MEMORY.md',lines)
    save(R/'memory.json',dict(runs=report,ownership=census))
if __name__=='__main__':main()
