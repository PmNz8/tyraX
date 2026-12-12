"""Preserve local detail energy right to the edges of rotated 16 m cells."""
import numpy as np

STYLES=('moss','heath')

def shared(n,scale,seed):
    # The dihedral symmetry is confined to the border. The same 1D trace
    # works on either edge in either direction at every non-neutral mip.
    rng=np.random.default_rng(seed+71*n)
    a=rng.standard_normal((n//2,n//2))
    b=rng.standard_normal((n//4,n//4))
    c=rng.standard_normal((n//8,n//8))
    def expand(v,k):return v.repeat(k,axis=0).repeat(k,axis=1)
    a=a+.7*expand(b,2)+.55*expand(c,4)
    a=(a-a.mean())/a.std()*scale
    v=np.arange(n)
    v=np.minimum(v,n-1-v)
    x,y=np.meshgrid(v,v)
    band=a[np.minimum(x,y),np.maximum(x,y)]
    line=band[0]
    return (band-line.mean())*(scale/line.std()),np.minimum(x,y)

def tint(level):
    # Per class the even CLUT entries are shared RGB modulation levels.
    # Odd entries preserve the class-specific chromatic response.
    q=np.arange(64)[:,None]-32
    c=np.array([(1.39,.90,.63),(1.,1.02,1.14),(.95,1.,1.08),(1.,1.,1.)][level])
    return np.rint(128+2*q*np.where(q%2,c,1.))

def match(values,shared_mask):
    # Interior pixels quantize to tint levels. Zero stays neutral.
    inset=np.where(abs(values)<1.,0,np.clip(2*np.floor(values/4)+1,-31,31))
    edge=np.clip(2*np.rint(values/4),-32,30)
    return 32+np.where(shared_mask,edge,inset)

def bind(data,style,seed,mip):
    n=len(data)//2
    assert n in (32,64,128)
    width,energy={'moss':(1.65,14.5),'heath':(3.2,17.2)}[style]
    edge,distance=shared(n,energy*(1.,.71,.41)[mip],seed)
    t=np.minimum(1.,distance/(max(1.,width/(2**mip))))
    a=t*t*(3-2*t)
    b=np.sqrt(1-a*a)
    for i in range(4):
        x,y=i%2*n,i//2*n
        patch=data[y:y+n,x:x+n]
        blend=(patch.astype(float)-64*i-32)*2*a+edge*b
        patch[:]=64*i+match(blend,distance==0)
    return data

def make(sheets,style,seed):
    data=np.zeros((256,256),'u1')
    palette=np.full((256,4),128,dtype='u1')
    for i,channel in enumerate(sheets):
        a,b=i%2*128,i//2*128
        value=(channel-channel.mean())*1.16
        data[b:b+128,a:a+128]=64*i+np.clip(np.rint(value/2)+32,0,63).astype('u1')
        palette[64*i:64*(i+1),:3]=tint(i)
    perm=np.arange(256)
    perm=(perm&~24)|((perm&8)<<1)|((perm&16)>>1)
    return bind(data,style,seed,0).tobytes()+palette[perm].tobytes()
