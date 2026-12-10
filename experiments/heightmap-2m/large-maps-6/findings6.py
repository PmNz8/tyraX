"""Memory attribution and two independent deadline views."""
from report6 import *
from collections import defaultdict
def money(x):return f'{x:,}'
def memory():
    b=json.loads((R/'B.json').read_text());q=b['runs']['runtime/long']
    m,t,g=q['meta'],q['tail'],q['controlled']
    layout=json.loads((R/'map-time.json').read_text())['sizes']
    assert layout['loaded']+t['heap']==g['peakBrk']-0x100000
    assert t['heap']==max(r['tail']['heap']for k,r in b['runs'].items()if k.startswith('runtime/'))
    reserve=1710638;budget=4499327
    shared=m['pipe']+m['view']
    base=layout['base'];static=layout['bss']-shared;heap=t['heap']-m['rendererHeap']
    tex=16384+m['textureSize']+m['textureData']
    projected=static+base+m['reserve']+tex+m['player']+reserve
    charge=static+base+heap+layout['linked']+reserve
    report=['# Ownership at peak','','Bytes, decimal. Derived from the time ELF section map, guest sizeof values, stack watermark and allocator data. The manual DVD always uses the same fixed pools. Its automatic run with continuous logging is the full-application stress measurement. The historical 1,710,638 B includes shared engine resources. Retain the entire reservation. Deduct the engine objects from private BSS and baseline heap from private growth. The process measurement uses the actual image instead.','']
    report+=table('Static allocation breakdown','Object Bytes Lifetime')
    for label,n,note in [
        ('Planner',m['planner'],'priority heap, two phase sets, dependencies and hash buckets'),
        ('Surface',m['surface'],'grid metadata, visibility, prefix costs and 6,144 B of cached ranges'),
        ('Tile scratch',m['tiles'],'contact plus one transient tile'),
        ('Two banks',2*m['bank'],'2 × (344,064 B XYZW + 128 B guards)'),
        ('Links and padding',m['pool']-m['planner']-m['surface']-m['tiles']-2*m['bank'],'node records, page pointers and alignment'),
        ('51 source slots',m['slots'],'51 × 16,960 B including age, key, generation, pin, alignment'),
        ('Drive',m['drive'],'20,480 B staging and 64 B controller/alignment. One pending request'),
        ('Media metadata',m['cache']-m['slots']-m['drive'],'unique pending demand, resident table and cancellation state'),
        ('UV',m['uv'],'one writable 16-byte STQ per vertex, after drain and FINISH'),
        ('Material state',m['material']-m['uv'],'28 texture bags, object pointer, guards and alignment'),
        ('Pad',m['pad'],'pad buffer and input state'),
        ('Remaining private BSS',static-m['material']-m['cache']-m['pool']-m['pad'],'adapter, camera, counters and padding')]:row(report,label,money(n),note)
    report+=['',f"Private BSS totals {static:,} B. The remaining {shared:,} B in h4.o BSS are Renderer and StaticPipeline ({m['view']:,} and {m['pipe']:,}). The initialized {m['player']} B pilot lives in data. The immutable 129² far field occupies {base:,} B in rodata. No second in-flight page is hidden in the slot count.",'']
    report+=table('Historical and expanded comparisons','Scope Bytes Margin')
    for label,n in [('Historical D2, unchanged',3580030),('Narrow integrated storage with engine provision',projected),
                    ('Observed integrated data and engine, before private code',charge-layout['linked']+m['player']),
                    ('Integrated charge with linked guest contribution',charge),
                    ('Sensitivity if a new full stack were needed',charge+131072)]:
        row(report,label,money(n),money(budget-n))
    report+=['',f"The narrow comparison sums private BSS, base, {m['reserve']:,} usable grid bytes, {tex:,} B of texture and descriptors, the pilot and reservation. It excludes later renderer growth and is insufficient for sign-off.",
        '',f"The expanded comparison charges {static:,} private BSS + {base:,} base + {layout['linked']:,} remaining linked bytes in the guest object + ({t['heap']:,} allocator high-water − {m['rendererHeap']:,} after common renderer initialization) + {reserve:,} historical provision. The allocator delta of {heap:,} already covers the 576 grid vectors, texture, CDVD setup, telemetry, packets, allocator slack and later renderer allocations above baseline. It is an inclusive provisioning rule. Individual allocator origins are not inferred from one high-water counter. It deliberately keeps the initialization reservation and does not add the packets or main stack to this sum again. This exceeds the limit even before private code. No new terrain thread is created.",
        '',f"The linked LOAD, including BSS, is {layout['loaded']:,} B ({layout['file']:,} file bytes). Its measured peak end is 0x{g['peakBrk']:x}. From 0x100000 this is {g['peakBrk']-1048576:,} B. Adding the actual 131,072 B main stack provision gives **{g['peakBrk']-1048576+131072:,} B**. Main SP was 0x{m['rootSP']:x}. The deepest modified guard was {t['stack']:,} B below it in a 112 KiB probe. The caller, initial frame and stack setup are above this sample. The termination break 0x{t['brk']:x} is lower than the peak. Kernel-reserved low memory is outside these numbers.",
        '',f"On the long run, {g['triple']:,} controlled updates had an outstanding read, new grids and emitted geometry together. Their high-water reached {g['peakTriple']:,} B. Peak live allocated bytes after flips were {g['peakLive']:,}. The [per-leg table](B.md) shows that the high-water stayed at {t['heap']:,} B from leg 2. Live bytes fell again on subsequent outward legs. The fixed pools, all grid capacities, material and engine remain allocated across a return. Varying live bytes include Tyra renderer state. No per-call-site ownership of the entire opaque library heap is claimed, and a finite plateau is not a permanent bound.",
        '',f"The renderer keeps {t['packets']} packets with {t['maxQ']:,} qwords ({t['maxQ']*16:,} B) and {t['packets']} × {t['descriptor']} B descriptors. Position and UV banks are aligned, the renderer queues work, then VIF1 drains and GS FINISH precedes reuse. The check build hashes positions across the fence and checks each STQ. CPU geometry is copied out of the drive buffer only after the nonblocking poll and data cache invalidation. The two banks retain independent canaries.",
        '',"VRAM is separate. Two 448 × 448 × 4 pixel color buffers occupy 1,605,632 B before GS allocation granularity. A 32-bit storage allowance for depth is 802,816 B. The only additional image is 64 × 64 × 4 = 16,384 B with no CLUT or mip chain. The EE texture builder passes its existing storage to TextureData. No normals or lighting are streamed. The renderer already owns the framebuffer allocations. Existing ROM CDVD and pad services use IOP resources, not included in EE totals. No custom IRX, worker or additional IOP page cache is allocated. Internal ROM module heap and DMA scratch were not independently metered.",
        '',"The delayed writer is a separate instrumented binary. Its fixed 10,485,760 B recorder is absent from both the disc executable and the historical comparison. It is never used for residency. The following full process estimates include all diagnostic bytes.",'']
    report+=table('Real and diagnostic process peaks','Program LOAD Heap-peak Stack Peak-with-stack')
    for arm in ('time','check','deferred'):
        f=json.loads((R/('map-'+arm+'.json')).read_text())['sizes']
        peak=max(z['tail']['heap'] for key,z in b['runs'].items() if ('deferred'if key.startswith('deferred/')else 'check'if z['meta']['check']else 'time')==arm)
        row(report,arm,money(f['loaded']),money(peak),money(131072),money(f['loaded']+peak+131072))
    save('MEMORY.md',report)
    data('memory.json',dict(legacy=3580030,narrow=projected,integrated=charge,limit=budget,over=charge-budget,
        process=g['peakBrk']-1048576+131072,observedHeap=t['heap'],shared=shared,privateBSS=static,chargedHeap=heap,guestCodeData=layout['linked']))
    print('RAM',projected,charge,charge-budget,g['peakBrk']-1048576+131072)
