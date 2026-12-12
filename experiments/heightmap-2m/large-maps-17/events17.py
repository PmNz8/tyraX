"""Follow every large *natural* colour transition into the static GS readback.

Only the capture predicate changes in the two regional controls. Reuse one
optical pair for identical repeat routes, checking each timed witness. The
artificial cap switch at 280 is a separate stress test with variable dt.
"""
from pathlib import Path
import sys
import numpy as np
from collections import defaultdict, Counter
from focus17 import (RESULTS, WORK, BASE, HERE, ARMS, q, read, frames, save,
                     build, sha, metadata, read_json, parameters, replay,
                     run17, ready, verify_source, reentry17, anchor, visible, Y)
from stability17 import selected, evaluate
from settling17 import Recovery, CANDIDATES
from rollup16 import series


def rebuild(rows,steps):
    sim=replay()
    history=Recovery(*CANDIDATES['brief'])
    raw={}
    for r in rows[:max(steps)+1]:
        k=r['k']
        if r['pressure'] or k in steps:
            q.rebuild(sim,r,None)
        mask=selected(sim.draw if r['pressure'] else None,r)
        t=history.step(r,mask)
        if k in steps:
            raw[k]=(t,sim.draw.copy(),mask)
    return raw


def select(prior):
    base=prior/'results'
    motion=read_json(base/'tables/motion17.json')
    tasks=defaultdict(list)
    for case in motion['cases']:
        if not case['statistics']['all'].get('over8'):
            continue
        arm,label=case['arm'],case['label']
        file=base/arm/label
        route=int(read_json(file/'run.json')['config'].split()[0])
        vals=np.load(base/'motion17'/arm/(label+'.npz'),allow_pickle=False)['samples']
        rows=read(file)[2]
        large=vals[vals['luma']>8]
        ticks=sorted(int(k) for k in set(large['k']) if rows[k-1]['cap']==rows[k]['cap']==7168)
        if not ticks:continue
        picked=rebuild(rows,{i for k in ticks for i in (k-1,k)})
        marks=[]
        for k in ticks:
            count=len(marks)
            result=evaluate(replay(),picked[k-1],picked[k],marks)
            assert result and len(marks)-count==np.count_nonzero(large['k']==k)
            assert np.array_equal(result['luma'].astype('<f4'),vals['luma'][vals['k']==k])
        name=label.split('-q')[0]+'-events_10_1_0_1001'
        tasks[name].append(dict(arm=arm,label=label,route=route,marks=marks))
        print('Replay',label,len(marks),ticks,flush=True)
    total=sum(len(test['marks']) for tests in tasks.values() for test in tests)
    assert total==motion['nominal']['all']['over8'] and total
    save(RESULTS/'tables/events17-sites.json',dict(tasks=tasks,samples=total))
    return tasks


def spans(tests):
    assert len({c['route'] for c in tests})==1
    # Keep neighbouring times on both sides, including the preceding
    # state used for checking the readback pair. Avoid reordering the stream.
    return sorted({i for c in tests for m in c['marks'] for i in range(max(0,m['k']-10),m['k']+10)})


def predicate(tasks):
    clauses=[]
    for _,tests in sorted(tasks.items()):
        indices=spans(tests)
        segments=[]
        for i in indices:
            if not segments or i>segments[-1][1]+1:segments.append([i,i])
            else:segments[-1][1]=i
        ranges='||'.join(f'(k>={lo}&&k<={hi})' for lo,hi in segments)
        route=tests[0]['route']
        clauses.append(f'(route=={route}&&({ranges}))')
    return '('+'||'.join(clauses)+')'


def prepare(prior):
    manifest=read_json(HERE/'results/release.json')
    assert WORK.resolve()!=prior.resolve() and WORK.name=='focus17'
    metadata()
    assert sha(WORK/'candidate.iso')==manifest['discs']['candidate']['sha256']
    assert sha(BASE/'candidate.iso')==manifest['base']['disc']['sha256']
    tasks=select(prior)
    gate=predicate(tasks)
    reentry17.EVENT_GATE=gate
    checks={}
    for original,side,_ in ARMS:
        arm='E'+side
        if not (WORK/'builds'/arm/'build.json').is_file():
            args=list(parameters(original))
            args[0]=arm
            build(*args,window='2')
        checks[arm]=verify_source(arm,original,None,None,manifest,gate)
        print('Verified',arm,checks[arm]['restoredSource'],flush=True)
    save(RESULTS/'tables/events17-source.json',dict(checks=checks,gate=gate))


def acquire(tasks):
    for name in sorted(tasks):
        for _,side,disc in ARMS:
            arm='E'+side
            if not ready(arm,name):
                run17.job(disc,arm,name)
            assert ready(arm,name)


