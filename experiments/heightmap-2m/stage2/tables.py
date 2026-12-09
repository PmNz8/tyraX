"""Generate the detailed benchmark appendix from decoded EE counters."""
from measure import *
def write_tables(summary,dest,visual):
    lines=['# Timing and memory appendix','',
           'Guest milliseconds, excluding only update zero from each boot. Routes pool their own starts. The longest run is consecutive work above 10 ms within one boot. Delay is the observed camera set time minus its absolute due time.','']
    def section(title,head):
        lines.extend(['','## '+title,'','|'+head+'|','|'+'---|'*(head.count('|')+1)])
    def row(*values):
        lines.append('|'+'|'.join(str(v) for v in values)+'|')
    def quantiles(d,k,keys='p50 p95 p99 max'):
        return ' / '.join(f"{d['times'][k][n]:.4f}" for n in keys.split())
    main=summary['main']
    pairs=[(name,arm,d) for name in ['T1','T2','T320','T340','circuit','Overall'] for arm,v in main.items()
           for d in [v['pooled'] if name=='Overall' else v['routes'][name]]]
    section('Work and selection','Route|Build|Count|Work mean|Work P50 / P95 / P99 / max|Over 10|Longest run|Select mean / P50 / P95 / P99 / max')
    for route,arm,d in pairs:
        row(route,arm,d['n'],quantiles(d,'work','mean'),quantiles(d,'work'),d['above10'],d['longestRun'],quantiles(d,'select','mean p50 p95 p99 max'))
    section('Pacing','Route|Build|Period P50 / P95 / P99 / max|Delay P99 / max|Pacing wait mean|Work above one field')
    for route,arm,d in pairs:
        row(route,arm,quantiles(d,'period'),quantiles(d,'late','p99 max'),quantiles(d,'wait','mean'),d['aboveField'])
    for title,keys,labels in [('Surface and renderer','decode service poll submit end','Native|Blend|Pack|Submit|endFrame'),
                              ('Nested scopes','prepare visit operation stall terrain','Prepare|Visit|Pool fence|Stall|Terrain')]:
        section(title+' mean / P99 / max','Route|Build|'+labels)
        for route,arm,d in pairs:row(route,arm,*[quantiles(d,k,'mean p99 max') for k in keys.split()])
    section('Generation and submission','Route|Build|Native patches|Blend calls|Strip writes|Submitted patches|Triangles|Packages|Max triangles')
    for route,arm,d in pairs:
        counts=d['counts']
        row(route,arm,*[counts[k]['sum'] for k in ('transaction','job','funding')],d['patches'],counts['triangles']['sum'],counts['packages']['sum'],counts['triangles']['max'])
    section('Timing per independent boot','Boot|Build|Work P99 / max|Peak index|Over 10|Run lengths x occurrences|Plan P99 / max|Horizontal m/s')
    for k in MAIN:
        for arm,v in main.items():
            b=v['boots'][k];hist=Counter(n for _,n in b['runs'])
            row(k,arm,quantiles(b,'work','p99 max'),b['peakIndex'],b['above10'],', '.join(f'{n} x {m}' for n,m in sorted(hist.items())) or 'none',quantiles(b,'select','p99 max'),round(b.get('straight',b['speed']),4))
    lines.extend(['','Speed uses the 1200 moving intervals on T320 and T340 and the complete route including stops elsewhere.'])
    section('Paired RAM in bytes','Boot|Build|Live|Reserved|Watermark|Envelope|Live peak index|Reserved peak index|Observer|Paired work P99')
    for k in main['H2']['memory']:
        for arm,v in main.items():
            b=v['memory'][k]
            row(k,arm,b['live'],b['reserved'],b['watermark'],b['envelope'],b['livePeak']['frame'],b['reservedPeak']['frame'],b['observer'],round(b['paired']['p99'],4))
    section('Selected windows on boot 1','Window|Frames|H2 mean / max|Compact mean / max|Compact plan mean / max|Native|Blends|Packs')
    for name,b in summary['windows']['compact'].items():
        a=summary['windows']['H2'][name]
        row(name,b['n'],quantiles(a,'work','mean max'),quantiles(b,'work','mean max'),quantiles(b,'select','mean max'),*[b['counts'][key]['sum'] for key in ['transaction','job','funding']])
    section('Diagnostic motion windows','Build / prefix|Morph|Work mean / P99 / max|Native mean|Blend mean|Pack mean|Submit + end mean|Patches|Triangles|Packages')
    for k,pair in summary['M0'].items():
        for state in ['ON','OFF']:
            d=pair[state]
            row(k,state,quantiles(d,'work','mean p99 max'),*[quantiles(d,key,'mean') for key in ['decode','service','poll','submitEnd']],d['patches'],d['counts']['triangles']['sum'],d['counts']['packages']['sum'])
    section('Short selection screens','Build / prefix|Work mean / P99 / max|Select mean / P99 / max|Whole heap high|First plan index|Changed counters')
    for k,d in summary['screens'].items():
        row(k,quantiles(d,'work','mean p99 max'),quantiles(d,'select','mean p99 max'),d['header']['maxHeap'],d['startup']['firstPlan'],', '.join(d['changes']) or 'none')
    section('Diagnostic overhead','Route|Light mean|Film mean|Readback mean / max|Series bytes|Trace mean')
    for k,d in summary['controls'].items():
        v=d['compact'];trace=summary['traces'].get('trace-'+k)
        row(k,round(d['lightMean'],4),quantiles(v,'work','mean'),f"{v['readback']['mean']:.4f} / {v['readback']['max']:.4f}",v['header']['size'],quantiles(trace['compact'],'work','mean') if trace else '-')
    lines.extend(['','Work ends before the separate screenshot synchronization and readback. The light counterpart of the recovery film runs at normal capacity. Its difference includes the pressure injection.'])
    lines.extend(['','## Matched surfaces and full source','',
        'Each sample is a pair of H2 and compact observations. Both builds have identical reconstructed depth in every pair below. Errors are absolute view depth in metres against the complete 2 m grid. Each worst statistic is selected independently across sampled frames and carries its frame index after @. The camera origin for pixels is top left. Blank bands have no joint hits. Central, legacy and object include startup. Recovery includes deliberately restricted capacity.'])
    section('Coverage and skyline','Sequence|Pairs|RGB pairs|Changed RGB pixels|Changed depths (frames)|Max edge mm|Missing raw / interior|Extra raw / interior|Skyline P95 / P99 / max px')
    def worst(d,keys):
        return ' / '.join(f"{d[k]['value']:.4f}@{d[k]['frame']}" if k in d else '-' for k in keys.split())
    for k,d in visual.items():
        row(k,d['pairs'],d['rgb'],d['changedRGB'],d['changedDepth'],round(1000*d['maxEdge'],5),
            worst(d,'aOnly interiorMissing'),worst(d,'qOnly interiorExtra'),worst(d,'skylineP95 skylineP99 skylineMax'))
    section('Outliers by radial distance','Sequence|Band m|P95 / P99 / max m|Max pixel x,y|Source / drawn depth m')
    for k,d in visual.items():
        for key,label in [('0','0-32'),('32','32-96'),('96','96+')]:
            band=d['bands'][key]
            peak=band.get('max',{})
            row(k,label,worst(band,'p95 p99 max'),peak.get('pixel','-'),' / '.join(f'{v:.4f}' for v in peak.get('depths',[])) or '-')
    section('Seven settled views against two references','View|Reference|Near P95 / P99 / max m|Pixel x,y|Far P95 / P99 / max m|Pixel x,y|Miss / extra|Interior miss / extra|Skyline P95 / P99 / max px')
    for k in ('central','legacy'):
        for f in visual[k]['historical']:
            for name in ('historical','images'):
                d=visual[k][name][f]
                def band(key):
                    x=d['radial'][key]
                    return (' / '.join(f'{x[n]:.6f}' for n in ('p95','p99','max')),x['maxXY']) if x['joint'] else ('-','-')
                row(k+' '+f,'Stage 7' if name=='historical' else 'full grid',*band('0'),*band('96'),
                    f"{d['aOnly']} / {d['qOnly']}",f"{d['interiorMissing']['count']} / {d['interiorExtra']['count']}",
                    ' / '.join(f"{d[n]:.2f}" for n in ('skylineP95','skylineP99','skylineMax')))
    write(dest,'\n'.join(lines)+'\n')

if __name__=='__main__':
    root=Path(sys.argv[1])/'stage2'
    write_tables(read(root/'summary.json'),HERE/'TABLES.md',read(root/'visual/visual.json'))
