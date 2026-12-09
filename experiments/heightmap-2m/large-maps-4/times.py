"""Independent reductions of native and host time sources. All measured windows have their own endpoints."""
from summarize import table,save,read,sha,HOME,code,dist,dump,GROUP,Path,sys
from collect import ARMS,COST,load,KIT
import numpy as np
def fmt(x):return f'{x:.4f}'
def stats(x):return [x['n'],*[fmt(x[k]) for k in ('mean','median','p95','p99','max','sd','lo')]]
def times(out):
    data=read(out/'host.json.gz');assert data['code']==code()
    timing={};rows=[];phases=[]
    for arm in GROUP:
        for label in ('main','turn','ridge','descent','turn3000','walk4500','relief'):
            parts=[];names=data['names']
            for rep in range(3):
                selected=[np.asarray(z['values']) for z in data['samples']if z['arm']==arm and z['rep']==rep and
                        (z['label'] in ('turn','ridge','descent') if label=='main' else label==z['label'])]
                parts.append(np.concatenate(selected,axis=0))
            a=np.concatenate(parts,axis=0)
            measures={k:dist(a[:,i]/(1e6 if k.endswith('Ns') else 1))for i,k in enumerate(names)}
            per=[float(p[:,0].mean()/1e6)for p in parts]
            timing[arm+'-'+label]=dict(costs=measures,meanMs=per)
            rows.append([arm,label,*stats(measures['wallNs']),' / '.join(map(fmt,per))])
            phases.append([arm,label,*[fmt(measures[k]['mean'])for k in ('selectNs','ioNs','decisionNs','bakeNs','packNs')],
                    *[round(measures[k]['mean'],1)for k in ('triangles','blendVertices','discarded','counts','countCells')]])
    dump(out/'hostStats.json.gz',dict(timing=timing,source=sha(out/'host.json.gz'),driver=sha(HOME/'times.py')))
    save(out/'HOST.md',['# Host timing','','Windows performance counter, milliseconds. One complete warm-up then three sequential repeats, rotating the order of the variants. Main pools turn, ridge and descent at 7168 by tick. The wall brackets enclose one actual Python and C++ update including the media model, admission, any budget handling and in-memory records. Observer, CRC comparison and serialization are outside. Every output bank reproduced its qualification CRC. No simultaneous PCSX2 or other study benchmarks.','',
        *table('Arm Case N Mean Median P95 P99 Max SD Min Repeat-means',rows),
        '## Mean components and actual work','','Times in ms. Bake and pack are measured inside the native bridge. The rest of the outer interval includes language binding, address resolution and admission. Component and total percentiles are never added. Discard counts abandoned triangles per tick.','',
        *table('Arm Case Select Media Publish Bake Pack Sent Writes Discard Dry-counts Dry-cells',phases)])
    ee=load(out/'ee/measure.json.gz')
    cases=list(dict.fromkeys(r['name']for r in ee['rows']))
    lines=[];parts=[];render=[];audit=[];hot=[];precision=[]
    for arm in ARMS:
        tests=[r for r in ee['checks']if r['arm']==arm]
        precision.append([arm,len(tests),sum(r['vertices']for r in tests),sum(r['records']for r in tests),
            *[f"{max(r[k]for r in tests):.9f}"for k in ('grid','y','lo','hi','under')],sum(r['gridOver']for r in tests)])
        for label in ['all','nonboot',*cases]:
            subset=[t for t in ee['rows']if t['arm']==arm and t['pass']>=2 and
                (label=='all' or (label=='nonboot' and t['name']!='boot') or label==t['name'])]
            def mean(k):return sum(r[k]for r in subset)/len(subset)
            def ms(k):return fmt(mean(k)/294912)
            for k in COST+['dry']:
                summary=dist([r[k]/294912 for r in subset])
                lines.append([arm,label,k,*stats(summary)])
            parts.append([arm,label,len(subset),*[ms(k)for k in ('choose','publish','bake','pack','cpu','dry','copy','send','drain','finish','service','end','present','whole')]])
            render.append([arm,label,*[round(mean(k),1)for k in ('tests','active','moving','new','writes','planes','cells','tri','seams','discarded','counts','countCells','packets','qwords','waits')]])
            if label in ('all','nonboot'):
                for rep in (2,3,4):
                    grp=[t for t in subset if t['pass']==rep]
                    hot.append([arm,label,rep,len(grp),*[fmt(np.mean([r[k]for r in grp])/294912)for k in ('cpu','service','whole')]])
        for t in [r for r in ee['rows']if r['arm']==arm and r['pass']==2]:
            audit.append([arm,t['name'],t['frame'],t['crc'],t['ready'],t['active'],t['new'],t['moving'],t['writes'],t['tri'],
                t['seams'],t['packets'],t['qwords'],t['attempts'],t['counts']])
    save(out/'EE.md',['# Native guest on PCSX2','','These are modeled COP0 Count intervals divided by 294912. They are **not hardware measurements**. Each workload is represented by 2 or 3 adjacent frames, three measured passes and an independent warm-up. All means pool displayed samples. Nonboot excludes the two initial ticks. The seed tick never enters the time sample. B1Q and B1S hold B1 decisions, phase work, ancestry and FP64 bounds fixed. B1S exceeds tolerance and is diagnostic only.','',
        '## Accuracy against host','','Maximum absolute errors in metres. Lo and Hi refer to conservative culling envelopes, Under to the displayed contact. XZ, order, choices, phases and triangle counts agree. Over is the number of grid heights beyond 0.0001 m.','',
        *table('Variant Steps Grid-Y Records Grid Stream Lo Hi Under Over',precision),
        '## Means in modeled milliseconds','','Service is a direct interval from the beginning of native selection through a finished 3D pass. Dry is an independent final-cut count after the measured frame and verification, with no writes to the stream. End includes presentation. Whole includes begin, service and end. Wait calls inside Send are nested.','',
        *table('Arm Case N Select Publish Bake Pack CPU Dry Copy Send Drain GS Service End Present Whole',parts),
        '## Repeats','',*table('Arm Case Rep N CPU Service Whole',hot),
        '## Corresponding work per step','','Packets and command qwords are measured at the two queue entry points during submission. Qwords exclude referenced arrays and include headers. Wait is the number of intercepted waitFor calls.','',
        *table('Arm Case Tests Active Moving New Writes Planes Cells Tri Seams Discard Dry-runs Dry-cells Packets Qwords Wait',render),
        '## First measured pass','','The other two passes use the same stream checksums. See H4.bin, measure.json.gz and replay.json.gz for the entire evidence.','',
        *table('Arm Case Tick CRC32 Pages Active New Moving Writes Tri Seams Packets Qwords Attempts Dry',audit)])
    save(out/'EE_DISTRIBUTIONS.md',['# PCSX2 interval distributions','','Modeled milliseconds. Each distribution is computed directly from the indicated samples using linear interpolation and population standard deviation. Very short tails do not establish production P99. InsideWait is already contained in Send. The diagnostic Dry sample runs outside Whole.','',*table('Arm Case Interval N Mean Median P95 P99 Max SD Min',lines)])
if __name__=='__main__':times(Path(sys.argv[1]))
