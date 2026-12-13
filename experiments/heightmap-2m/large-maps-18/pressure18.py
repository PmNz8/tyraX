"""Conservative search for close-up load. Scores are estimates, not guest timings."""
from paths18 import *
import numpy as np,struct
from audit18 import location,key32

def find(data,atlas):
    sites=np.memmap(data/'sites.bin',mode='r',dtype='<u4',shape=(4096,4096))
    mid=(sites>>16)&31
    raw=(atlas/'library.bin').read_bytes()
    dim=struct.unpack_from('<I',raw,4)[0]
    table=64+dim*dim+131072+2048
    costs=np.array([struct.unpack_from('<6H',raw,table+24*i)[1::2] for i in range(34)])
    for name,pick in [('trees',(mid>0)&(mid<=7)),('stones',(mid>=14)&(mid<=21))]:
        plane=pick.astype('i').cumsum(0,dtype='i').cumsum(1,dtype='i')
        r=plane[7:,7:]+plane[:-7,:-7]-plane[:-7,7:]-plane[7:,:-7]
        rr=plane[5:-2,5:-2]+plane[2:-5,2:-5]-plane[2:-5,5:-2]-plane[5:-2,2:-5]
        rank=(r+rr*3).reshape(-1);take=30000
        indices=np.argpartition(rank,len(rank)-take)[-take:]
        v,u=np.unravel_index(indices,r.shape)
        v+=4;u+=4
        best=[]
        for start in range(0,take,1000):
            ix=u[start:start+1000];iz=v[start:start+1000]
            di,dj=np.meshgrid(np.arange(-4,5),np.arange(-4,5))
            i=ix[:,None]+di.ravel();j=iz[:,None]+dj.ravel()
            mask=(j<4096)&(i<4096);i=i.clip(0,4095);j=j.clip(0,4095)
            models=mid[j,i]
            a,b=location(i,j)
            h=key32(i,j)
            radius=(.72+((sites[j,i]>>25)&7)*.082)*(.88+.00092*((h>>16)&255))
            top=(models<=7)|((models>=19)&(models<=21))
            ok=(models>0)&(models<=22)&mask
            stone=(models>=14)&(models<=21)
            for x0,z0 in ((0,0),(4,4),(0,4),(4,0)):
                x=ix*8+x0;z=iz*8+z0
                metric=np.hypot(x[:,None]-a,z[:,None]-b)/radius
                score=np.where(ok&(stone==(name=='stones'))&(metric<np.where(top,21,15)),
                    costs[models,np.where(metric<7,0,np.where(metric<13,1,2))],0).sum(1)
                best.extend((int(score[p]),int(x[p]),int(z[p])) for p in np.argsort(-score)[:40])
        points=[]
        for n,x,z in sorted(best,reverse=True):
            if all((x-u)**2+(z-v)**2>300**2 for m,u,v in points):points.append((n,x,z))
            if len(points)==8:break
        print(name,points[:8])

if __name__=='__main__':find(DATA/sys.argv[1],DATA/sys.argv[2])
