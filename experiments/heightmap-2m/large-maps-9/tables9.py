"""Generate numerical appendices from the immutable traces. All times are guest ms."""
from lab9 import *
from metrics7 import loadz
def memory():
    out={};limits=dict(terrain=4499327,process=10*1024**2,stack=131072,shared=1710638)
    for arm in ['terrain','play','memory','live','proof','ids']:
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
            if arm=='terrain':
                bss=sizes['bss']-m['view']-m['pipe']
                charge=bss+sizes['linked']+sizes['base']+limits['shared']+peak-m['rendererHeap']
                rec.update(privateBss=bss,terrainCharge=charge,terrainMargin=limits['terrain']-charge)
            if arm in ('play','terrain'):assert not s['capacity']
            trials[p.parent.name]=rec
        out[arm]=dict(layout=sizes,trials=trials)
    a=max(out['terrain']['trials'].values(),key=lambda x:x['terrainCharge'])
    b=max(out['play']['trials'].values(),key=lambda x:x['process'])
    cc=load(R/'live-comparison.json')['groups']['40']['work']['bytesGS']['max']
    gs=dict(front=448*448*4,back=448*448*4,z32=448*448*4,postFxA=16384,postFxB=16384,noise=16384,
            actor=262144,village=262144,ground=16384)
    assert sum(gs.values())==cc
    out.update(limits=limits,terrainCharge=a['terrainCharge'],terrainMargin=a['terrainMargin'],process=b['process'],
         headroom=limits['process']-b['process'],sceneVsTerrain=b['process']-a['process'],vram=gs,vramTotal=cc,vramFree=4194304-cc)
    save(R/'memory.json',out)
    return out