def grab(name,tests):
    streams={}
    for _,side,_ in ARMS:
        arm='E'+side
        file=RESULTS/arm/name
        config=read_json(file/'run.json')['config'].split()
        assert int(config[0])==tests[0]['route'] and config[7]=='0' and config[-1]=='1001'
        rows=read(file)[2]
        pics=frames(arm,name)
        ids=[i for i in spans(tests) if i<len(rows)]
        assert len(pics)==len(ids)
        streams[side]=rows,dict(zip(ids,pics))
    return streams


def aligned(rows,pics,origin,k):
    for tick in sorted(pics,key=lambda i:(abs(i-k),i)):
        shift=tick-k
        if tick-1 not in pics or tick<2:continue
        # Both pictures and the preceding geometry must match the timed
        # run's camera, motion and cut, without needing the rider or towns.
        if all(not ((rows[j+shift]['screen']|origin[j]['screen'])&1)
               and anchor('NE',rows[j+shift],origin[j]) for j in (k-2,k-1,k)):
            return tick


def luma(pic,u,v,side):
    r=side//2
    return float((pic[v-r:v+r+1,u-r:u+r+1,:3]@Y).mean())


def contrast(streams,source,test,mark):
    k=mark['k']
    row=dict(arm=test['arm'],label=test['label'],k=k,x=mark['x'],z=mark['z'],
             distance=mark['distance'],before=mark['step'][0],after=mark['step'][1],
             mesh=mark['delta'],vertical=mark['vertical'])
    tick={}
    for arm,(rows,pics) in streams.items():
        tick[arm]=aligned(rows,pics,source,k)
        row[arm+'Tick']=tick[arm]
    if None in tick.values():
        return dict(**row,status='cut')
    rows=streams['C17'][0]
    t=tick['C17']
    positions=[visible(replay(),rows[i],mark['x'],mark['z']) for i in (t-1,t)]
    if None in positions:
        return dict(**row,status='occlusionOrMargin')
    for index,p in enumerate(positions):
        row.update({name+str(index):p[name] for name in ('col','row','depth','margin')})
    row['status']='paired'
    for arm,(_,pics) in streams.items():
        for size in (1,3,5):
            values=[luma(pics[tick[arm]-1+i],p['col'],p['row'],size) for i,p in enumerate(positions)]
            key=arm+'_'+str(size)
            row[key+'Before'],row[key+'After']=values
            row[key+'Delta']=abs(values[1]-values[0])
    return row


def measure(prior,tasks):
    out=[]
    for name,tests in sorted(tasks.items()):
        streams=grab(name,tests)
        records=[]
        for test in tests:
            source=read(prior/'results'/test['arm']/test['label'])[2]
            for m in test['marks']:
                row=contrast(streams,source,test,m)
                records.append(row)
        ticks={r['C17Tick'] for r in records if r['C17Tick'] is not None}
        if ticks:
            # Require both the geometric cut and its history-dependent colour change.
            history=rebuild(streams['C17'][0],{i for t in ticks for i in (t-1,t)})
            for r in records:
                t=r['C17Tick']
                if t is None:continue
                points=[]
                evaluate(replay(),history[t-1],history[t],points)
                r['sameTransition']=any(abs(p['x']-r['x'])<1e-5 and abs(p['z']-r['z'])<1e-5
                              and abs(p['delta']-r['mesh'])<1e-5 for p in points)
                if r['status']=='paired' and not r['sameTransition']:
                    r['status']='colourHistory'
        print(name,len(records),Counter(r['status'] for r in records),flush=True)
        out.extend(records)
    selectedRows=[r for r in out if r['status']=='paired']
    # Numerical duplicate controls stay in the table. Include a second
    # summary for unique, independently captured locations and times.
    unique={(r['label'].split('-q')[0],r['C17Tick'],r['x'],r['z']):r for r in selectedRows}
    report=dict(total=len(out),counts=dict(Counter(r['status'] for r in out)),unique=len(unique))
    for group,records in [('retainingRepeats',selectedRows),('distinct',list(unique.values()))]:
        report[group]={}
        for arm in ('C16b','C17'):
            for size in (1,3,5):
                key=arm+'_'+str(size)
                delta=[r[key+'Delta'] for r in records]
                if delta:
                    report[group][key]=dict(mean=float(np.mean(delta)),peak=max(delta),over8=sum(v>8 for v in delta))
    series(RESULTS/'tables/events17.csv',out)
    save(RESULTS/'tables/events17.json',report)
    print(report,flush=True)


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    for stage in sys.argv[2:] or ['prepare','acquire','measure']:
        if stage=='prepare':
            prepare(root)
            continue
        tasks=read_json(RESULTS/'tables/events17-sites.json')['tasks']
        assert predicate(tasks)==read_json(RESULTS/'tables/events17-source.json')['gate']
        if stage=='acquire':acquire(tasks)
        elif stage=='measure':measure(root,tasks)
        else:raise ValueError(stage)
