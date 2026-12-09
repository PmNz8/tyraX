"""Offline encoder. A resident base and fixed-stride bordered pages, no global runtime directory."""
from pathlib import Path
import numpy as np
import time,sys,hashlib,json,psutil
from numpy.lib.stride_tricks import sliding_window_view
N=16384
def sha(f):
    with open(f,'rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
def stride(p):return (16+4*(p+1)**2+63)//64*64
def encode(src,root,p):
    start=time.perf_counter()
    master=np.memmap(src,dtype='<f4',mode='r',shape=(N+1,N+1))
    path=root/f'pages{p}.bin'
    levels=[];prev=None
    with path.open('xb') as f:
        for l in range(7):
            a=master[::1<<l,::1<<l]
            m=N//(p<<l)
            item=stride(p)
            h={'level':l,'step':2<<l,'pageCells':p,'dim':m,'offset':f.tell(),'pages':m*m,
               'borderBytes':m*m*(2*p+1)*4,'headers':16*m*m,'paddedBytes':item*m*m,'stride':item}
            levels.append(h)
            grid=sliding_window_view(a,(p+1,p+1))[::p,::p]
            assert grid.shape==(m,m,p+1,p+1)
            ranges=np.empty((m,m,2),'<f4')
            if prev is not None:
                for i,op in enumerate((np.min,np.max)):
                    ranges[:,:,i]=op(prev[:,:,i].reshape(m,2,m,2),axis=(1,3))
            buf=np.zeros((m,item//4),'<f4')
            for j in range(m):
                cells=buf[:,4:4+(p+1)**2].reshape(m,p+1,p+1)
                cells[:]=grid[j]
                assert np.array_equal(cells[:-1,:,-1],cells[1:,:,0])
                if j:assert np.array_equal(cells[:,0,:],last)
                last=cells[:,-1,:].copy()
                if not l:
                    ranges[j,:,0]=cells.min((1,2))
                    ranges[j,:,1]=cells.max((1,2))
                assert (cells.min((1,2))>=ranges[j,:,0]).all() and (cells.max((1,2))<=ranges[j,:,1]).all()
                buf[:,:2]=ranges[j]
                ints=buf.view('<u4')
                ints[:,2]=(l<<24)+(j<<12)+np.arange(m)
                ints[:,3]=1
                buf.tofile(f)
            prev=ranges
            print(p,l,f.tell(),flush=True)
    assert path.stat().st_size==sum(i['paddedBytes'] for i in levels)
    return dict(p=p,levels=levels,bytes=path.stat().st_size,seconds=time.perf_counter()-start,
        sha256=sha(path),peakRSS=psutil.Process().memory_info().peak_wset)
if __name__=='__main__':
    root=Path(sys.argv[1])
    src=root/'gen/H2-32768.f32'
    assert sha(src)==json.loads(Path('data/master.json').read_text())['sha256']
    h=np.memmap(src,dtype='<f4',mode='r',shape=(N+1,N+1))
    base=root/'base.f32'
    h[::128,::128].tofile(base)
    assert base.stat().st_size==129*129*4
    meta={'base':dict(level=7,step=256,bytes=base.stat().st_size,sha256=sha(base))}
    for p in (32,64):
        meta[str(p)]=encode(src,root,p)
        (root/'pages.json').write_text(json.dumps(meta,indent=2)+'\n',newline='\n')