def render():
    lines=['# Stage 9 measured data','',
        'All timed values are guest milliseconds. T uses 10 ms and all content arms use 1001/60 ms. '
        'Ready includes the last stream release. Wait is the end-frame bracket. Lost counts whole missed periods between flips. '
        'The logger writes its file only after the final flip. Host duration in seconds includes setup and transfer. '
        'Repeated trials retain separate streaks. No lost-refresh inference for the minimal builds without per-step traces.',
        '', 'The first support implementation is final. The shipped fit is live. Each label is route, planner, camera, parts and optional capture stride. '
        'Camera 0 is historical. Parts 1 and 2 enable the player and scenery independently. Only the diagnostic readbacks have a stride. '
        'See [source receipts](SOURCES.json), [allocations](memory.json), [geometry](poses.json), [GS](gs.json) and [input comparisons](live-comparison.json).']
    def table(title,heads):
        h=heads.split();lines.extend(['','## '+title,'','| '+' | '.join(h)+' |','|'+'---|'*len(h)])
    def row(*values):
        def format(v):return f'{v:.4f}' if isinstance(v,float) else str(v) if v is not None else '–'
        lines.append('| '+' | '.join(map(format,values))+' |')
    def key(arm,name,sub):return '['+name+']('+sub+'/'+arm+'/'+name+'.json)'
    def timing(label,p,host):
        a=p['ready'];row(label,a['n'],p['limit'],a['mean'],a['p95'],a['p99'],a['maximum'],a['over'],a['pct'],a['streak'],
            p['end']['mean'],p['cadence']['mean'],p['lost'],p['held'],p['distance'],host)
    top='Route N Limit Mean P95 P99 Max Over % Streak Wait Flip Lost Held Metres Host-s'
    arms=['live','final','preview']
    for arm in arms:
        table(arm+' controlled steps',top)
        if arm!='preview':
            c=load(R/(arm+'-comparison.json'))
            for v in ['20','40']:timing('Full '+v+' pooled',c['groups'][v],None)
            for v in ['20','40']:timing('Long '+v+' pooled',load(R/(arm+'-long'+v+'.json'))['play'],None)
        for f in sorted((R/'audit'/arm).glob('*.json')):
            if f.stem.count('_')!=3:continue
            item=load(f);timing(key(arm,f.stem,'audit'),item['play'],item['hostSeconds'])
        table(arm+' preparation',top)
        for f in sorted((R/'audit'/arm).glob('*.json')):
            if f.stem.count('_')!=3:continue
            p=load(f)['warmup']
            if p:timing(f.stem,p,None)
    table('Timed content and disjoint averages','Live Ctrl LOD IO Publish Bake Pack Contact Begin UV Actor Props EE-send Models VIF Fence Other Updates Max-T Max-A Max-D Max-total Nearby Cone Sent Materials')
    for f in sorted((R/'audit/live').glob('*.json')):
        if f.stem.count('_')!=3:continue
        p=load(f)['play'];c=p['components'];w=p['work']
        row(f.stem,*[c[k]['mean']for k in 'control choose io publish bake pack contact begin uv actorTicks objectTicks send modelSend drain finish dispatch'.split()],
            p['modelUpdates'],*[w[k]['max']for k in 'tri actors decor sumTri nearby candidates submitted materials'.split()])
    for arm in ['live','final','preview','proof']:
        table(arm+' view audit','Case Sampled Controlled Geom Floor Worst Gap FullPhase PhaseGap Events Prior48/144 Due48/144 Plus30-48/144 FullDue48/144')
        for f in sorted((R/'observer'/arm).glob('*.json')):
            x=load(f);g=x['geometric'];o=x['credit']
            def pair(t,k='geometry'):return '/'.join(map(str,x[t][k]))
            row(key(arm,f.stem,'observer'),x['observed'],x['controlled'],g['passed'],g['minimum'],g['worst'],g.get('longest'),
                o['passed'],o.get('longest'),x['500ms']['n'],pair('prior'),pair('500ms'),pair('+30'),pair('500ms','credit'))
    table('DVD delivery by phase','Guest Phase Frames Requested-m Accepted-m Holds Keys Issued Bytes Installs Evictions Reissues Canceled Stale Invalid Peak With-props Max-props')
    for arm in ['live','final']:
        for f in sorted((R/'audit'/arm).glob('long*.json')):
            v=load(f)['io']
            for name in ['prepare','out','turn0','return','turn1','revisit','total']:
                r=v['total']if name=='total'else v['sections'][name]
                row(arm+'/'+f.stem,name,*[r[k]for k in 'n asked moved held distinct reads bytes installed evicted reissued cancelled late bad peak withProps maxObjects'.split()])
    table('Minimal and allocator inventory','Guest Case Frames Ready-avg Peak Held Metres Installs Evictions Startup Heap Concurrent-steps Concurrent-heap Stack-seen Process Terrain Host-s')
    mem=memory()
    for arm in ['play','terrain','memory']:
        for k,r in sorted(mem[arm]['trials'].items()):
            row(arm,k,*[r.get(j)for j in 'frames mean peak denied moved installs evictions processAtStartup heap concurrent concurrentHeap stackSeen process terrainCharge host'.split()])
    table('Readbacks and validation excluded from time comparisons','Name Steps Warmup Witness Stride Host-s End-state')
    for arm in ['preview','fit','support','proof','ids','live']:
        for f in sorted((R/arm).glob('*/run.json')):
            info=load(f);fields=info['config'].split()
            if len(fields)!=10 or not (int(fields[5])or int(fields[-1])):continue
            x=load(f.parent/'summary.json')
            row(arm+'/'+f.parent.name,x['n'],fields[4],fields[5],fields[9],info['wallSeconds'],'complete')
    lines+=['','Observer gaps are consecutive misses below 95% at 48 squared. A dash means sparse sampling. '
            'The full-phase column retains the old phase requirement. Due is the first flip at or after 500.5 ms. '
            'Observer JSON files include actual time offsets, hit counts and failure spans. The [event paths](live-causes.json) track actual page generations. '
            'Preflight uses the original [historical builds](pin). Both [first disc](dvd/disc/guest.txt) and [release disc](play/disc/guest.txt) reached 900 updates without HostFS.']
    (R/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':render()
