"""Audit material coverage and worst-direction grain stretching in world space."""
import numpy as np
from bake17 import BAKE,MASTER,sha,save
from matrix17 import RESULTS,read_json
N=16385
LIMIT=131072
NAMES=('grass','soil','granite','snow')

def hist(values,size=256):
    count=int(values.sum())
    if not count:return dict(n=0)
    line=values.cumsum()
    ids=np.flatnonzero(values)
    q={f'p{p}':int(np.searchsorted(line,(count*p+99)//100))/size for p in (1,5,50,95,99)}
    return dict(n=count,minimum=int(ids.min())/size,maximum=int(ids.max())/size,
        mean=float(np.sum(ids*values[ids]))/count/size,**q)

def main():
    source=read_json(BAKE/'paint-author.json')
    assert sha(MASTER)==source['inputs']['H2-32768.f32']['sha256']
    h=np.memmap(MASTER,dtype='<f4',mode='r',shape=(N,N))
    a=np.memmap(BAKE/'albedo.bin',dtype='u1',mode='r',shape=(N,N,4))
    light=np.memmap(BAKE/'field.bin',dtype='u1',mode='r',shape=(N,N,4))
    ids=np.memmap(BAKE/'full/index.bin',dtype='u1',mode='r',shape=(N,N))
    palette=np.fromfile(BAKE/'full/palette.bin','u1').reshape(256,4)[:,:3]
    luma=np.rint(palette.astype(float)@np.array([.2126,.7152,.0722])).astype('u1')
    cls=a[4::8,4::8,3].copy()
    assert cls.shape==(2048,2048) and int(cls.max())==3
    cells=np.bincount(cls.ravel(),minlength=4)
    cover=[]
    for z in range(0,2048,256):
        for x in range(0,2048,256):
            c=cls[z:z+256,x:x+256]
            cover.append(dict(x=x*16,z=z*16,counts=np.bincount(c.ravel(),minlength=4).tolist()))
    material=np.zeros(4,'i8')
    counts=np.zeros((4,LIMIT),'i8')
    bright=np.zeros((3,256),'i8')
    cutoffs=[1.5,2.,3.,4.]
    above=np.zeros((4,len(cutoffs)),dtype='i8')
    maxima=[0.]*4
    where=[None]*4
    for z in range(0,N-1,64):
        v=h[z:z+65].astype('f8')
        kind=cls[z//8:z//8+8].repeat(8,axis=0).repeat(8,axis=1)
        # Singular values of lifting a horizontal texture onto a planar
        # triangle are 1 and sqrt(1 + gx^2 + gz^2). Count the two
        # halves at their equal horizontal area. Heights are unmodified.
        for j,a0 in enumerate((v[:-1,:-1],v[1:,1:])):
            length=np.sqrt(1+.25*((a0-v[:-1,1:])**2+(a0-v[1:,:-1])**2))
            steps=np.rint(length*256).astype('i8')
            assert np.max(steps)<LIMIT
            counts+=np.bincount((steps+LIMIT*kind.astype('i8')).ravel(),minlength=4*LIMIT).reshape(4,LIMIT)
            for i,t in enumerate(cutoffs):
                above[:,i]+=np.bincount(kind[length>t],minlength=4)
            for i in range(4):
                if not (length.max()>maxima[i]):continue
                k=int(np.where(kind==i,length,0).argmax())
                if length.flat[k]>maxima[i] and kind.flat[k]==i:
                    maxima[i]=float(length.flat[k]);where[i]=[2*(k%(N-1)),2*(z+k//(N-1)),j]
        end=N if z+64==N-1 else z+64
        material+=np.bincount(a[z:end,:,3].ravel(),minlength=4)
        solar=light[z:end,:,0]
        categories=(solar!=0).astype('i4')+(solar==255).astype('i4')
        bright+=np.bincount((256*categories+luma[ids[z:end]]).ravel(),minlength=768).reshape(3,256)
    n=2*(N-1)**2
    assert np.all(counts.sum(1)==cells*128) and material.sum()==N*N and bright.sum()==N*N
    summary=dict(units='16 m material cells. Native triangles have 2 square metres horizontal area. Stretch bins 1/256.',
        sampleClass=material.tolist(),cellClass=cells.tolist(),classes=NAMES,regions4km=cover,
        lightByVertex={k:hist(x,1) for k,x in zip(('cast','penumbra','clear'),bright)},
        thresholds=cutoffs,triangles=n,stretch=hist(counts.sum(0)),above=above.sum(0).tolist(),
        detail={name:dict(stretch=hist(counts[i]),above=above[i].tolist(),worst=maxima[i],sample=where[i]) for i,name in enumerate(NAMES)})
    assert summary['stretch']['n']==n
    save(RESULTS/'tables/projection17.json',summary)
    print(summary['cellClass'],summary['stretch'],summary['above'],summary['lightByVertex'],flush=True)
if __name__=='__main__':main()
