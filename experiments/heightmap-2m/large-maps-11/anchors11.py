"""Offline point sampling of the same two source triangles used by Cache::sample."""
from pathlib import Path
import numpy as np
import os,json,hashlib
T=Path(__file__).resolve().parent.parent/'large-maps-10'
def sites(media,large=False):
    a=np.fromfile(media/'scene.bin','<f4',170*6,offset=869160).reshape(-1,6).copy()
    a[:,5]=a[:,5].view('<u4')
    assert set(a[:,5])==set(range(5))
    if large:
        import sys
        sys.path.insert(0,str(T))
        from sites10 import compiled
        extra=json.loads((T/'results/sites.json').read_bytes())['extra']
        xy=compiled(extra)
        import math
        vals=np.array([[p['scale']*math.cos(math.radians(p['angle'])),p['scale']*math.sin(math.radians(p['angle'])),p['scale'],p['kind']] for p in extra],'f8')
        b=vals.astype('<f4')
        b=np.where(abs(b.astype('f8'))>abs(vals),np.nextafter(b,np.float32(0)),b)
        a=np.vstack([a,np.column_stack([xy,b])])
    return a
def heights(media,large):
    grid=Path(os.environ['H2SRC'])/'gen/H2-32768.f32'
    src=np.memmap(grid,'<f4','r',shape=(16385,16385))
    u,v=sites(media,large)[:,:2].astype('f8').T/2
    i=u.astype(int);j=v.astype(int);u-=i;v-=j
    y=np.where(u+v<=1,src[j,i]*(1-u-v)+src[j,i+1]*u+src[j+1,i]*v,
        src[j+1,i+1]*(u+v-1)+src[j+1,i]*(1-u)+src[j,i+1]*(1-v))
    assert np.isfinite(y).all() and y.min()>=0 and y.max()<=841.5
    return y.astype('<f4')
def anchors(media,large):
    file=media/('anchor250.f32' if large else 'anchor170.f32')
    return file.read_bytes() if file.exists() else heights(media,large).tobytes()
