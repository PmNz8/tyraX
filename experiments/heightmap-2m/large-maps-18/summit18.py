"""Choose spare summit silhouettes from true height maxima, away from thoroughfares."""
from flora18 import *
import random

def footing(height,points,origin):
    # Evaluate both diagonals. A morph between valid endpoints cannot dip
    # below their minimum. These are geometric reference lattices. Verify
    # any residual risk separately against actual witness triangles.
    x,z=points
    low=origin
    for step in (2,4,8,16,32,64,128,256):
        u=x/step;v=z/step
        i=u.astype(int);j=v.astype(int)
        a=u-i;b=v-j
        n=step//2;i*=n;j*=n
        h0=height[j,i];h1=height[j,i+n];h2=height[j+n,i];h3=height[j+n,i+n]
        normal=np.where(a+b<=1,h0*(1-a-b)+h1*a+h2*b,h3*(a+b-1)+h1*(1-b)+h2*(1-a))
        other=np.where(a<=b,h0*(1-b)+h2*(b-a)+h3*a,h0*(1-a)+h1*(a-b)+h3*b)
        low=np.minimum(low,np.minimum(normal,other))
    return max(0,math.ceil(float(np.max(origin-low))+1.))

def summit(world,out,extend=False):
    height=np.memmap(MASTER,dtype='<f4',mode='r',shape=(16385,16385))
    sites=np.memmap(world/'sites.bin',dtype='<u4',mode='r',shape=(4096,4096))
    coarse=height[2::4,2::4].copy()
    from numpy.lib.stride_tricks import sliding_window_view as windows
    r=10
    maxima=windows(windows(coarse,2*r+1,0).max(-1),2*r+1,1).max(-1)
    j,i=np.nonzero((maxima==coarse[r:-r,r:-r])&(maxima>=385))
    shapes,raw,sources=library()
    feet={}
    for m in range(26,34):
        a=np.concatenate([shapes[m,v][0] for v in range(3)])
        q=np.unique(a[a[:,1]<a[:,1].min()+.01],axis=0)
        feet[m]=q
    accepted=[];mincover=[];skirts=[]
    for u,v in zip(i+r,j+r):
        b=sites[v-7:v+8,u-7:u+8]
        if (b>>31).any():continue
        x,z=8*int(u)+4,8*int(v)+4
        rng=random.Random((0x9d8b27a1^(x<<16)^z)&0xffffffff)
        altitude=float(coarse[v,u])
        p=coarse[v-6:v+7,u-6:u+7]
        rise=altitude-p.mean()
        if rise<3 or rng.random()>.57+min(.3,rise/85):continue
        snowy=altitude>=rng.uniform(650,745)
        m=26+2*rng.randrange(4)+int(snowy)
        size=rng.uniform(.68,1.14)*min(1,altitude/598)
        phi=rng.uniform(0,math.tau)
        points=feet[m]*size
        dx,dy,dz=points.T
        sx=math.sin(phi);cx=math.cos(phi)
        ix=(x+dx*cx-dz*sx)/2;iz=(z+dz*cx+dx*sx)/2
        a=ix.astype(int);b=iz.astype(int)
        # Cover the full surrounding support quad under every base-ring vertex.
        support=np.min([height[b+q,a+p] for q in (0,1) for p in (0,1)],axis=0)
        y=min(altitude-1.6,float((support-dy).min())-2)
        cover=float((support-dy-y).min())
        tip=y+shapes[m,2][0][:,1].max()*size
        if tip<altitude+size*15:continue
        sun=(int(sites[v,u])>>21)&15
        accepted.append((x,y,z,size,cx,sx,m,sun))
        mincover.append(cover)
        skirts.append(footing(height,(2*ix,2*iz),y+dy) if extend else 0)
    assert 20<len(accepted)<1200
    data=struct.pack('<16I',len(accepted),*([0]*15))+b''.join(struct.pack('<6fII',*q[:-1],q[-1]|(drop<<8))for q,drop in zip(accepted,skirts,strict=True))
    f=write(out/'peaks.bin',data)
    result=dict(count=len(accepted),minCover=min(mincover),content=entry(f),list=accepted,skirts=skirts)
    save(out/'peaks.json',result)
    print('Summits',len(accepted),'ring minimum',min(mincover),'bytes',len(data))
if __name__=='__main__':summit(DATA/sys.argv[1],DATA/sys.argv[2],'skirts' in sys.argv[3:])
