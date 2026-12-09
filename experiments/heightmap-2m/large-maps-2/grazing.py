"""Locate and explain the largest discrepancy between record and grid first hits."""
from proof import *
def inspect(src,work,out):
    files=(out/'dense').glob('*-belt-*.json.gz')
    worst,rt,i=max((a['maxDepth'],f.name.split('-')[0],i) for f in files for i,a in enumerate(read(f)['packed']))
    obs=Judge(src,work);scanner=Raster(work)
    c=finalist('belt',rt);dom=domain(32768);poses=cameras(rt,obs.src)
    sim=Cut(src,work,c,dom)
    for j,p in enumerate(poses[:i+1]):sim.update(j,p)
    q,v,img=obs.assess(sim.draw,p,4096,dom,sim.media.cache)
    n=48;actual=np.zeros((n,n),'f8')
    x,z,y,_,a,b,*_=p;a,b=np.radians([a,b])
    cam=np.array([x,z,y,a,b,4096],'f8')
    assert not scanner.lib.inspect(sim.output.ctypes.data,len(sim.output),cam.ctypes.data,n,actual.ctypes.data)
    delta=abs(img['depth']-actual)*img['shown']
    j,k=np.unravel_index(delta.argmax(),delta.shape)
    assert abs(delta[j,k]-worst)<1e-8
    forward=np.array([math.cos(a)*math.cos(b),-math.sin(b),math.sin(a)*math.cos(b)])
    side=np.array([-math.sin(a),0,math.cos(a)])
    ray=forward+(((2*k+1)/n-1)*side+(1-(2*j+1)/n)*np.cross(side,forward))/math.sqrt(3.)
    ray/=np.linalg.norm(ray)
    point=np.array([x-16384,y,z-16384])+ray*actual[j,k]
    tri=sim.output[:,:,:3].astype('f8')
    A,B,C=tri.transpose(1,0,2);N=np.cross(B-A,C-A)
    plane=abs(((point-A)*N).sum(1)/N[:,1])
    take=np.ones(len(tri),bool)
    for u,v in ((A,B),(B,C),(C,A)):
        take&=((v[:,0]-u[:,0])*(point[2]-u[:,2])-(v[:,2]-u[:,2])*(point[0]-u[:,0])>=-1e-6)
    index=int(np.argmin(np.where(take,plane,np.inf)));assert plane[index]<1e-6
    D=sim.draw;X=point[0]+16384;Z=point[2]+16384
    row=D[(D[:,0]<=X)&(X<D[:,0]+4*D[:,2])&(D[:,1]<=Z)&(Z<D[:,1]+4*D[:,2])][0]
    h=ground(row[4:29].reshape(5,5),(X-row[0])*2/row[2],(Z-row[1])*2/row[2])
    report=dict(route=rt,frame=i,pixel=[k,j],depthGrid=img['depth'][j,k],depthStream=actual[j,k],
        depthDelta=worst,point=point.tolist(),face=tri[index].tolist(),step=row[2],verticalGap=abs(point[1]-h),
        absNormalDotRay=abs(N[index]@ray/np.linalg.norm(N[index])))
    assert report['verticalGap']<=.0001
    print(report);dump(out/'grazing.json',report);sim.finish()
if __name__=='__main__':inspect(*map(Path,sys.argv[1:4]))
