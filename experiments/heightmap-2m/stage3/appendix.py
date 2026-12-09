"""Format both arms directly from Stage 3 reductions."""
from primary import *

def tables(root,dest):
    perf=read(root/'primary.json')
    diag=read(root/'diagnostics.json')
    vis=read(root/'visual/visual.json')
    main=perf['main']
    lines=['# H2 Stage 3 measurements','',
      'Guest milliseconds, bytes and raw counts. Scored series exclude only update zero from each boot. Percentiles use pooled observations within each route or the whole campaign. Frame indices start at zero. The [report](REPORT.md) defines the scopes and measurement limits.']
    def section(title,head,note=''):
        lines.extend(['','## '+title,''])
        if note:lines.extend([note,''])
        lines.extend(['|'+head+'|','|'+'---|'*(head.count('|')+1)])
    def row(*cells):
        lines.append('|'+'|'.join(f'{x:.4f}' if isinstance(x,float) else str(x) for x in cells)+'|')
    def q(d,k='work',fields='mean p50 p95 p99 max'):
        return ' / '.join(f"{d['times'][k][n]:.4f}" for n in fields.split())
    def work(d):return q(d,'work','mean p99 max')
    def means(d,keys):
        return [d['times'][k]['mean'] for k in keys.split()]
    def counts(d,keys):
        return [d['counts'][k]['sum'] for k in keys.split()]
    pairs=[(name,arm,m['routes'][name] if name!='Overall' else m['pooled']) for name in ROUTES+['Overall'] for arm,m in main.items()]
    section('Scored work','Route|Build|Updates|Work mean / P50 / P95 / P99 / max|Over 10|Longest run|Select mean / P50 / P95 / P99 / max')
    for name,arm,d in pairs:
        row(name,arm,d['n'],q(d),d['above10'],d['longestRun'],q(d,'select'))
    section('Pacing','Route|Build|Period mean / P50 / P95 / P99 / max|Camera delay P99 / max|Mean deliberate wait|Work over field|Late periods')
    for name,arm,d in pairs:
        row(name,arm,q(d,'period'),q(d,'late','p99 max'),*means(d,'wait'),d['aboveField'],d['periodLate'])
    for title,keys,labels in [('Surface and renderer','decode service poll submit end','Native|Blend|Pack|Submit|endFrame'),
                              ('Nested scopes','prepare visit operation stall terrain','Prepare|Visit|Pool fence|Stall|Terrain')]:
        section(title+' mean / P99 / max','Route|Build|'+labels)
        for name,arm,d in pairs:row(name,arm,*[q(d,k,'mean p99 max') for k in keys.split()])
    section('Submitted geometry','Route|Build|Native patches|Blend calls|Strip writes|Submitted patches|Triangles|Packages|Max triangles|LOD0 frames')
    for name,arm,d in pairs:row(name,arm,*counts(d,'transaction job funding'),d['patches'],*counts(d,'triangles packages'),d['counts']['triangles']['max'],d['counts']['tri0']['frames'])
    section('Independent boots','Boot|Build|Work mean / P99 / max|Peak index|Over 10|Horizontal m/s|Read|Bounds|Setup|Root|Work 0|End 0|First plan end',
        'Read and setup are separate startup scopes. End times are elapsed guest times from the benchmark clock origin. Speeds use the 1200 moving intervals on straight flights and the full path including stops elsewhere.')
    for case in MAIN:
        for arm,m in main.items():
            b=m['boots'][case]
            row(case,arm,work(b),b['peakIndex'],b['above10'],b.get('straight',b['speed']),*[b['startup'][k] for k in ('read','bounds','setup','root','work','firstEnd','planEnd')])
    section('First publication and long returns','Boot|Build|Frame|Work|End|Select|Native|Blend|Pack|Published|Returned|Longest gap|Triangles|3 updates|31 updates',
        'First plan without fallback at each boot and stationary reversals with a visibility gap of at least 300 updates. Window sums start at the event and include it. All detected reversals and both camera vectors are in primary.json.')
    for case in MAIN:
        for arm in ARMS:
            d=perf['events'][arm][case]
            for a in [d['initial']]+[x for x in d.get('turns',[]) if x['maxReturn']>=300]:
                row(case,arm,*[a[k] for k in ('frame','work','end','select','decode','service','poll','sent','returns','maxReturn','triangles')],a['windows']['3'],a['windows']['31'])
    section('Motion and stops on first boots','Route|Window|Indices inclusive|Compact work mean / P99 / max|Stage 3 work mean / P99 / max|Native preparations|Blend calls|Strip writes')
    for case,areas in WINDOWS.items():
        for key,x,y in areas:
            a,b=[perf['windows'][arm][key] for arm in ARMS]
            row(case,key,f'{x}–{y-1}',work(a),work(b),*counts(b,'transaction job funding'))
    section('Matched memory','Route|Build|Live|Reserved|High-water|Envelope|Observer|Charged|Limit|Change %',
        'Maximum over starts per route. Charged adds load growth outside the matched statics and any increase in the no-terrain heap floor. The percentage uses that route’s Compact envelope.')
    section_rows=[]
    for route in ROUTES:
        ids=[k for k in MAIN if k.startswith(route+'-')]
        for arm,m in main.items():
            items=[m['memory'][k] for k in ids]
            guard=max((perf['guard'][k] for k in ids),key=lambda a:a['percent'])
            row(route,arm,*[max(i[k] for i in items) for k in ('live','reserved','watermark','envelope','observer')],
                *([guard[k] for k in ('charged','limit','percent')] if arm=='Stage3' else ['—']*3))
            for mode,data in [('terrain',[i['process'] for i in items]),('empty',[m['zeros'][route]])]:
                section_rows.append([route,arm,mode,*[max(i[k] for i in data) for k in ('load','floor','live','reserved','maxHeap','stack','measuredTotal')],
                                     32*1024*1024-min(i['freeEstimate'] for i in data)])
    section('Whole process observations','Route|Build|Mode|Load|Heap floor|Heap live peak|Heap reserved peak|Heap high|Observed stack|Load + high + observed stack|EE unavailable peak',
        'Includes the light observer in each arm. The stack hook measures only the tracked depth. The last column independently subtracts the smallest sampled free RAM from 32 MiB, including system reservations and excluding reusable allocator slack.')
    for r in section_rows:row(*r)
    section('Circuit lap ends','Boot|Build|Update|Live|Reserved|Process heap high|Slots|Banks')
    for case in ['circuit-1','circuit-2']:
        for arm,m in main.items():
            for a in m['memory'][case]['laps']:row(case,arm,*[a[k] for k in ('frame','live','reserved','high','logical','banks')])
    section('Short screens','Variant / case|Work mean / P50 / P95 / P99 / max|Blend|Pack|End|Highlight|Work there|Process heap high|Changed counters',
        'Highlight is the first published plan for flight, the hard turn at 1188 or the stationary reveal at 600. Heap includes the observer. Only the finalist receives full matched memory checks.')
    for tag,d in diag['screens'].items():
        row(tag,q(d),*means(d,'service poll end'),d['highlight']['frame'],d['highlight']['work'],d['heap'],', '.join(d['changes']) or 'none')
    section('Exclusive renderer probe','Arm / cut|Window|Light work|Probe work|Probe end|BoxScan|BoxMerge|BakeBlock|Scratch|Copy|Queue waits|Bakes|Bytes copied',
        'Times are window means. Counts are totals. Waits include sequence, fence, DMA, GIF and drain. The detailed exclusive ledger and residual are in diagnostics.json. The probe is excluded from qualification.')
    for tag,d in diag['probe'].items():
        for key,v in d.items():
            if not isinstance(v,dict) or 'selfMs' not in v:continue
            u=v['selfMs']
            row(tag,key,v['lightMean'],v['workMean'],v['endMean'],*[u[k] for k in ('BoxScan','BoxMerge','BakeBlock','Scratch','Copy')],
                 sum(u[k] for k in ('SequenceWait','FenceWait','DmaWait','GifWait','DrainWait')),v['total']['bakedBuilds'],v['total']['copiedBytes'])
    section('Morph comparison','Build / window|Morph|Work mean / P99 / max|Native|Blend|Pack|Submit|End|Blend calls|Writes|Patches|Triangles|Packages',
        'Moving flight 121–419 and turn 1184–1195. All times after the work column are means. M0 retains boundary constraints.')
    for tag,d in diag['M0'].items():
        for mode in ('ON','OFF'):
            a=d[mode]
            row(tag,'M0' if mode=='OFF' else mode,work(a),*means(a,'decode service poll submit end'),*counts(a,'job funding'),a['patches'],*counts(a,'triangles packages'))
    section('Independent observers','Case|Build|Reference mean|Recorded mean|Readback mean / max|Recorder bytes|Trace mean|Peak slots|Peak banks',
        'Readback follows the scored work and excludes the synchronization before the read. Special object and pressure cases also change the workload relative to the light reference. Trace is a separate boot.')
    for name,p in diag['observers'].items():
        for arm in ARMS:
            a=p[arm]
            tr=diag['traces'].get(name,{}).get('work',{}).get(arm,{})
            rb=a['readback']
            row(name,arm,a['referenceMean'],a['mean'],' / '.join(f'{rb[n]:.4f}' for n in ('mean','max')) if rb else '—',a['bytes'],tr.get('mean','—'),a['maxSlots'],a['maxBanks'])
    section('Paired rendering','Scenario|Surfaces|RGB pairs|Changed transfers|Changed depths|Changed RGB pixels|Shared contacts|Max edge delta mm|Above 1 mm|Culled|Suspect')
    for name,d in vis.items():
        row(name,d['pairs'],d['rgb'],'no' if d['sameRecords'] else 'yes',d['changedDepth'],d['changedRGB'],d['edges'],1000*d['maxEdge'],d['over1mm'],d['culled'],d['suspect'])
    section('Full source depth error','Case|Band m|P95|P99|Max|Frame of max|Pixel x,y|Source / drawn m',
        'Worst per-frame absolute ray-depth statistics in metres, all shared hits, no silhouette exclusion. The three maxima can come from different frames. Blank bands have no joint hits. Each per-frame result is archived in visuals.zip.')
    for name,d in vis.items():
        for k,band in zip(('0','32','96'),('[0,32)','[32,96)','[96,∞)')):
            b=d['bands'][k]
            if not b:row(name,band,*['—']*6);continue
            m=b['max']
            row(name,band,*[b[u]['value'] for u in ('p95','p99','max')],m['frame'],m['pixel'],' / '.join(f'{x:.4f}' for x in m['depths']))
    section('Coverage and skyline','Case|Missing|Extra|Interior missing|Interior extra|Above depth tolerance|Skyline P95|P99|Max',
        'Worst value per case and its update in parentheses. Interior excludes the original two-pixel boundary. All other columns retain raw differences. Counts are pixels and skyline distances are pixels.')
    for name,d in vis.items():
        row(name,*[f"{d[k]['value']:.3f} ({d[k]['frame']})" for k in ('missing','extra','interiorMissing','interiorExtra','aboveTolerance','skylineP95','skylineP99','skylineMax')])
    section('Seven continuity views','View|Reference|Near P95 / P99 / max m|Raw missing / extra|Interior missing / extra|Skyline P95 / P99 / max px')
    for name in ('central','legacy'):
        for f,old in vis[name]['historical'].items():
            for tag,v in [('Historical',old),('Full',vis[name]['images'][f])]:
                b=v['radial']['0']
                row(name+' '+f,tag,' / '.join(f'{b[k]:.5f}' for k in ('p95','p99','max')) if b.get('joint') else '—',
                    f"{v['aOnly']} / {v['qOnly']}",f"{v['interiorMissing']['count']} / {v['interiorExtra']['count']}",
                    ' / '.join(f'{v[k]:.3f}' for k in ('skylineP95','skylineP99','skylineMax')))
    dest.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':tables(Path(sys.argv[1]).resolve()/'stage3',HERE/'TABLES.md')
