"""Aggregate completed EE runs. No observer, witness or capture cost enters speed tables."""
from base8 import *
from metrics7 import table,row,write,savez,loadz
from freeze8 import result,F
from baseline8 import sequence
import memory7,statistics
def load(path):return json.loads(path.read_bytes())
def fields(z):return metrics.fields(z if 'service'in z else {'service':z})
def fit(y,**features):
    X=np.column_stack([np.ones(len(y)),*features.values()])
    beta,_,rank,_=np.linalg.lstsq(X,y,rcond=None)
    residual=y-X@beta
    return dict(ms=dict(zip(['intercept',*features],beta.tolist())),n=len(y),rank=int(rank),
        r2=float(1-np.var(residual)/np.var(y)),rmse=float(np.sqrt((residual**2).mean())))
def scaling():
    a=result('fixed').astype(float);b=result('longer').astype(float);c=result('counters').astype(float)
    ref=np.vstack([a,b])
    for z in [a,b]:assert np.array_equal(c[:,7:11],z[:,7:11])
    tri=a[:,7];vertices=c[:,12];probes=c[:,20];leaves=c[:,15]
    from freeze8 import cases
    g=[x for name,n in cases for x in read(SEVEN/'results/final'/name)[2] if x['i']<n]
    fresh=np.array([r['new'] for r in g]);active=np.array([r['n'] for r in g]);pressure=np.array([r['cap']<7168 for r in g])
    assert np.array_equal(tri,[r['tri'] for r in g])
    full=~pressure
    return dict(bake=fit(a[:,0]/MS,active=active,new=fresh,updatedPoints=vertices),
        pack=fit(a[full,1]/MS,vertices=3*tri[full],leafTests=leaves[full],visitedNodes=probes[full],
                 fallbackCells=c[full,14],seamTriangles=c[full,16]),
        send=fit(ref[:,4]/MS,vertices=3*ref[:,7],vifSubmissions=ref[:,11]),
        uv=fit(a[:,3]/MS,vertices=3*tri),meanWaitInSendMs=float(c[:,19].mean()/MS),
        submitted={k:float(v[:,11].mean())for k,v in [('fixed',a),('longer',b)]},
        commandQwords=float(c[:,18].mean()),confirmedPackets=bool(np.all(c[:,17]==c[:,11])))
def screen():
    out={}
    for arm in ['engine','belt','predict','steer','short']:
        t=metrics.timing(arm,['flight-1'])
        z=sequence(R/arm/'flight-1',R/'quality'/arm/'flight-1.json.gz')
        game=loadz(R/'quality'/arm/'flight-1.json.gz')[180:]
        out[arm]=dict(timing=t['service'],turn=t['sections']['turn']['service'],tri=t['tri'],sequence=z,
            minimum=min(quality.pct(x['obs'][0],'geometric')for x in game),
            geom375=quality.pct(game[375]['obs'][0],'geometric'),old375=quality.pct(game[375]['obs'][0]))
    save(R/'screen.json',out)
    scale=scaling();save(R/'scaling.json',scale)
    costs=load(R/'frozen/costs.json')
    lines=['# Same cuts and policy screen','','All costs use guest milliseconds. A subtotal includes Bake, Pack, Begin, UV, Send, drain and GS synchronization with deregistration. Forced media loads, recorded inputs and hashes are outside those brackets. The full runtime below measures the entire service.']
    lines+=table('Frozen surface and camera','Guest Population N Bake Pack Begin UV Send Drain GS Subtotal P95 P99 Max')
    for arm in ['fixed','row','parent','blend','longer','combined']:
        for name,x in costs[arm].items():
            row(lines,arm,name,x['subtotal']['n'],*[x['means'][f]for f in F[:7]],*fields(x['subtotal'])[:4])
    lines+=['','Dense means at least 4,700 triangles, no fresh grids and up to eight changed phases. Moving requires at least 30 changed phases and no new grids. Creating needs four or more new grids. Arrival requires a new grid and an installation, which may concern different nodes. Peak is the pressure update 264. These overlapping subsets include preparation. Every row matched both full stream CRCs, triangle count and prefix. Counters is a separate instrumented executable excluded from timing.']
    lines+=table('Descriptive fits on matched inputs','Component N R² RMSE-ms Intercept-ms Slopes-µs-per-unit')
    for k in ['bake','pack','uv','send']:
        z=scale[k];row(lines,k,z['n'],z['r2'],z['rmse'],z['ms']['intercept'],', '.join(f'{v} {b*1000:.5f}'for v,b in z['ms'].items() if v!='intercept'))
    lines+=['','The dependent variables are uninstrumented. The additional validation build observes identical cuts and supplies point counts, tile visits and command counts. Pack excludes the different low-cap algorithm. Leaf tests count visits to the visibility filter. Fallback cells count its explicit cell loop. Send pools the two bag spans, uses actual VIF sequence deltas and includes renderer classification, command generation and internal waits. A submission can cover multiple packages. Predictors correlate. Intercepts are extrapolations and individual slopes are associations, including negative values. See [fits](scaling.json).']
    lines+=table('One complete historical flight per screen','Arm Mean P95 P99 Max Over Percent Streak Mean-tri Turn-mean Turn-P95 Geom-passes Max-gap Min-percent Geom375 Old375')
    for arm,z in out.items():
        g=z['sequence']['geometric']
        row(lines,arm,*fields(z['timing']),z['tri'],z['turn']['mean'],z['turn']['p95'],g['passFrames'],g['maxGap'],z['minimum'],z['geom375'],z['old375'])
    write('SCREEN.md',lines)
