"""Reduce paired per-frame timings without combining stage percentiles."""
from reduce3 import *
def batches(out):
    data=read(out/'timings.json.gz')
    assert data['conditions']['code']==sourceid()
    groups={};book={}
    expected={}
    for run in data['runs']:
        q=dict(zip(run['columns'],np.array(run['rows'],'f8').T))
        # The timed path bypasses the audit-only labels. Derive them from measured stores.
        q['worked']=(q['blendVertices']!=0).astype('f8')
        q['oldWrites']=q['blendVertices']-q['newWrites']
        assert np.all(q['oldWrites']>=0) and np.array_equal(q['blendVertices']*4,q['surfaceBytes'])
        if run['arm'] in ARMS:
            pair=(run['arm'],run['rt'])
            if pair not in expected:expected[pair]=pull(out,*pair)['trace']
            for k in ('worked','oldWrites','blendVertices','scheduled','triangles','packBytes','newWrites','edgeWrites','parentWrites'):
                assert np.array_equal(q[k],expected[pair][k]),(pair,k)
        group=(run['arm'],run['part'])
        groups.setdefault(group,[]).append((run['rep'],run['rt'],q))
    table=[];components=[];breakdown=[];outliers=[]
    def fmt(line):return ['–']*5 if line is None else [f'{v:.5f}'for v in line[2:7]]
    for (a,part),traces in groups.items():
        assert sorted((j,r)for j,r,_ in traces)==[(j,r) for j in range(3)for r in sorted(P['timing']['routes'])]
        info={};name=a+('-profile' if part else '')
        for scope in ['all',*P['timing']['routes']]:
            group=[(i,r,q)for i,r,q in traces if scope=='all' or scope==r]
            fields=group[0][2]
            history={k:np.concatenate([q[k]for _,_,q in group]) for k in fields}
            assert all(np.isfinite(v).all() for v in history.values())
            times={k:seq(x*1e-6) for k,x in history.items() if k.endswith('Ns')}
            spans={}
            for key,mask in [('every',np.ones(len(history['hostNs']),bool)),('scheduled',history['scheduled']==1),
                       ('skipped',history['scheduled']==0),('worked',history['worked']==1),('idle',history['worked']==0)]:
                spans[key]={k:seq(x[mask]*1e-6)for k,x in history.items() if k.endswith('Ns')}
            pairs={k:seq(np.concatenate([q[k][1:]+q[k][:-1] for _,_,q in group])*1e-6)for k in history if k.endswith('Ns')}
            runs=[seq(np.concatenate([q['hostNs']for j,r,q in group if j==i])*1e-6)for i in range(3)]
            peaks={k:max((float(q[k].max())*1e-6,r,int(q[k].argmax()),i) for i,r,q in group) for k in times}
            info[scope]=dict(stages=times,pairs=pairs,spans=spans,runs=runs,peaks=peaks)
            if part:
                if scope=='all':
                    full=history['packNs'];clip=history['clipNs']
                    # Signed differences preserve noise. The count-only second pass sees warmer grids.
                    info[scope]['packingDelta']=seq((full-clip)*1e-6)
                    breakdown.append([a,*[f'{times[k+"Ns"][2]:.5f}' for k in ['fresh','phase','edge','inherited','bound','pack','clip']],
                                      f'{(full-clip).mean()*1e-6:.5f}'])
            else:
                mx=peaks['hostNs'];outliers.append([a,scope,mx[1],mx[2],mx[3]+1,f'{mx[0]:.5f}',*[f'{x[2]:.5f}' for x in runs]])
                if scope=='all':
                    for kind in ('every','scheduled','skipped','worked','idle'):
                        m=spans[kind]['hostNs']
                        table.append([a,kind,m[0] if m else 0,*fmt(m)])
                    table.append([a,'2 ticks',pairs['hostNs'][0],*fmt(pairs['hostNs'])])
                    for k,v in times.items():components.append([a,k[:-2],*fmt(v)])
        book[name]=info
    dump(out/'latency.json.gz',dict(timing=sha(out/'timings.json.gz'),data=book))
    save(out/'TIMING.md',['# Host timing in milliseconds','','One warm pass and three sequential measured repetitions. Rotating order. Identical turn, ridge and descent poses. Every row is computed from its actual sample population. Overlapping pairs stay inside each run and route. No stage percentile is added to another. Blank measurements have zero matching frames. See [the complete distributions](latency.json.gz) and [input samples](timings.json.gz).','',
        'The raw timed records retain two zero placeholders from the disabled auditor, worked and oldWrites. The reducer derives activity from nonzero blendVertices and retained writes from total minus new. It checks these fields and seven other work counters against the corresponding dense traces on every timed tick of the six arms.','',
        *tables('## Full path','Arm Population N Mean Median P95 P99 Max'.split(),table),
        *tables('## Main intervals','Arm Interval Mean Median P95 P99 Max'.split(),components),
        *tables('## Host outliers and repeat means','Arm Scope Route Frame Run Peak R1 R2 R3'.split(),outliers),
        *tables('## Separate instrumented attribution','Arm New Phase Edge Parent Bounds Pack Count Difference'.split(),breakdown),
        'Attribution is an auxiliary paired experiment. The four exclusive visit buckets are fresh, retained phase change, remaining edge change and remaining inherited change. Each includes its own visit overhead. Bounds are a subset of new grids. The second pack on the same hot surfaces counts visible faces without expansion and record stores. Difference is signed full pack minus this count-only pass. It can include cache effects. It is not a prediction of endpoint hardware cost.',''])
    for a in ARMS:
        b=book[a]['all']
        print(a,*fmt(b['stages']['hostNs']),'range',[round(k[2],4)for k in b['runs']])
if __name__=='__main__':batches(Path(sys.argv[1]))
