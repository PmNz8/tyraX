"""Independent world checks on the host. Output contains measurements, no asset content."""
from paths18 import *
import struct,math
import numpy as np

def decode(world):
    base=DATA/world;out=base/'audit'
    dst=out/'verify.json'
    if not dst.exists():
        tool=host_tool('audit18',out)
        p=subprocess.run([tool,MASTER,BAKE/'full/pages64.bin',base,out/'herbs.bin'],stdout=subprocess.PIPE,check=True)
        save(dst,json.loads(p.stdout))
    return doc(dst)

def key32(i,j,k=0):
    mask=0xffffffff
    x=(i.astype(np.uint64)*0x9e3779b1+j.astype(np.uint64)*0x8da6b343+0xa24baed5*k+0x9d8b27a1)&mask
    x=((x^(x>>16))*0x7feb352d)&mask
    x=((x^(x>>15))*0x846ca68b)&mask
    return x^(x>>16)

def location(i,j,quarter=False):
    key=key32(i,j,19 if quarter else 0)
    x=8*i+1.09375+.1875*(key&31)
    z=8*j+1.09375+.1875*((key>>5)&31)
    if quarter:return x*.5,z*.5
    return x,z

def roads(world,atlas):
    base=DATA/world
    m=np.memmap(base/'sites.bin',mode='r',dtype='<u4',shape=(4096,4096))
    micro=np.memmap(base/'audit/herbs.bin',mode='r',dtype='u1',shape=(8192,8192))
    pkg=DATA/atlas
    raw=(pkg/'library.bin').read_bytes()
    magic,dim,n,w,t=struct.unpack_from('<5I',raw)
    assert magic==0x1838424c and n==34
    at=64+dim*dim+2*1024+131072
    radius=np.array([struct.unpack_from('<f',raw,at+24*i+12)[0] for i in range(n)])
    tile=at+((24*n+63)//64)*64
    widths=np.array([max(abs(x)for x in struct.unpack_from('<8f',raw,tile+32*i)[4::2])for i in range(t)])
    peaks=np.asarray(doc(pkg/'peaks.json')['list'])
    data={}
    def observe(label,x,z,r):
        b=high-low
        u=x-low[0];v=z-low[1]
        if lane:
            t=np.clip((u*b[0]+v*b[1])/(b@b+1e-14),0,1)
            u-=b[0]*t;v-=b[1]*t
        else:
            u-=np.clip(u,0,b[0]);v-=np.clip(v,0,b[1])
        d=np.hypot(u,v)-(width if lane else 0)
        if not len(d):return
        item=data.setdefault(('road' if lane else 'foundation')+'_'+label,
                              dict(tested=0,inside=0,extent=0,nearest=1e6,margin=1e6))
        item['tested']+=len(d)
        item['inside']+=int((d<0).sum());item['extent']+=int((d<r).sum())
        item['nearest']=min(item['nearest'],float(d.min()))
        item['margin']=min(item['margin'],float((d-r).min()))
    lines=(base/'clear.txt').read_text('ascii').splitlines()
    for line in lines:
        lane,x,z,a,b,width=map(float,line.split())
        low=np.array([x,z]);high=np.array([a,b])
        for grid,c in [(8,m),(4,micro)]:
            p,q=np.maximum(0,(np.minimum(low,high)-32)//grid).astype(int)
            r,s=np.minimum(len(c),(np.maximum(low,high)+32)//grid+1).astype(int)
            sub=c[q:s,p:r]
            j,i=np.nonzero(((sub>>16)&31)if grid==8 else sub)
            values=sub[j,i];i+=p;j+=q
            xx,zz=location(i,j,grid==4)
            if grid==8:
                kind=(values>>16)&31
                scale=.72+((values>>25)&7)*.082
                major=(kind<=7)|((kind>=19)&(kind<=21))
                for flag,title in [(major,'large'),(~major,'small')]:
                    observe(title,xx[flag],zz[flag],radius[kind[flag]]*scale[flag])
            else:
                ids=(values-1)%4
                size=.72+((key32(i,j,19)>>20)&7)*.082
                area=widths[np.where(ids==3,16,23+ids)]*size*np.where(ids==3,.46,1.)
                observe('herb',xx,zz,area)
        observe('summit',peaks[:,0],peaks[:,2],peaks[:,3]*radius[peaks[:,6].astype(int)])
    data['footprints']=sum(t.startswith('0 ')for t in lines)
    data['pathSegments']=len(lines)-data['footprints']
    return data

def compare(src,other):
    a=doc(DATA/src/'author18.json')['outputs']
    b=doc(DATA/other/'author18.json')['outputs']
    assert a==b
    return a
if __name__=='__main__':
    world,atlas=sys.argv[1:3]
    d=decode(world)
    print('Pages',sum(v['pages']for v in d['levels']),'samples',sum(v['samples']for v in d['levels']),'root',d['worst'])
    q=roads(world,atlas);print(q)
    save(DATA/world/'audit'/('clear-'+atlas+'.json'),q)