def cases(name):
    return [f'{name}-{j}'for j in range(1,4)] if name in ['flight','traverse','speed20','speed40']else [name+'-1' if name in ['speed76','speed120']else name]
def profiles():
    for name in ['traverse','flight','speed20','speed40','speed76','speed120','pivot','blind','holdout','start','pressure','walk4500','walk3000','fault','turns','texture']:
        if name in ['traverse','flight']:baseArm='pin/final'
        elif name.startswith('speed') or name in ['pivot','blind']:baseArm='reference'
        else:baseArm='archive'
        for arm in (baseArm,'final'):yield arm,name,cases(name)
    for label in ['holdout-2','speed120-2','turns-2']:
        yield 'final',label,[label]
def timing():
    records={};prior=load(SEVEN/'results/timing.json')
    for arm,name,names in profiles():
        if arm=='archive':
            z=prior['final/'+name]
        else:
            if not all((R/arm/x/'summary.json').exists()for x in names):continue
            z=metrics.timing(arm,names)
        records[arm+'/'+name]=z
    save(R/'timing.json',records)
    lines=['# Terrain service on the DVD path','','Fresh stage 7 binaries are pin/final. Reference adds the spatial driver. Archive is the pinned stage 7 measurement. Final uses the selected build and its own ISO. All percentiles are empirical linear quantiles. Streaks reset between runs. Host seconds include loading and deferred output. Guest duration sums the entry-to-entry step clock. No wall-clock value is used as a model of PS2 speed.']
    for label,field in [('Controlled updates',None),('Preparation','preparation')]:
        lines+=table(label,'Run Repeats N Mean P95 P99 Max Over10 Percent Streak Flip-mean Flip-max Lost Guest-s Host-total-s')
        for k,r in records.items():
            z=r.get(field)if field else r
            if z:
                iv=z['components']['interval']
                row(lines,k,z['runs'],z['service']['n'],*fields(z),iv['mean'],iv['maximum'],z['lost'],z['guestMs']/1000,'–' if field else sum(z0 for z0 in r['wallSeconds']))
    lines+=table('Disjoint service components','Run '+' '.join(metrics.PHASE[:12])+' GS-max Count-GS-over2')
    for k,r in records.items():
        row(lines,k,*[r['components'][f]['mean'] for f in metrics.PHASE[:12]],r['components']['finish']['maximum'],r['cohorts'].get('strongGS',{}).get('service',{}).get('n',0))
    lines+=table('Per-run motion totals across the group','Run Asked-m Accepted-m Holds Held-ms Tri-mean Tri-max New-grids Mean-ms-per-run')
    for k,r in records.items():
        row(lines,k,*[r[f]for f in ['asked','moved','denied','waitMs','tri','maxTri','grids']],', '.join(f'{value:.4f}'for value in r['perRun']))
    lines+=['','The first twelve components add to service. Finish includes GS completion and releasing borrowed buffers after VIF drain. Presentation is separate. Lost counts whole missing periods relative to 1001/60 ms. See [timing.json](timing.json) for per-phase and per-case tails, recorded reversals, stop indices, I/O cohorts and warmup. The primary 120 m/s long case is one full seven-reversal traversal per build. Cases ending in -2 in this table are targeted follow-ups reported separately.']
    write('TIMING.md',lines)
    return records
