"""A separate cost probe for visibility, GIF and overlap. Never a qualification arm."""
from paths18 import *
import release18,build18,build17,run18,lab16,campaign18
import measure18 as read
import numpy as np
from score18 import csvfile,quant
ARM='cost18'
CASES='oak crowns thicket tangle field frost marketspin warpturn oak40 downspin pineair shale'.split()
labels=[name+'-q1_10_1_3' for name in CASES]

def build():
    build17.metadata()
    path=RESULTS/ARM/'build.json'
    if not path.exists():
        build18.build(ARM,'light17',release18.MODE,release18.WORLD,release18.ART,*release18.KNOBS,'PROFILE=1')
    b=doc(path)
    base=doc(RESULTS/'woods18/build.json')
    assert b['settings18']==dict(base['settings18'],PROFILE=1)
    for k in ('pages18','library18','peaks18','material17','library','input','compiler'):assert b[k]==base[k]
    assert [k for k in b['source']if b['source'][k]!=base['source'][k]]==['config.hpp']
    save(RESULTS/'profile18.json',{l:lab16.config(l)for l in labels})

def test():
    for l in labels:
        if campaign18.complete(ARM,l) and (RESULTS/ARM/l/'H18.cost').exists():continue
        if (WORK/'hold18').exists():raise SystemExit('Paused before '+l)
        run18.job('candidate',ARM,l)

def report():
    results=[]
    for name,l in zip(CASES,labels,strict=True):
        folder=RESULTS/ARM/l
        b,t,r,d=read.load(folder)
        data=read.cost(folder)
        assert len(d)==len(data['hit']) and not d['overflow'].any()
        assert doc(folder/'run.json')['config']==lab16.config(l)
        take=np.array([q['k']>=150 and not(q['screen']&1) for q in r])
        # Each clipped rectangle is truncated separately. This is footprint
        # pressure (including transparent and hidden texels), not a PS2 counter.
        data.update(screenEquivalents=data['area']/(448*448),
                    bytesGIF=np.where(d['gif']>0,128.+d['gif'].astype(float)*48,0),
                    rawSprites=d['gif'],vertices=d['leafV']+d['stoneV'],bags=d['bags'],
                    service=np.asarray([q['service']for q in r])/read.CYCLES,
                    prepare=d['project']/read.CYCLES,sendFences=d['submit']/read.CYCLES)
        total=(data['hit']+data['miss'])[take].sum()
        row={'case':name,'n':int(take.sum()),'hitsFraction':float(data['hit'][take].sum()/max(1,total))}
        for key,x in data.items():row.update({key+'_'+k:v for k,v in quant(x[take]).items()})
        print(name,row['n'],*(round(row[k],3)for k in ('screenEquivalents_mean','screenEquivalents_peak',
                'prepare_mean','sendFences_mean','hitsFraction','bytesGIF_mean')),flush=True)
        results.append(row)
    csvfile('profile',results)
if __name__=='__main__':
    for action in sys.argv[1:]:{'build':build,'test':test,'report':report}[action]()
