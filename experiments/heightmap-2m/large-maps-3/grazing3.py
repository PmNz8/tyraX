"""Separate depth at a tangent from the vertical displacement at the actual stream hit."""
from reduce3 import *
def detect(src,work,out,arm,case,i,target,obs):
    c=read(out/'raw'/(case+'.json.gz'))['config']
    ps=obs.bind(c['route'],c['radius'],c['world'])
    sim=Run(src,work,c)
    for k,p in enumerate(ps[:i+1]):sim.update(k,p,False)
    q,v,img=obs.assess(sim.draw,p,c['radius'],sim.domain,sim.media.cache)
    n=48;actual=np.zeros((n,n),'f8')
    x,z,y,_,a,b,*_=p;a,b=np.radians([a,b])
    cam=np.array([x,z,y,a,b,c['radius']],'f8')
    assert not Raster(work/'control').lib.inspect(sim.output.ctypes.data,len(sim.output),cam.ctypes.data,n,actual.ctypes.data)
    delta=abs(img['depth']-actual)*img['shown']
    j,k=np.unravel_index(delta.argmax(),delta.shape)
    assert abs(delta[j,k]-target)<1e-8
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
    report=dict(case=case,frame=i,pixel=[k,j],depthGrid=img['depth'][j,k],depthStream=actual[j,k],
        depthDelta=target,point=point.tolist(),face=tri[index].tolist(),step=row[2],verticalGap=abs(point[1]-h),
        absNormalDotRay=abs(N[index]@ray/np.linalg.norm(N[index])))
    assert report['verticalGap']<=.0001
    sim.finish()
    return report
def worst(src,work,out):
    info=read(out/'metrics.json.gz')['cases'];obs=Atlas(src,work);answer={}
    for arm in ARMS:
        value,name,i=max((z['metrics']['streammaxDepth'][6],name,z['metrics']['streammaxDepth'][7])
            for name,z in info.items() if name.startswith(arm+'-') and '-cap' not in name)
        answer[arm]=detect(src,work,out,arm,name,i,value,obs)
        print(arm,name,i,value,answer[arm]['verticalGap'],flush=True)
    dump(out/'tangent.json',answer)
if __name__=='__main__':worst(*map(Path,sys.argv[1:4]))
