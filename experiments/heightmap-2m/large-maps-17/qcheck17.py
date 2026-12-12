"""Independent PLAY-Q DVD, PAD, presentation and memory checks."""
import argparse
import csv
import re
from pathlib import Path
import cadence17
import ledger17
import matrix17
import padcheck17
import run17
import seal17
import shots17
from playq17 import (ARM, WORK, BASE, NORMAL, HERE, OUT, RESULTS, build, parameters, read_json, save, sha)

MS=294912.
EXTRA='minX17'
ORDER=('play17-1','play17-2')


def profile(folder,arm):
    assert folder==WORK and arm==ARM
    boot=read_json(RESULTS/ARM/'disc/run.json')
    spec=read_json(HERE/'results/playq17.json')
    assert read_json(OUT/'playq17.json')==spec
    assert boot['disc']==spec['disc']['sha256']
    assert boot['elf']==spec['play']['elf']['sha256']
    assert boot['profile']==read_json(HERE/'results/drive17.json')['data']['dNew17']['profile']
    assert not boot['hostfs'] and not boot['pine'] and '-elf' not in boot['flags']
    assert '0'==boot['speed']['EECycleRate']==boot['speed']['EECycleSkip']
    assert boot['speed']['fastCDVD']=='false'
    return boot


def labels():return [(a,l) for _,a,l in matrix17.plan(('memory','optical')) if a in (ARM,EXTRA)]


def acquire_memory():
    profile(WORK,ARM)
    if not (WORK/'builds'/EXTRA/'build.json').exists():build(*parameters(EXTRA))
    assert seal17.program(EXTRA)==read_json(HERE/'results/release.json')['programs'][EXTRA]
    jobs=labels()
    for i,(a,l) in enumerate(jobs):
        if matrix17.ready(a,l):continue
        if (WORK/'hold17').exists():raise SystemExit('Paused before '+l)
        print(f'{i+1}/{len(jobs)}',a,l,flush=True)
        run17.job('candidate',a,l)
        assert matrix17.ready(a,l)


def pulses(log,controlled=True):
    raw=log.read_text(errors='replace')
    assert 'H6 FAIL' not in raw and 'H17 lost-post' not in raw
    reveal=re.findall(r'H9 reveal frame=(\d+) elapsed=(\d+) heap=(\d+)',raw)
    assert len(reveal)==1,reveal
    k0,revealed,heap=map(int,reveal[0])
    rows=[{k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)} for line in raw.splitlines() if 'H17 pulse k=' in line]
    keys='k n peak at service late lost post where read install invalid cancel stale heap depth'.split()
    assert rows and all(list(row)==keys for row in rows)
    last=k0
    for v in rows:
        k=v['k']
        assert k==last-last%100+100 and v['n']==k-last
        assert last<v['at']<=k and last<=v['where']<k
        assert v['heap']>=heap and 0<v['depth']<=32
        assert (v['lost']>0)==(v['peak']>=7380172)
        assert (v['late']>0)==(v['service']>4920115)
        last=k
    pads=[int(i) for i in re.findall(r'H15 pad k=(\d+) ',raw)]
    assert pads==list(range(0,pads[-1]+1,20))
    # A controller can close just as the last line is pending. Count only
    # spans certified by a complete guest summary and disclose the tail.
    if controlled:assert 0<=pads[-1]-last<=100
    def top(name,k):
        r=max(rows,key=lambda a:a[name])
        return dict(k=r[k],ticks=r[name],ms=round(r[name]/MS,6))
    report=dict(log=sha(log),pauses=raw.count('(VMManager) Pausing...'),
        reveal=k0,entryToRevealMs=round(revealed/MS,6),revealHeap=heap,
        first=k0+1,last=last,tailToLastPad=pads[-1]-last,
        interval=top('peak','at'),maxServiceMs=round(max(v['service'] for v in rows)/MS,6),
        post=top('post','where'),maxDepth=max(v['depth'] for v in rows),maxHeap=max(v['heap'] for v in rows),
        spans=len(rows),incidents=[r for r in rows if r['lost'] or r['late'] or r['invalid']],
        **{n:sum(r[n] for r in rows) for n in ('n','late','lost','read','install','invalid','cancel','stale')})
    assert report['n']==last-k0
    return rows,report


