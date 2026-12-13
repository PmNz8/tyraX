"""Bind post-cap topology, material and surface witnesses without touching the parent data."""
from paths18 import *
import numpy as np
from functools import lru_cache
import shadeproof17,topology16,roots18
from observe18 import oracle,labels

@lru_cache(maxsize=1)
def field(world):
    # Recover the tint plane from actual new optical records. The population
    # audit checks each against the original height and resident classes.
    n=16385
    palette=np.fromfile(BAKE/'full/palette.bin','u1').reshape(256,4)[:,:3].astype(float)
    codes=np.fromfile(DATA/world/'audit/herbs.bin.index','u1').reshape(n,n)
    kind=np.memmap(BAKE/'albedo.bin',mode='r',dtype='u1',shape=(n,n,4))[4::8,4::8,3].copy()
    return codes,palette,kind

def verify(arm,label):
    root=RESULTS/arm/label
    final=RESULTS/'bind18'/arm/(label+'.json')
    if final.exists():
        assert doc(final)['trace']==sha(root/'H6.bin.gz')
        return
    b=doc(root.parent/'build.json')
    assert b['validation'] and (RESULTS/'verified18'/arm/(label+'.json')).exists()
    oracle.q.rebuild=oracle.original_rebuild
    sim=oracle.q.host(oracle.observe13.lab.SRC,oracle.observe13.lab.HOST)
    result=topology16.bind(sim,arm,label)
    # Choose the independently decoded tint map for the same world.
    if 'world18' in b:
        shadeproof17.field=lambda _:field(b['world18'])
    path=RESULTS/'shade17'/arm/(label+'.json')
    if not path.exists():shadeproof17.inspect(arm,label)
    stamp=doc(path)
    assert stamp['trace']==result['trace'] and stamp['xyz']==result['xyz']
    result['shading']=sha(path)
    if (root/'H18.sites.gz').is_file():
        checked=roots18.check(arm,label)
        result['rootSamples']=checked['witnesses']
    save(final,result)
    print('Bound',arm,label,'witnesses',len(result['steps']),'pressure',
          sum(bool(s['pressure'])for s in result['steps']),'pairs',sum(s['pairs']for s in result['steps']),flush=True)

if __name__=='__main__':
    for a,l in labels(sys.argv[1:]):verify(a,l)