def quality():
    rows=[];summary={};o=['# Integration quality','','Each row is one site on the captured trajectory. Values are percentages of credited master hits, never a hole percentage. The guest column uses the first completed presentation at or beyond 500.5 ms from the input. Check runs include extra instrumentation and are separated. A dash means no valid reference hits. Old 32 decisions are in [PC.md](PC.md).','']
    o+=table('Matched deadlines','Trace Event +30-ms +30-48 +30-144 Guest-step Guest-ms Guest-48 Guest-144')
    counts=Counter();causes=defaultdict(Counter)
    for f in sorted((R/'quality').glob('*.json')):
        z=json.loads(f.read_text());entries=defaultdict(dict)
        for q in z:
            counts.update(samples=1,clipped=q['clipped'],checked=q['checked'],survivors=q['survivors'],unmatched=q['unmatched'],
                          incidence=q['closed']['pairs'],witness='maxY'in q,witnessTri=q['triangles']if 'maxY'in q else 0)
            for k,val in [('Y',q.get('maxY',0)),('seam',q['closed']['maxY']),('contact',q['contactError']),('area',q['closed']['areaError'])]:
                counts[k]=max(counts[k],val)
            for v in q['observations']:
                assert not(v['streamMissing']or v['streamExtra'])
                counts['maxEdge']=max(counts['maxEdge'],v['edgeMax'])
                counts['rays']+=v['n']**2;counts['n'+str(v['n'])]+=1
            for event,key,elapsed in q['events']:
                if key=='event':continue
                entries[event][key]=(q['i']-event,elapsed,*[v['ratio']for v in q['observations']])
                for v in q['observations']:
                    group=(f.stem,key,v['n'])
                    causes[group].update(v['causes']);causes[group].update(hits=v['hits'],credit=v['credit'],valid=v['ratio']is not None,passed=v['ratio']is not None and v['ratio']>=.95)
        fmt=lambda x:None if x is None else 100*x
        for e,q in sorted(entries.items()):
            (_,t,a,b),(j,t2,a2,b2)=q['+30'],q['500ms']
            row(o,f.stem,e,t,fmt(a),fmt(b),j,t2,fmt(a2),fmt(b2))
        summary[f.stem]=entries
    assert counts['seam']<=.001 and counts['maxEdge']<=.001 and counts['Y']<=.0001 and not counts['survivors']and not counts['unmatched']
    o+=['',f"Matched {counts['samples']:,} cuts and {counts['witness']:,} saved EE banks ({counts['witnessTri']:,} triangles) against the corrected host implementation. Ordered XZ and W were exact. Maximum absolute Y error {counts['Y']:.9f} m, sampled contact delta {counts['contact']:.9f} m. Independent testing checked {counts['checked']:,} cells and clipped {counts['clipped']:,} triangles, with zero false removals. The complete unculled cuts had {counts['incidence']:,} internal edge pairs, peak seam disagreement {counts['seam']:.9f} m, peak edge observation {counts['maxEdge']:.9f} m, maximum area error {counts['area']:.9f} m². {counts['rays']:,} stream rays had zero unresolved presence discrepancies against the same published terrain.",
        '',"Reference scores compare with the full map. Charge failures in order to unavailable native-or-finer source, improvement when the cap alone is removed, an inadequate step, unsettled phase, then remaining surface/visibility error. Removing the cap reuses the same pages and phases. A geometric residual includes master silhouette and vertical error. Separate stream and topology tests check actual coverage.",'']
    o+=table('Disjoint missed credits','Trace Deadline Size Valid Pass Hits Credit Source LOD Morph Geometry Budget')
    for (name,key,n),z in sorted(causes.items()):
        row(o,name,key,n,*(z[f]for f in 'valid passed hits credit source lod morph geometry budget'.split()))
        rows.append(dict(name=name,key=key,n=n,**z))
    save('QUALITY.md',o);data('quality-summary.json',dict(events=summary,counters=counts,causes=rows));print('Quality',counts)
if __name__=='__main__':memory();quality()
