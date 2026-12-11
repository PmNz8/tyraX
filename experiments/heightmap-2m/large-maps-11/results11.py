"""Reduce finished traces only. Keep the clean profile, split probe and GS captures separate."""
from lab11 import *
from audit10 import trial,pooled,digest
from metrics7 import loadz
from collections import Counter
import statistics
def schedule():
    baseline=load(T/'results/live/speed40-1_10_1_3/run.json')
    runs=[]
    for f in R.glob('*/*/run.json'):
        info=load(f);h=load(f.parent/'host.json')
        for k in ('bios','profile','application','gs','cpu','speed'):assert info[k]==baseline[k],(k,f)
        assert not int(info['speed']['EECycleRate'])and info['speed']['fastCDVD']=='false'
        assert info['hostfs']==(info['config']!='disc')
        data=h['systemCpuPct']
        runs.append(dict(case=f.parent.relative_to(R).as_posix(),start=h['start'],end=h['finish'],
            hostMs=1000*(h['finish']-h['start']),samples=len(data),mean=statistics.mean(data)if data else None,
            peak=max(data,default=None),disc=info['disc'],settings=info['profile']))
    runs.sort(key=lambda r:r['start'])
    assert all(x['end']<=y['start']for x,y in zip(runs,runs[1:]))
    save(R/'schedule.json',runs)
    print(len(runs),'serial launches, same software profile and BIOS')
def stats():
    for path in sorted(R.glob('*/*/summary.json')):
        arm,name=path.parent.parts[-2:]
        if (path.parent/'run.json').is_file():trial(arm,name)
def paired():
    short={};long={};different={}
    for speed in [20,40]:
        for prefix,n,group in [('speed',3,short),('long',2,long)]:
            keys=[f'{prefix}{speed}-{j}_10_1_3'for j in range(1,n+1)]
            for arm in ['base','live']:
                group[arm+str(speed)]=pooled(arm,keys)
                x=group[arm+str(speed)]
                print(prefix,speed,arm,x['stats']['service'],x['lost'],flush=True)
            if prefix=='speed':
                for name in keys:different[name]=compare('base','live',name)
        different[f'speed{speed}_10_1_0']=compare('base','live',f'speed{speed}_10_1_0')
        different[f'speed{speed}-reverse_10_1_0']=compare('base','live',f'speed{speed}-reverse_10_1_0')
    different['speed40_10_1_3']=compare('more','full','speed40_10_1_3')
    for key in ['mix_10_1_3','flight_10_0_0','diagonal_10_0_0','pivot_10_0_0','pivot_10_1_3','reserve_10_0_0']:
        different[key]=compare('base','live',key)
    for k in ['start-new','blind-new','relocate','hover']:
        key=k+'_10_1_3'
        different['meter/'+key]=compare('live','meter',key)
    terrain={arm+str(speed):pooled(arm,[f'speed{speed}_10_1_0',f'speed{speed}-reverse_10_1_0'])
             for speed in [20,40] for arm in ['base','live']}
    save(R/'terrain.json',terrain)
    save(R/'paired.json',different)
    save(R/'short.json',short);save(R/'long.json',long)
def compare(a,b,name):
    def group(arm):
        m,_,rows=read(R/arm/name);return rows[m['prepare']:]
    x,y=map(group,(a,b))
    keys='px pz x z yaw pitch eye h heading clip sample phase tri actors decor submitted materials asked moved reason count new screen'.split()
    counter={k:sum(r[k]!=s[k]for r,s in zip(x,y))for k in keys}
    counter['active']=sum(not np.array_equal(r['active'],s['active'])for r,s in zip(x,y))
    def sorted_cut(r):
        a=r['active']
        return a[np.argsort(a[:,0])]
    counter['differentNodeOrPhase']=sum(not np.array_equal(sorted_cut(r),sorted_cut(s))for r,s in zip(x,y))
    counter['plan']=sum(not np.array_equal(r['plan'],s['plan'])for r,s in zip(x,y))
    return dict(control=a,candidate=b,n=[len(x),len(y)],differences=counter,
            maxEyeDifference=max(abs(r['eye']-s['eye'])for r,s in zip(x,y)),
            maxPositionDifference=max(math.hypot(r['px']-s['px'],r['pz']-s['pz'])for r,s in zip(x,y)))
