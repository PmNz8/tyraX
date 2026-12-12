"""Original periodic ground detail. Input colours are baked per world sample."""
from pathlib import Path
import numpy as np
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
