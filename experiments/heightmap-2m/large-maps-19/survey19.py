"""Small offline comparison of den selectors on real 512 m Rush pages."""
import argparse, csv
from pathlib import Path
import numpy as np
from build19 import DISC

CASES={'start':(19449,13324),'slope':(24164,7552),'field':(26059,3651),
       'oak':(23168,14464),'spruce':(19202,1284),'glade':(29331,18691),
       'fort':(21347,13267),'ridge':(16956,2932),'snow':(16256,13892)}
def hashed(x,z,k):
    h=(x*0x9e3779b1+z*0x8da6b343+k*0xa24baed5+0x9d8b27a1)&0xffffffff
    h=((h^(h>>16))*0x7feb352d)&0xffffffff
    h=((h^(h>>15))*0x846ca68b)&0xffffffff
    return h^(h>>16)

def evaluate(f,x,z):
    # Read just one L2 record from the unchanged archive.
    f.seek(2048*(2422+81920*9+17*(64*z+x)))
    b=f.read(34816)
    assert int.from_bytes(b[8:12],'little')==((2<<24)|(z<<12)|x)
    # The high byte holds a material code on the disc. Restore the upper
    # height bytes from the same run table used at installation by page17.inc.
    runs=int.from_bytes(b[12:14],'little')
    table=np.frombuffer(b,dtype='u1',count=2*runs,offset=16916+256).reshape(-1,2)
    upper=np.repeat(table[:,1].astype('<u4'),table[:,0])
    raw=np.frombuffer(b,dtype='<u4',count=4225,offset=16)
    y=((raw&0xffffff)|(upper<<24)).view('<f4').reshape(65,65)
    assert np.all((y>=0)&(y<=841.5))
    a=np.frombuffer(b,dtype='<u4',offset=18432).reshape(64,64)
    biome=a>>28&7
    low=np.stack([y[:64,:64],y[:64,1:],y[1:,:64],y[1:,1:]])
    span=np.ptp(low,axis=0)
    # Reject both steep triangles in the local 8 m cell.
    tilt=np.maximum((low[0]-low[1])**2+(low[0]-low[2])**2,
                    (low[3]-low[1])**2+(low[3]-low[2])**2)
    legal=((a>>16&31)==0)&(biome<5)
    j,i=np.mgrid[:16,:16]
    h=hashed(i+16*x,j+16*z,81)
    pat=((h&15)[...,None]+np.arange(5)*(((h>>4&14)|1)[...,None]))&15
    ii=(4*i[...,None]+(pat&3))
    jj=(4*j[...,None]+(pat>>2))
    t=biome[jj,ii]
    kinds=np.where((t==2)|((t==1)&((h[...,None]>>10&1)==1)),1,0)
    chance=np.take([10,13,14,6,5,0,0,0],t)
    cap=(h>>17&15)
    for name,pool,tries in [('sparse',span<=3,1),('span',span<=3,5),
                             ('grade',tilt<=4.6**2,5),('crowded',tilt<=4.6**2,5)]:
        allowed=(legal&pool)[jj,ii][...,:tries]
        first=allowed.argmax(axis=2)
        ok=allowed.any(axis=2)
        if name!='crowded':ok&=cap<chance[j,i,first]
        kind=kinds[j,i,first][ok]
        wx=ii[j,i,first][ok]*8+4
        wz=jj[j,i,first][ok]*8+4
        ax=np.arange(80,433,16)
        p,q=np.meshgrid(ax,ax)
        near=np.hypot(p[...,None]-wx,q[...,None]-wz)
        yield dict(rule=name,hares=int(sum(kind==0)),boar=int(sum(kind==1)),
                   sites=int(ok.sum()),within48=float(np.any(near<48,2).mean()),
                   peak=int((near<60).sum(axis=2).max()))
def run(rush,out):
    sample={key:(x//512,z//512)for key,(x,z) in CASES.items()}
    for j in range(8):
        for i in range(8):sample[f'grid-{i}-{j}']=(8*i+4,8*j+4)
    with (rush/DISC).open('rb') as f:
        rows=[dict(case=k,**r)for k,(x,z)in sample.items() for r in evaluate(f,x,z)]
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    for k in ('sparse','span','grade','crowded'):
        a=[r for r in rows if r['rule']==k]
        print(k,'hares/boar on 64 grid pages',*(sum(r[n]for r in a[-64:])for n in ('hares','boar')),
              'coverage',round(np.mean([r['within48']for r in a[-64:]]),3),
              'sample peak',max(r['peak'] for r in a),
              'named sites',*[r['sites'] for r in a[:len(CASES)]])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('rush',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();run(a.rush,a.out)
