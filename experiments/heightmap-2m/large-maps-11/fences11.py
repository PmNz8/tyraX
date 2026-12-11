"""Separate normal and instrumented exposures, never infer FINISH from the normal outer bracket."""
from lab11 import *
from metrics7 import savez
from collections import Counter
import statistics
def measure(arm,name):
    folder=R/arm/name
    m,_,rows=read(folder)
    g=rows[m['prepare']:]
    split=bool(load(R/arm/'build.json')['options']&32)
    assert all(r['clear']+r['request']+r['finishWait']==r['align'] for r in rows)
    assert all(not r['busyAfter'] for r in rows)
    n=len(g);late=[r for r in g if r['service']/MS>GAME]
    keys='service align drain terrainRelease modelRelease end interval'.split()
    if split:keys+='clear request finishWait'.split()
    data={k:distribution([r[k]/MS for r in g],GAME)for k in keys}
    data['shortAlignUs']=statistics.mean(r['align']*1000/MS for r in g if r['align']/MS<2)
    data['usUnderTwo']=sum(r['align']/MS<2 for r in g)
    data['late']=[dict(i=r['i'],ready=r['service']/MS,align=r['align']/MS,drain=r['drain']/MS,
          wait=r['finishWait']/MS if split else None,release=(r['terrainRelease']+r['modelRelease'])/MS,
          transfer=r['bytes'],end=r['end']/MS,interval=r['interval']/MS,inflight=r['inflight'],issued=r['issued'],
          tri=r['tri'],actors=r['actors'],submitted=r['submitted'],materials=r['materials'])for r in late]
    return data
if __name__=='__main__':
    data={}
    for arm in ['base','live','tracedA','tracedB']:
        for path in sorted((R/arm).glob('*/summary.json')):
            name=path.parent.name
            if (not name.startswith(('long','speed'))or not name.endswith('_1_3')or 'check'in name):continue
            data[arm+'/'+name]=measure(arm,name)
            r=data[arm+'/'+name]
            print(arm,name,'max',round(r['align']['maximum'],4),'ordinary us',round(r['shortAlignUs'],3),'late',len(r['late']),flush=True)
    save(R/'fences.json',data)
