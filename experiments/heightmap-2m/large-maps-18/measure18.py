"""Read the deferred observer. Decode original frame and presentation fields through lab16."""
from paths18 import *
import numpy as np
import lab16,gzip
CYCLES=294912.
FIELDS='project submit signature blocks examined meshV cardV tree1 rock1 ground lod0 lod1 lod2 near mid far herbs peaks bags overflow n1 n2 n3 farTree farRock farPeak tree rock root'.split()
FORMAT=np.dtype(list(zip(FIELDS,['<u4']*7+['<u2']*16+['<f4']*3+['<u4']*3,strict=True)))
EXTENDED=np.dtype(FORMAT.descr+[(key,'<u2')for key in ('leafV','stoneV','gif','held')])
assert FORMAT.itemsize==84 and EXTENDED.itemsize==92
def load(folder):
    meta,tail,rows,*other=lab16.read(folder)
    path=folder/'H18.bin.gz'
    log=None
    if path.exists():
        raw=gzip.decompress(path.read_bytes())
        log=np.frombuffer(raw,dtype=EXTENDED if len(raw)==EXTENDED.itemsize*len(rows) else FORMAT)
        assert len(log)==len(rows)
    return meta,tail,rows,log

def preview(folder,after=150):
    meta,tail,rows,log=load(folder)
    ok=np.array([v['k']>=after and not (v['screen']&1) for v in rows])
    def read(name):
        return np.array([v[name] for v in rows])[ok]
    def ms(x):return round(float(np.mean(x)/CYCLES),3)
    print(folder.parent.name,folder.name.split('_')[0],len(rows),int(ok.sum()),end=' ')
    if not any(ok):print('skipped');return
    print(*(ms(read(n)) for n in ('service','drain','align','modelSend','send','pack','bake')),end=' ')
    if log is not None:
        d=log[ok]
        print('build/send',ms(d['project']),ms(d['submit']),end=' ')
        fields='examined meshV cardV tree1 rock1 ground near mid far herbs peaks bags overflow'.split()
        print('n',*(round(float(d[n].mean()))for n in fields),'max',*(round(float(np.sqrt(d[n].max())))for n in ['farTree','farRock','farPeak']),end=' ')
    print()
if __name__=='__main__':
    for arm in sys.argv[1:]:
        for f in sorted((RESULTS/arm).iterdir()):
            if (f/'H6.bin.gz').exists():preview(f)

COSTS='l0 l1 l2 l3 l4 l5 l6 peaks form hit miss sprite spTail vif tail area reused fade'.split()
def cost(path):
    d=np.fromfile(path/'H18.cost','<u4').reshape(-1,len(COSTS))
    m,t,r,l=load(path)
    assert len(d)==min(len(l),1450)
    return {name:d[:,i].astype(float)/(1 if name in ('hit','miss','area','reused','fade')else CYCLES)for i,name in enumerate(COSTS)}