def observe(name,job,realtime=False):
    if name=='long':
        path=RESULTS/'controller16.json'
        log=RESULTS/'native/emulog.txt'
    elif name=='F8':
        path=RESULTS/'valley-pad.json'
        log=RESULTS/'tour17/emulog.txt'
    else:
        path=RESULTS/'cadence17'/name/'controller.json'
        log=path.with_name('emulog.txt')
    rows,d=pulses(log)
    if name=='long':
        pad=padcheck17.analyse(path,log)
    else:
        a=cadence17.window(path,log,log.with_name('profile.txt'),job,name=='F8')
        pad=a['pad']
        # Deferred console writes make host windows around individual
        # records unreliable. Keep only the end-to-end clock observation.
        d['paced']={k:a[k] for k in ('usesF8','starts','ends','hostSeconds','guestStepsPerHostSecond')}
    assert all(pad[k]==job[k] for k in ('disc','elf','profile','application'))
    assert Path(read_json(path)['command'][-1])==WORK/'candidate.iso'
    assert pad['hostLimited']==(name!='long' or realtime)
    d['pad']=pad
    d['axes']=padcheck17.all_axes(path)
    return rows,d


def incomplete(folder):
    job=profile(WORK,ARM)
    root=folder/'results'
    log=root/'native/emulog.txt'
    path=root/'controller16.json'
    pad=padcheck17.analyse(path,log,complete=False)
    assert all(pad[k]==job[k] for k in ('disc','elf','profile','application'))
    assert sha(log)==sha(folder/'pad-standalone/emulog.txt')
    spans,summary=pulses(log)
    frames=shots17.audit(root)
    rows=read_json(path)
    held=[e[:3] for e in rows['allEdges'] if e[1]=='S']
    result=dict(complete=False,pulses=summary,axes=padcheck17.all_axes(path),pad=pad,images=frames,
                keyS=held,last=rows['samples'][-1]['k'],until=spans[-1]['k'])
    save(root/'incomplete17.json',result)
    return result


def flight(receipt,valid):
    # confirm16 adds fastSamples only for its own minC arm. Recount
    # actual movement on play17 from the same valid, post-panel rows.
    moving=[s for s in valid if s['moved']>0]
    counters=dict(flySamples=sum(s['fly']!=0 for s in moving),
        walkSamples=sum(not s['fly'] for s in moving),
        returnSamples=sum(s['phase']=='return' for s in moving),
        fastSamples=sum(s['fast']!=0 for s in moving),
        maxX=max(s['pos'][0] for s in moving),minZ=min(s['pos'][1] for s in moving))
    for k,v in counters.items():
        if k!='fastSamples' or k in receipt:assert v==receipt[k],(k,v,receipt[k])
    assert counters['fastSamples']>0 and receipt['padSamples']==len(valid)
    return {k:receipt[k] for k in ('clips','poses','propPeak','pagePeak','pageLBA')} | counters


def paced_long():
    boot=profile(WORK,ARM)
    rows,summary=observe('long',boot,True)
    p=WORK/'pad-standalone'
    ini=(p/'data/PCSX2/inis/PCSX2.ini').read_text(encoding='utf-8-sig').splitlines()
    for setting in ('EnablePINE = false','HostFs = false','EECycleRate = 0','EECycleSkip = 0',
                    'fastCDVD = false','NominalScalar = 1','FramerateNTSC = 59.94'):
        assert setting in ini,setting
    raw=(p/'emulog.txt').read_text(errors='replace')
    assert summary['log']==sha(p/'emulog.txt')
    times={int(k):float(t.replace(',','.')) for t,k in
           re.findall(r'^\[\s*([0-9.,]+)\].*?H15 pad k=(\d+) ',raw,re.M)}
    sample=read_json(RESULTS/'controller16.json')['samples']
    valid=[s for s in sample if s['ok'] and not s['panel']]
    start,end=valid[0]['k'],valid[-1]['k']
    seconds=times[end]-times[start]
    assert end>start and seconds>0
    frames=shots17.audit(RESULTS)['native']
    assert not frames['truncated']
    receipt=read_json(RESULTS/'standalone16.json')
    assert receipt['shots']==frames['valid']
    assert receipt['disc']==summary['pad']['disc'] and receipt['pagePeak']==51
    details=flight(receipt,valid)
    path=OUT/'paced-long17.csv'
    with path.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    summary.update(host=dict(start=start,end=end,seconds=seconds,stepsPerSecond=(end-start)/seconds),
        images=frames,csv=sha(path),flight=details)
    save(OUT/'paced-long17.json',summary)
    print('100% PLAY-Q',summary['host'],summary['n'],'lost',summary['lost'],
          'invalid',summary['invalid'],'post',summary['post']['ms'],'axes',summary['axes'])


