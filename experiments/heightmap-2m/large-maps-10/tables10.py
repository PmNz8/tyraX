"""Compute pooled distributions from ticks, never by averaging percentiles."""
from audit10 import *
def group(prefix,arms,speeds,repeats,filename):
    output={}
    for speed in speeds:
        for arm,policy in arms:
            names=[f'{prefix}{speed}-{i}_{policy}_1_3' for i in range(1,repeats+1)]
            values=output[arm+str(speed)]=pooled(arm,names)
            print(arm,speed,values['stats']['service'],values['lost'],flush=True)
    save(R/(filename+'.json'),output)
def all_trials():
    for path in sorted(R.glob('*/*/summary.json')):
        arm,name=path.parent.parts[-2:]
        if (path.parent/'run.json').is_file():trial(arm,name)
def tables():
    heading='| Arm / case | N | Budget | Mean | P95 | P99 | Max | Over | % | Streak | Lost | End | Interval mean / max | Guest s | Asked / moved m | Holds / ms | m/s | Host CPU % | Write ms |'
    section=[heading,'|'+' --- |'*(heading.count('|')-1)]
    def line(key,x,meta):
        st=x['stats'];z=st['service'];it=st['interval']
        cpu='–' if meta.get('hostCpuMean') is None else f"{meta['hostCpuMean']:.1f}"
        return (f"| {key} | {z['n']} | {x['limit']:.3f} | {z['mean']:.3f} | {z['p95']:.3f} | {z['p99']:.3f} | {z['maximum']:.3f} | "
                f"{z['over']} | {z['pct']:.5f} | {z['streak']} | {x['lost']} | {st['end']['mean']:.3f} | "
                f"{it['mean']:.3f} / {it['maximum']:.3f} | {x['flipsMs']/1000:.3f} | {x['asked']:.2f} / {x['moved']:.2f} | "
                f"{x['holds']} / {x['holdMs']:.2f} | {x['mps']:.3f} | {cpu} | {meta['logMs']:.4f} |")
    text=['# Recorded trials','',
        'Times are milliseconds in the guest. Budget applies to readiness from control through the final release. End includes presentation wait. Lost counts missed periods by rounding successive measured flip intervals. The initial window from loop entry to the first flip contributes to duration and service only. Its raw duration appears with an asterisk in the incident table. Holds require a nonzero request. Host CPU is the entire system sampled once per second. Write is the average recorder cost after presentation, including preparation. No capture, validation or allocator runs enter these distributions. The minimally recorded programs are separate. See [the replay notes](RESUME.md).','']
    curves=sorted((R/'audit').glob('*/*.json'))
    runs=[(p.parent.name,p.stem,load(p))for p in curves]
    measured=[(a,b,x)for a,b,x in runs if x['mode']=='timed']
    for group in ['short','long','larger']:
        data=load(R/(group+'.json'));text.extend(['## '+group.capitalize()+' pooled','',*section])
        for name,x in data.items():text.append(line(name,x,x))
        text.append('')
    for key,label in [('play','Individual runs'),('warmup','Preparation only')]:
        text.extend(['## '+label,'',*section])
        for arm,name,a in measured:
            if a[key]:text.append(line(arm+' / '+name,a[key],a))
        text.append('')
    text.extend(['## Readiness and cadence incidents','',
        'Includes preparation at negative steps. Listed when service exceeds its target or a flip interval exceeds 1.5 periods. For all timed tests, the compressed tails also include the worst ready time, every fence group over 2 ms and adjacent frames. The FINISH detail is only available in split.','',
        '| Arm / case | Step | Ready | Drain | Align | Terrain release | Model release | End | Interval | I/O | Terrain / player / objects | Materials | In-flight / issued |',
        '|'+' --- |'*12])
    incidents=[]
    for arm,name,a in measured:
        path=R/'tails'/arm/(name+'.json.gz')
        for r in loadz(path)['context']:
            if r['service']/MS<=a['play']['limit']and r['interval']/MS<=1.5*GAME:continue
            val=lambda k:(f'{r[k]/MS:.4f}'+('*'if k=='interval'and r['k']==0 else ''))if k in r else '–'
            times=' | '.join(map(val,['service','drain','align','terrainRelease','modelRelease','end','interval','io']))
            text.append(f"| {arm} / {name} | {r['i']} | {times} | {r['tri']} / {r['actors']} / {r['decor']} | {r['materials']} | {r.get('inflight','–')} / {r.get('issued','–')} |")
            incidents.append(dict(arm=arm,name=name,step=r['i'],threshold=a['play']['limit'],record=r))
    save(R/'incidents.json',dict(ticksPerMs=MS,events=incidents))
    text.extend(['','## Minimal controls','',
        'No per-frame recorder. The summary only counts service above 10 ms. A peak above one period establishes at least one long service, without giving a missed presentation count.','',
        '| Arm / case | N | Mean | Max | Over 10 | Moved m | Evicted | Process B |',
        '|'+' --- |'*8])
    mem=load(R/'memory.json')
    for arm in ['pin-play','play','terrain','heavy0','heavy1']:
        for name,x in sorted(mem[arm]['trials'].items()):
            r=load(R/arm/name/'summary.json')['record']
            text.append(f"| {arm} / {name} | {x['frames']} | {x['mean']:.3f} | {x['peak']:.3f} | {r['over']} | {x['moved']:.2f} | {x['evictions']} | {x['process']} |")
    text.extend(['','## Geometric coverage','',
        'Only controlled samples. Dense means every step. Route includes cuts saved on publication and around turns. Sites denotes witnesses and markers only. Phase is the separate full M1 criterion. Fractions at the deadline count 48 and 144 grids at the first flip at or after 500.5 ms. Prior and fixed step +30 have separate data in the observer files.','',
        '| Arm / case | Scope | Observed / available | Geometry | Min % | Longest gap | Phase | Prior geom | Due geom | Due phase | Prep geom |',
        '|'+' --- |'*11])
    for f in sorted((R/'observer').glob('*/*.json')):
        x=load(f);g=x['geometric'];prep=x['preparation']
        def mark(tag,k):
            a=x[tag];b=a[k];return f"{b[0]}, {b[1]} / {a['n']}"
        text.append(f"| {f.parent.name} / {f.stem} | {x['kind']} | {x['observed']} / {x['controlled']} | {g['passed']} | {g['minimum']:.3f} | {g.get('longest','–')} | {x['credit']['passed']} | {mark('prior','geometry')} | {mark('500ms','geometry')} | {mark('500ms','credit')} | {prep['passed']} / {prep['n']} |")
    (D/'RESULTS.md').write_text('\n'.join(text)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':
    arms=[('base',2),('live',10)]
    for action in sys.argv[1:]:
        if action=='all':all_trials()
        elif action=='short':group('speed',arms,[20,40],3,'short')
        elif action=='long':group('long',arms,[20,40],3,'long')
        elif action=='larger':group('speed',[('fullbase',2),('fulllive',10)],[40],3,'larger')
        elif action=='tables':tables()
        else:raise ValueError(action)
