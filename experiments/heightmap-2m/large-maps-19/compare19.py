"""One comparison against archived Rush frames. Each run keeps its own visible frames."""
import argparse, csv, gzip, io, zipfile
from collections import defaultdict
from campaign19 import plan, EXTRA
from pathlib import Path
import numpy as np
keys='step panel service interval terrain fauna draw active drawn birds tris lod0 limit missing mask id kind biome ready tap hit total tired started done invalid bytes blocked reason gs heap roofs leaves rocks quads overflow terrainTris clip pages clock px pz py h yaw range dx dz dy energy move speed'.split()
fmt=np.dtype([(k,'<u4' if j<40 else '<f4') for j,k in enumerate(keys)]+[(s,'<u4') for s in 'evicted waiting focusLod age'.split()])

MS=294912.
PERIOD=1001/60
NONE=0xffffffff
TREE=np.dtype({'names':['trees'],'formats':['<u2'],'offsets':[28],'itemsize':92})
def read(case):
    a=np.fromfile(case/'H19.bin',dtype=fmt).view(np.recarray)
    assert len(a) and np.array_equal(a.step,np.arange(len(a)))
    return a
def csvfile(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def current(a):
    reads=a.started!=NONE
    lost=np.maximum(0,np.rint(a.interval/MS/PERIOD)-1)*(a.step!=0)
    return dict(step=a.step,ms=a.service/MS,loss=lost,reads=reads,installed=a.done!=NONE,
        size=a.bytes*reads,evicted=a.evicted!=NONE,blocked=a.blocked,heap=a.heap,gs=a.gs,
        buildings=a.roofs,terrain=a.terrainTris,fauna=(a.fauna+a.draw)/MS,models=a.drawn,faces=a.tris,
        limited=a.limit,invalid=a.invalid,overflows=a.overflow)

def rush(x):
    # Stage 17 cost17.KEYS retained by score18. Times are already in ms.
    return dict(zip('step ms loss reads installed size evicted blocked heap gs buildings terrain'.split(),
                    x[:,[0,13,3,4,5,6,7,11,38,39,42,36]].T,strict=True))

def metrics(label,side,d):
    t=d['ms']
    def r(n):return round(float(n),5)
    def total(k):return int(d[k].sum()) if k in d else ''
    def peak(k):return int(d[k].max()) if k in d else ''
    def avg(k):return r(d[k].mean()) if k in d else ''
    return dict(sample=label,version=side,n=len(t),mean_ms=avg('ms'),p95_ms=r(np.percentile(t,95)),
        p99_ms=r(np.percentile(t,99)),max_ms=r(t.max()),over10=int((t>10).sum()),late=int((t>PERIOD).sum()),
        lost=total('loss'),reads=total('reads'),read_bytes=total('size'),installs=total('installed'),
        evictions=total('evicted'),blocked=total('blocked'),invalid=total('invalid'),heap_B=peak('heap'),gs_B=peak('gs'),
        fauna_ms=avg('fauna'),fauna_p99_ms=r(np.percentile(d['fauna'],99)) if 'fauna' in d else '',
        mean_drawn=avg('models'),max_drawn=peak('models'),max_faces=peak('faces'),
        limited=total('limited'),flora_overflow=total('overflows'))

def compare(area,old,out):
    base=area/'runs'
    out.mkdir(exist_ok=True,parents=True)
    table=[];parts=defaultdict(list);evidence={};game=[]
    with zipfile.ZipFile(old/'surowe/pomiary18.zip')as f:
        for name,arm,label in plan():
            case=base/'Talon'/name
            path='results/'+arm+'/'+label+'/'
            config=(case/'H6.cfg').read_text().split()
            assert config==f.read(path+'H6.cfg').decode().split() and int(config[-1])==0
            preroll=int(config[4])
            group='terrain' if config[7]=='0' else 'full'
            x=np.load(io.BytesIO(f.read(f'results/tables/steps/{arm}/{label}.npz')))['data']
            oldTrees=np.frombuffer(gzip.decompress(f.read(path+'H18.bin.gz')),TREE)['trees']
            a=read(case)
            evidence[name]=a
            oldSide=('Rush',rush(x),x[:,1]==2,oldTrees)
            newSide=('Talon',current(a),(a.step>=preroll)&(a.panel==0),np.fromfile(case/'H18.bin',TREE)['trees'])
            for side,d,v,trees in (oldSide,newSide):
                assert len(trees)==len(v)
                evidence[name+'-trees-'+side]=trees
                cuts={name:v,group:v,group+'-all':np.ones_like(v)}
                if group=='full':
                    cuts['loading-or-preroll']=~v
                    both=(d['buildings']>0)&(trees>=50)&v
                    cuts.update(mixed=both,heavy=both&(d['terrain']>=6400))
                    if side=='Talon':
                        cuts['heavy-with-fauna']=cuts['heavy']&(a.drawn>0)
                    if arm=='canopy18':cuts['canopy']=v
                for title,take in cuts.items():
                    if take.any():parts[title,side].append({k:b[take] for k,b in d.items()})
            # Independent spot checks after the facing correction. Do not double count them.
            corrected=base/'Forward'/name
            if (corrected/'H19.bin').is_file():
                assert (corrected/'H6.cfg').read_text().split()==config
                b=read(corrected)
                evidence['forward-'+name]=b
                parts[name,'Facing'].append(current(b[(b.panel==0)&(b.step>=preroll)]))
    for (name,side),lst in parts.items():
        d={k:np.concatenate([s[k] for s in lst]) for k in lst[0]}
        table.append(metrics(name,side,d))
    for name in EXTRA:
        path=base/'Talon'/name
        if name=='eviction' and not (path/'H19.bin').exists():
            path=base/'Evict'/name
        a=read(path)
        evidence[name]=a
        b=a[a.panel==0]
        table.append(metrics(name,'Gameplay',current(b)))
        for j in np.flatnonzero(b.tap|b.hit):
            p=b[j]
            game.append(dict(case=name,step=int(p.step),tap=int(p.tap),target=int(p.id),hit=int(p.hit),
                species=['hare','boar','gull','raven'][p.kind] if p.id else '',
                metres=round(float(p.range),3) if p.id else '',before=round(float(b[max(0,j-1)].energy),3),
                after=round(float(p.energy),3),caught=int(p.total),active_ticks=int(p.clock),
                remaining_ticks=int(p.waiting)))
    csvfile(out/'comparison.csv',table)
    csvfile(out/'hunts.csv',game)
    np.savez_compressed(out/'steps19.npz',**evidence)
    for row in table:
        if row['sample'] in ('full','terrain','canopy','mixed','heavy','heavy-with-fauna','full-all') or row['version']=='Facing':
            print(*(row[k] for k in list(row)[:15]))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('area','rush','output'):p.add_argument(arg,type=Path)
    a=p.parse_args()
    compare(a.area,a.rush,a.output)