def measurements(names):
    boot=profile(WORK,ARM)
    data={}
    rows=[]
    for name in names:
        spans,r=observe(name,boot)
        data[name]=r
        rows.extend(dict(run=name,**s) for s in spans)
        print(name,r['n'],'lost',r['lost'],'late',r['late'],'peak',r['interval']['ms'],'post',r['post']['ms'],
              'requests',r['pad']['requested'],'mismatch',r['pad']['mismatch'],'invalid',r['invalid'],flush=True)
    return rows,data


def memory(standalone):
    boot=profile(WORK,ARM)
    spec=read_json(HERE/'results/playq17.json')
    controls=read_json(HERE/'results/qualification17.json')['memory']
    stock=controls['totals']
    rows=[]
    for a,l in labels():
        assert matrix17.ready(a,l)
        run=read_json(RESULTS/a/l/'run.json')
        assert run['elf']==read_json(RESULTS/a/'build.json')['elf']
        assert all(run[n]==boot[n] for n in ('disc','application','bios','speed','gs'))
        rows.append(ledger17.process(a,l))
    ledger17.series(OUT/'qmemory17.csv',rows)
    core=[r for r in rows if r['arm']==ARM]
    extended=[r for r in rows if r['arm']==EXTRA]
    bound=ledger17.bound(core,extended)
    assert bound['loaded']==spec['play']['layout']['loaded']
    assert bound['maxGS']==stock['gs']
    heap=max(v['maxHeap'] for v in standalone.values())
    process=bound['loaded']+ledger17.STACK+max(heap,bound['boundedHeap'])
    symbols=(WORK/'build/play17/symbols.txt').read_text(errors='replace')
    sizes={k:int(n,16) for n,k in re.findall(r'^[0-9a-fA-F]+ +([0-9a-fA-F]+) [bBdD] post17::(\w+)$',symbols,re.M)}
    assert sizes['lines']==8192
    delta=process-stock['eeBaseline']
    return dict(bound=bound,liveHigh=heap,total=process,delta=delta,free=ledger17.NET-process,
        deltaFromStock=process-stock['ee'],remaining=controls['limits']['eeIncrement']-delta,
        symbols=sizes,baseTerrain=stock['baseTerrain'],graphicsAndTerrain=stock['baseTerrain']+delta,
        discGrowth=spec['disc']['bytes']-stock['discBaseline'],gsIncrease=stock['gsGrowth'],
        normal=len(core),extended=len(extended),csv=sha(OUT/'qmemory17.csv'))


def measure():
    rows,summary=measurements(('long','F8',*ORDER))
    suffix='-initial' if len(ORDER)==2 else ''
    frames=shots17.audit(RESULTS)
    assert all(not f['truncated'] for f in frames.values())
    receipt=read_json(RESULTS/'standalone16.json')
    assert all(not receipt[k] for k in ('override','hostfs'))
    assert receipt['disc']==summary['long']['pad']['disc'] and receipt['pagePeak']==51
    path=OUT/('pulse17'+suffix+'.csv')
    with path.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    report=dict(program=sha(HERE/'results/playq17.json'),trips=summary,csv=sha(path),
                counts={k:v['valid'] for k,v in frames.items()},
                memory=memory(summary),rates=dict(ticksPerMs=int(MS),period=4920115),
                method='Ordinary DVDs. Intervals end at flip k and include the previous log flush. '
                       'Service excludes the flip and logging. Post ends after send, sampled from first '
                       'visible flip after reveal through one before the final interval endpoint. '
                       'Peak depth is cumulative as of the preceding flush. See tailToLastPad for unscored steps. '
                       'Recheck the loaded PLAY build on 28 routes. Extended scripts use the sealed minX17.')
    save(OUT/('qcheck17'+suffix+'.json'),report)
    m=report['memory']
    print('EE',m['total'],'headroom',m['remaining'],'GS',m['bound']['maxGS'])


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('tasks',nargs='+',choices=['repeat','memory','measure','interrupted','paced-long'])
    args.add_argument('--extra',action='store_true',help='Retain the first two repeats and add a third independent trip.')
    opt=args.parse_args()
    if opt.extra:ORDER=ORDER+('play17-3',)
    for task in opt.tasks:
        if task=='paced-long':paced_long()
        if task=='interrupted':incomplete(WORK.parent/'nietrafiony1')
        if task=='repeat':cadence17.acquire(ORDER,profile)
        if task=='memory':acquire_memory()
        if task=='measure':measure()