def memory():
    runs={};old=load(SEVEN/'results/memory.json')
    for arm in ['dvd','heap','final','check']:
        for f in sorted((R/arm).glob('*/summary.json')):
            name=f.parent.name
            if name.startswith('gs'):continue
            runs[arm+'/'+name]=memory7.budget(arm,name)
    prior=old['runs']['dvd/turns'];dvd=runs['dvd/turns']
    assert dvd['runtimeCharge']<=4499327 and len({runs[a+'/texture']['work']for a in ['dvd','final']})==1
    save(R/'memory.json',dict(runs=runs,control=prior,census=summary(R/'heap/turns')))
    lines=['# EE ownership and overhead','','Static and linked quantities are from the actual executable and linker map. Private BSS excludes the two shared renderer objects. Heap growth is the entire high-water above renderer initialization including free arena bytes. Retain the full engine reservation.']
    lines+=table('Seven reversals, minimal builds','Owner Stage7 Stage8 Change')
    for key,v in prior['scope'].items():
        x=dvd['scope'][key];row(lines,key,v,x,x-v)
    for k in ['runtimeCharge','margin','process']:row(lines,k,prior[k],dvd[k],dvd[k]-prior[k])
    lines+=table('Per-executable verification','Run LOAD Heap0 HeapMax Growth Recorder Process StackProbe Simultaneous SimultaneousHeap Log-µs Service Over Work')
    for k,r in runs.items():
        row(lines,k,*[r[f]for f in 'loaded rendererHeap high growth recorder process stackWater simultaneous simultaneousHeap perFrameLogUs service over work'.split()])
    lines+=table('Allocator census on the long route','Phase Live Free Arena Entries Box-storage Unused-vector-bytes Packet-storage')
    h=summary(R/'heap/turns')
    for k in memory7.PHASES:row(lines,k,*[h[k][c] for c in ('live','free','arena','entries','boxes','spare','packets')])
    lines+=['','Process is the sum of LOAD, heap peak and the 131,072 B main stack. The stack probe covers 112 KiB. Simultaneous requires installation, pending read, grid construction and submitted geometry in the same update. The 51 slots cost 864,960 B. The 20,480 B staging area is inside the drive and is never sampled. All three arrays for 192 grids are reserved up front. Grid capacity and packet allocations are inside the heap charge. The box and packet census is a separate run. Storage in that table is already included in live bytes.','',
    'The single position bank and STQ stream stay borrowed until drain and GS alignment. A 160 B row expansion is local to the stack and is never submitted. A larger bag reduces the number of descriptors, changes renderer allocations and leaves the maximum VU package unchanged. The two loggers reserve 11 MiB each in separate guests. Validation adds work and witness output. Only timed runs feed the service table. Texture replays share a fixed input step for the recorder comparison. Disc boot runs manual control separately.','',
    'VRAM allowances are 1,605,632 B for two 448² RGBA targets, 802,816 B for depth and 16,384 B for texture before page rounding. No added IOP module or page cache. Internal ROM, driver heap and device scratch use were not measured. The whole-EE number excludes OS memory.']
    write('MEMORY.md',lines)
if __name__=='__main__':
    for op in sys.argv[1:]:dict(screen=screen,timing=timing,memory=memory)[op]()