def meter():
    data={}
    for folder in (R/'meter').glob('*/summary.json'):
        m,_,rows=read(folder.parent)
        g=[r for r in rows if r['screen']&1]
        assert g and all((0<r['signature']<=r['modelRelease'])if r['screen']&1 else not r['signature']for r in rows)
        data[folder.parent.name]=dict(panel=distribution([r['signature']/MS for r in g],GAME),
            release=distribution([(r['modelRelease']-r['signature'])/MS for r in g],GAME))
    save(R/'meter.json',data)
def tables():
    text=['# Recorded trials and evidence','',
      'Times use the guest clocks in milliseconds. Ready includes DMA, GS alignment, release of both stream groups and any entry panel. End includes the wait for presentation. The isolated meter separates the panel from the final release. Missed refreshes are rounded from measured intervals. The first flip has no predecessor. Holds require an actual request. See [the reproduction notes](RESUME.md).','']
    heading='| Arm / case | N | Budget | Mean | P95 | P99 | Max | Over | % | Streak | Lost | End | Interval mean / max | Guest s | Asked / moved m | Holds / ms | m/s | Host CPU % | Write ms |'
    section=[heading,'|'+' --- |'*(heading.count('|')-1)]
    def line(key,x,meta):
        st=x['stats'];z=st['service'];it=st['interval']
        cpu='–' if meta.get('hostCpuMean') is None else f"{meta['hostCpuMean']:.1f}"
        return (f"| {key} | {z['n']} | {x['limit']:.3f} | {z['mean']:.3f} | {z['p95']:.3f} | {z['p99']:.3f} | {z['maximum']:.3f} | "
                f"{z['over']} | {z['pct']:.5f} | {z['streak']} | {x['lost']} | {st['end']['mean']:.3f} | "
                f"{it['mean']:.3f} / {it['maximum']:.3f} | {x['flipsMs']/1000:.3f} | {x['asked']:.2f} / {x['moved']:.2f} | "
                f"{x['holds']} / {x['holdMs']:.2f} | {x['mps']:.3f} | {cpu} | {meta['logMs']:.4f} |")
    for group in ['short','long','terrain']:
        text.extend(['## '+group.capitalize()+' pooled','',*section])
        for k,x in load(R/(group+'.json')).items():text.append(line(k,x,x))
        text.append('')
    tests=[(p.parent.name,p.stem,load(p))for p in sorted((R/'audit').glob('*/*.json'))if load(p)['mode']=='timed']
    for k,label in [('play','Individual intervals including cold and relocated entry'),('warmup','Negative-step preparation')]:
        text.extend(['## '+label,'',*section])
        for arm,name,a in tests:
            if a[k]:text.append(line(arm+' / '+name,a[k],a))
        text.append('')
    text.extend(['## Startup and entry readiness','',
        'The request precedes the first tick of a relocation. Initial times include program startup. All times denote presentation of the corresponding state. The first allowed step can be idle. Stable means no later failure in this window. For the superseded request, the empty world fields are intentional.','',
        '| Arm / case | From step | First | World | Source | Physical | Enabled | Moved | Geometry stable | Phase stable | Hidden | Raw pass | World pass |',
        '|'+' --- |'*13])
    for f in sorted((R/'entry').glob('*/*.json')):
        for w in load(f)['windows']:
            at=lambda k:f"{w[k]['atMs']:.2f}" if w[k] else '–'
            times=' | '.join(map(at,['first','firstWorld','firstHeight','firstContact','enabled','accepted','stableGeometry','stablePhase']))
            a,b=w['all'],w['shown']
            text.append(f"| {f.parent.name} / {f.stem} | {w['first']['i']} | {times} | {w['hidden']} | {a['geometric']}/{a['n']} | {b['geometric']}/{b['n']} |")
    text.extend(['','## Readiness and cadence incidents','',
       'Every timed service above budget and every flip interval above 1.5 periods. The context files also retain long fence groups and adjacent frames. Negative steps are preparation. First intervals marked * start at loop entry. Displayed release spans include the panel on hidden steps except in meter. GS detail is available on traced arms only.','',
       '| Arm / case | Step | Panel | Ready | Drain | Align | FINISH wait | Terrain release | Model release | End | Interval | I/O | Terrain / player / objects | Materials | In-flight / issued |',
       '|'+' --- |'*15])
    incidents=[]
    for arm,name,a in tests:
        for r in loadz(R/'tails'/arm/(name+'.json.gz'))['context']:
            if r['service']/MS<=a['play']['limit']and r['interval']/MS<=1.5*GAME:continue
            def time(k):
                if k=='finishWait' and not arm.startswith('traced'):return '–'
                x=r[k]-(r['signature'] if k=='modelRelease'and arm=='meter'else 0)
                return f'{x/MS:.4f}'+('*'if k=='interval'and r['k']==0 else '')
            times=' | '.join(map(time,['service','drain','align','finishWait','terrainRelease','modelRelease','end','interval','io']))
            text.append(f"| {arm} / {name} | {r['i']} | {r['screen']&1} | {times} | {r['tri']} / {r['actors']} / {r['decor']} | {r['materials']} | {r['inflight']} / {r['issued']} |")
            incidents.append(dict(arm=arm,name=name,step=r['i'],threshold=a['play']['limit'],record=r))
    save(R/'incidents.json',dict(ticksPerMs=MS,events=incidents))
    text.extend(['','## Geometry and full phase','',
       'Dense covers every step. Route samples installations, turns, returns and periodic cuts. Sites covers marker and witness steps. Each due pair shows 48 and 144 grids at the first presentation at or after 500.5 ms. The raw observer records the prior presentation and fixed step +30.','',
       '| Arm / case | Scope | Observed / available | Geometry | Min % | Longest gap | Phase | Phase gap | Prior geom | Due geom | Due phase | Prep geom |',
       '|'+' --- |'*12])
    for f in sorted((R/'observer').glob('*/*.json')):
        x=load(f);g=x['geometric'];prep=x['preparation']
        def mark(tag,k):
            a=x[tag];b=a[k];return f"{b[0]}, {b[1]} / {a['n']}"
        text.append(f"| {f.parent.name} / {f.stem} | {x['kind']} | {x['observed']} / {x['controlled']} | {g['passed']} | {g['minimum']:.3f} | {g.get('longest','–')} | {x['credit']['passed']} | {x['credit'].get('longest','–')} | {mark('prior','geometry')} | {mark('500ms','geometry')} | {mark('500ms','credit')} | {prep['passed']} / {prep['n']} |")
    text.extend(['','## Minimal controls','',
       'No large recorder. These runs expose only the count over 10 ms and lack enough timing detail for a missed-refresh count.','',
       '| Arm / case | N | Mean | Max | Over 10 | Moved m | Evicted | Process B |','|'+' --- |'*8])
    mem=load(R/'memory.json')
    for arm in ['original','play','bare','terrain','oldmore','big']:
        for name,x in sorted(mem[arm]['trials'].items()):
            r=load(R/arm/name/'summary.json')['record']
            text.append(f"| {arm} / {name} | {x['frames']} | {x['mean']:.3f} | {x['peak']:.3f} | {r['over']} | {x['moved']:.2f} | {x['evictions']} | {x['process']} |")
    (D/'RESULTS.md').write_text('\n'.join(text)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':
    tasks=dict(schedule=schedule,stats=stats,paired=paired,meter=meter,tables=tables)
    for arg in sys.argv[1:]:tasks[arg]()
