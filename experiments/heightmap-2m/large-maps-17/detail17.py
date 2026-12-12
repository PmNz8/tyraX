"""Original periodic ground detail. Input colours are baked per world sample."""
from pathlib import Path
import numpy as np
import grain17
from bake17 import CONFIG

def octave(rng,n,pixels):
    a=rng.standard_normal((n,n))
    u=np.arange(pixels)*n/pixels
    i=u.astype(int);j=(i+1)%n;t=u-i;t=t*t*(3-2*t)
    b=a[:,i]*(1-t)+a[:,j]*t
    return b[i]*(1-t[:,None])+b[j]*t[:,None]

def grain(rng,N):
    x=rng.standard_normal((N,N))
    a=octave(rng,21,N)
    b=octave(rng,49,N)
    c=octave(rng,93,N)
    d=np.roll(c,1,1)-np.roll(c,-1,0)
    grit=np.maximum(x-1.6,0)
    return 3*a+5*b+6*c+6*x+2.7*d+14*(grit-np.roll(grit,1,0))

def microtexture(style):
    rng=np.random.default_rng(CONFIG['seed'])
    if style in grain17.STYLES or style in ("tundra","lichen","scrub","fell","fern","moor"):return alpine(rng,style)
    n=256
    noise=grain(rng,n)
    strength={'clay':1.,'quiet':.52,'white':0.,'bold':1.68}[style]
    ink=np.clip(np.rint(128+strength*(noise-noise.mean())),48,212).astype('u1')
    palette=np.tile(np.arange(256,dtype='u1')[:,None],(1,4))
    palette[:,3]=128
    perm=np.arange(256)
    perm=(perm&~24)|((perm&8)<<1)|((perm&16)>>1)
    return ink.tobytes()+palette[perm].tobytes()

def sheet(source,style):
    colors=np.fromfile(source/'palette.bin',dtype='u1').reshape(256,4)
    roots=(source/'base.bin').read_bytes()
    assert len(roots)==16641 and np.all(colors[:,3]==128)
    data=colors.astype('<f4').tobytes()+roots+bytes(63)+microtexture(style)
    assert len(data)==4096+16704+65536+1024
    return data

def alpine(rng,style):
    # Four locally projected ground materials. The borders go to the
    # neutral modulation value, including after any rotation/reflection.
    n=128
    y,x=np.mgrid[:n,:n]
    edge=np.clip(np.minimum.reduce([x,y,n-1-x,n-1-y])/3,0,1)
    edge=edge**2*(3-2*edge)
    def f(k):return octave(rng,k,n)
    def roll(a,j=1,k=0):return np.roll(a,(j,k),(0,1))
    def pebbles(density):
        # A soft dark lip and a lighter facet.
        a=rng.random((n,n))>1-density
        stone=np.maximum(a,.72*roll(a))+roll(a,0,1)*.52
        return (stone+.4*roll(stone,1,1)-.84*roll(stone,2,1)-.52*roll(stone,1,-1))
    def grass():
        a=rng.standard_normal((n,n))
        return .7*a+.62*roll(a,1,0)+.58*roll(a,2,1)+.52*roll(a,3,1)
    def cobble():
        q=f(11)+.4*f(27)+.14*f(49)
        seam=np.maximum(0,1-abs(q)*3)
        return .73*q-1.6*seam+.72*roll(seam,1,2)
    sheets=[6*f(6)+8*f(20)+5*f(40)+12*grass()+5*f(77),
            4*f(5)+6*f(15)+5*f(34)+6*f(64)+7*rng.standard_normal((n,n))+24*pebbles(.024),
            13*cobble()+8*f(32)+7*f(60)+7*rng.standard_normal((n,n))+14*pebbles(.035),
            3*f(6)+6*f(17)+5*f(43)+3*rng.standard_normal((n,n))]
    data=np.zeros((256,256),'u1')
    palette=np.full((256,4),128,dtype='u1')
    strength=1.16 if style in grain17.STYLES else {'tundra':1.,'lichen':.68,'scrub':1.32,'fell':1.0,'fern':1.16,'moor':.85}[style]
    wild=style in ('fell','fern','moor') or style in grain17.STYLES
    if wild:
        # A common, reversible edge signal crosses rotations and material
        # boundaries. Soften the transition into the irregular interiors.
        u=rng.normal(size=64)
        u=np.concatenate([u,u[::-1]])
        trim=6*u+3*(np.roll(u,1)+np.roll(u,-1))
        trim[:5]=trim[-5:]=0
        dims=np.minimum(x,n-1-x)
        dist=np.minimum(dims,np.minimum(y,n-1-y))
        perimeter=np.where(dims==dist,trim[y],trim[x])
        edge=np.minimum(dist/5,1.)
        edge=edge*edge*(3-2*edge)
        # Irregular tufts, scatter, erosion channels and quartz veins.
        blades=grass()
        sheets[0]+=np.clip(.75+.42*f(13),.3,1.3)*(5*blades+6*f(39))
        sheets[1]+=18*pebbles(.013)+3*f(50)
        vein=abs(f(6)+.23*f(18)+.05*f(47))
        crack=np.maximum(0,1-7*vein)
        sheets[2]+=18*(roll(crack,-1,1)-1.12*crack)+5*f(40)
        sheets[3]+=2*f(20)+3*f(72)
    if style in grain17.STYLES:return grain17.make(sheets,style,CONFIG['seed'])
    for i,channel in enumerate(sheets):
        a,b=i%2*n,i//2*n
        v=((channel-channel.mean())*edge+((1-edge)*perimeter if wild else 0))*strength
        if wild:v[np.maximum(np.minimum(x,n-1-x),np.minimum(y,n-1-y))<5]=0
        data[b:b+n,a:a+n]=64*i+np.clip(np.rint(v/2)+32,0,63).astype('u1')
        tint=np.array([(1.39,.90,.63),(1.,1.02,1.14),(.95,1.,1.08),(1.,1.,1.)][i])
        palette[64*i:64*(i+1),:3]=np.rint(128+(np.arange(64)[:,None]-32)*2*tint)
    perm=np.arange(256)
    perm=(perm&~24)|((perm&8)<<1)|((perm&16)>>1)
    return data.tobytes()+palette[perm].tobytes()

def mips(data,style):
    # The same CLUT is used throughout. The 2x2 filter never crosses
    # a material boundary. Pad the reduced 64- and 32-wide rows to 128.
    tex=np.frombuffer(data[-66560:-1024],np.uint8).reshape(256,256).astype(float)
    out=np.full((256,128),32,np.uint8)
    for row,gain in ((0,.91),(128,.70),(192,0.)):
        n=tex.shape[0]//2
        tex=tex.reshape(n,2,n,2).mean(axis=(1,3))
        center=(tex//64)*64+32
        idx=np.rint((tex-center)*gain+center)
        for a in ([] if style in ("fell","fern","moor") and n>=64 else range(0,n,n//2)):
            for b in range(0,n,n//2):
                block=idx[b:b+n//2,a:a+n//2]
                zero=center[b,a]
                block[0,:]=block[-1,:]=zero
                block[:,0]=block[:,-1]=zero
        if style in grain17.STYLES and n>=64:
            grain17.bind(idx,style,CONFIG['seed'],1 if n==128 else 2)
        out[row:row+n,:n]=idx.astype('u1')
    return out.tobytes()
