"""Locate transitions for review in matched GS streams, independent of encoder settings."""
from paths18 import *
import numpy as np
from video18 import EVIDENCE,recording,pairs,FRAMES
import csv
from score18 import csvfile,quant

# Keep 16 x 16 tiles on the sides, plus the sky, distant horizon and upper field.
# There is no assumption that this completely excludes a wing on every pose.
Y,X=np.indices((28,28))
VALID=(X<6)|(X>=22)|(Y<7)
AREA_TILES=int(VALID.sum())
TILES=np.where(VALID)

def examine(file,step,n):
    assert file.stat().st_size==FRAMES*(n+150//step)
    raw=np.memmap(file,dtype='u1',mode='r').reshape(-1,448,448,4)[150//step:]
    # Work in batches with an overlap so every transition is counted once.
    counts=[];averages=[];seconds=[]
    for a in range(0,n,25):
        pix=raw[max(0,a-2):a+25]
        y=((77*pix[:,:,:,0].astype('i')+150*pix[:,:,:,1].astype('i')+29*pix[:,:,:,2].astype('i')+128)>>8).astype('i2')
        y=y.reshape(len(y),28,16,28,16).transpose(0,1,3,2,4)[:,VALID].reshape(len(y),-1,256)
        delta=np.diff(y,axis=0)
        seconds.append(np.abs(np.diff(delta,axis=0)).mean(axis=(1,2)))
        changes=np.abs(delta[1:]if a else delta)
        counts.append((changes>=24).sum(axis=2))
        averages.append(changes.mean(axis=(1,2)))
    counts=np.concatenate(counts)
    averages=np.concatenate(averages)
    seconds=np.concatenate(seconds)
    assert counts.shape==(n-1,AREA_TILES) and len(averages)==n-1 and len(seconds)==n-2
    # At least 64/256 pixels jump by 24+ luma. Both prior and both later
    # transitions must each affect at most 16 pixels in that same tile.
    transient=np.zeros_like(counts,dtype=bool)
    isolated=np.zeros_like(counts)
    neighbors=np.maximum.reduce([counts[:-4],counts[1:-3],counts[3:-1],counts[4:]])
    transient[2:-2]=(counts[2:-2]>=64)&(neighbors<=16)
    isolated[transient]=counts[transient]
    index,j=np.unravel_index(isolated.argmax(),isolated.shape)
    total=counts.sum(axis=1)
    number=transient.sum(axis=1)
    return dict(mean=averages,strong=total,changed=(counts>=64).sum(axis=1),isolated=number),dict(
        step=step,n=n,tiles=AREA_TILES,comparisons=n-1,lookahead=n-5,mean=quant(averages),
        second=quant(seconds),strong=quant(total),fraction=quant(total/(AREA_TILES*256)),
        changedTiles=quant((counts>=64).sum(axis=1)),abruptTiles=quant(number[2:-2]),
        totalAbrupt=int(number.sum()),stepsWithAbrupt=int((number>0).sum()),
        mostTilesK=int(150+step*(number.argmax()+1)) if number.max() else None,
        maxPixelsOneTile=int(isolated.max()),
        strongestTile=[int(150+step*(index+1)),16*int(TILES[1][j]),16*int(TILES[0][j])] if isolated.max() else None,
        strongK=int(150+step*(total.argmax()+1)))

def analyze(dir):
    info=doc(dir/'paired.json')
    assert not (info['mismatches']['view']or info['mismatches']['rider'])
    step=info['step'];n=info['frames']
    with (dir/'poses.csv').open(encoding='utf8',newline='')as f:poses=list(csv.DictReader(f))
    assert len(poses)==n
    data={};metrics={}
    for i,arm in enumerate(('control','treatment')):
        p=recording(info[arm],info['test'])
        assert entry(p)==info['files'][i]
        data[arm],metrics[arm]=examine(p,step,n)
    columns=['tree1','rock1','ground','herbs','peaks','near','mid','far','held','meshV','gif']
    pop={k:np.diff([int(p[k])for p in poses])for k in columns}
    peaks={k:dict(absolute=quant(np.abs(d)),fromK=int(poses[int(np.abs(d).argmax())]['k']),
              signed=int(d[np.abs(d).argmax()]))for k,d in pop.items()}
    table=[]
    for i,pose in enumerate(poses[1:]):
        row=dict(k=int(pose['k']),**{k:int(v[i])for k,v in pop.items()})
        assert row['k']==150+step*(i+1)
        for arm,series in data.items():
            for kind,v in series.items():
                row[arm+'_'+kind]=round(float(v[i]),6)if kind=='mean'else int(v[i])if kind!='isolated'or 2<=i<n-3 else ''
        table.append(row)
    result=dict(info=info['code'],input=entry(dir/'paired.json'),frames=n,step=step,counts=peaks,metrics=metrics)
    csvfile('transitions',table,dir)
    save(dir/'motion.json',result)
    print(info['code'],n,'isolated',*(v['totalAbrupt'] for v in metrics.values()),
          'peak',metrics['treatment']['mostTilesK'],'sprites',peaks['gif']['signed'],flush=True)
    return result

def run(name):
    for a,b,l in pairs(name):
        key=l.split('-')[0]+'-'+str(int(l.split('_')[-1])-1000)
        folder=EVIDENCE/key
        if not (folder/'motion.json').is_file():analyze(folder)

def report():
    table=[]
    for p in sorted(EVIDENCE.glob('*/motion.json')):
        r=doc(p)
        for who,s in r['metrics'].items():
            row=dict(test=r['info'],role=who,step=s['step'],n=s['n'],tiles=s['tiles'],tested=s['lookahead'],
                total=s['totalAbrupt'],events=s['stepsWithAbrupt'],maxTiles=s['abruptTiles']['peak'],k=s['mostTilesK'],
                adjacent=s['mean']['mean'],second=s['second']['mean'],peak=s['fraction']['peak'],maxPx=s['maxPixelsOneTile'],
                detail=' '.join(map(str,s['strongestTile']or [])))
            if who=='treatment':
                for key in ('gif','far','near','herbs','meshV'):
                    row[key+'Jump']=r['counts'][key]['signed']
                    row[key+'K']=r['counts'][key]['fromK']+s['step']
            table.append(row)
    csvfile('transitions',table)

if __name__=='__main__':
    for name in sys.argv[1:]:
        if name=='report':report()
        else:run(name)
