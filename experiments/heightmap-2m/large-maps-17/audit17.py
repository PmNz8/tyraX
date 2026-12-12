"""Independently unpack every authored DVD page against the original full lattice."""
from bake17 import *
import numpy as np
N=16385

def digest(values,current=None):
    if current is None:current=np.full(len(values),2166136261,dtype='<u4')
    for column in np.ascontiguousarray(values.T):
        current^=column
        current*=np.uint32(16777619)
    return current

def audit(mode):
    base=BAKE/mode
    path=base/'pages64.bin'
    evidence=json.loads((BAKE/('pack-'+mode+'.json')).read_bytes())
    original=np.fromfile(MASTER,'<u4').reshape(N,N)
    codes=np.fromfile(base/'index.bin','u1').reshape(N,N)
    types=np.fromfile(BAKE/'albedo.bin','u1').reshape(N,N,4)[:,:,3].copy()
    assert np.array_equal(codes[::128,::128].ravel(),np.fromfile(base/'base.bin','u1'))
    stats=[]
    with path.open('rb') as disc:
        for level in range(7):
            n=256>>level
            step=1<<level
            colorsize=8*step if level<=2 else 0
            csize=colorsize**2//4
            maxruns=0
            for i in range(0,n*n,4096):
                num=min(4096,n*n-i)
                raw=np.fromfile(disc,dtype='u1',count=18432*num).reshape(num,18432)
                words=raw.view('<u4')
                assert np.all(words[:,3]>>16==0x1702)
                runCount=words[:,3]&65535
                assert runCount.min()>=1 and runCount.max()*2+csize<=1512
                maxruns=max(maxruns,int(runCount.max()))
                tags=words[:,2]
                z,x=np.divmod(np.arange(i,i+num),n)
                assert np.array_equal(tags,(level<<24)|(z<<12)|x)
                pairs=raw[:,16916+csize:18428].reshape(num,-1,2)
                mask=np.arange(pairs.shape[1])<runCount[:,None]
                lengths=pairs[:,:,0]
                assert np.array_equal(lengths>0,mask)
                assert np.all(lengths.sum(axis=1)==4225)
                upper=np.repeat(pairs[:,:,1].ravel(),lengths.ravel()).reshape(num,4225)
                stream=words[:,4:4229]
                decoded=(stream&0xffffff)|(upper.astype('<u4')<<24)
                assert np.all(decoded.min(axis=1)>=words[:,0])
                assert np.all(decoded.max(axis=1)<=words[:,1])
                # All shared borders, page corners and coarser coincidences
                # are checked separately at the same master coordinate.
                r=step*(z[:,None]*64+np.arange(65))
                c=step*(x[:,None]*64+np.arange(65))
                assert np.array_equal(original[r[:,:,None],c[:,None,:]],decoded.reshape(-1,65,65))
                assert np.array_equal(codes[r[:,:,None],c[:,None,:]],(stream>>24).reshape(-1,65,65))
                kinds=raw[:,16916:16916+csize]
                if csize:
                    q=(kinds[:,:,None]>>np.array([0,2,4,6],dtype='u1'))&3
                    r=8*(z[:,None]*colorsize+np.arange(colorsize))+4
                    c=8*(x[:,None]*colorsize+np.arange(colorsize))+4
                    assert np.array_equal(types[r[:,:,None],c[:,None,:]],q.reshape(num,colorsize,colorsize))
                actual=digest(kinds,digest(stream))*np.uint32(16777619)^digest(decoded)
                assert np.array_equal(actual,words[:,-1])
            stats.append(dict(level=level,step=step*2,pages=n*n,locations=n*n*4225,
                  classes=n*n*colorsize**2,maxRuns=maxruns,runCapacity=(1512-csize)//2))
            print(stats[-1],flush=True)
        assert not disc.read(1)
    count=sum(row['locations'] for row in stats)
    assert count==369163600
    payload=sha(path)
    assert payload==evidence['outputs']['pages64.bin']['sha256']
    save(BAKE/('audit-'+mode+'.json'),dict(mode=mode,locations=count,levels=stats,master=sha(MASTER),
         data=payload,heightBitErrors=0,colorErrors=0,kindErrors=0,checksumErrors=0,root=16641))

if __name__=='__main__':
    for mode in sys.argv[1:] or ['full']:audit(mode)
