"""Independent adversarial checks separate from the scored routes."""
from simulation import *
from observe import mesh
from routes import bake
from pages import sha

def brute(obs):
    """Cross-check the DDA against direct, unordered ray/triangle intersections."""
    heights=np.random.default_rng(42193).uniform(-4,8,(17,17)).astype('<f4')
    z,x=np.indices(heights.shape)
    xyz=np.stack([x*2,heights,z*2],axis=2)
    faces=[]
    for z in range(16):
        for x in range(16):
            (a,b),(c,d)=xyz[z:z+2,x:x+2]
            faces.extend(((a,b,c),(b,d,c)))
    a,b,c=np.array(faces).transpose(1,0,2);e=b-a;f=c-a
    hits=rays=0;worst=0.
    for yaw in [.1,1.52,3.8,5.25]:
        pose=(15.25,18.55,9.,yaw,.46,15.,0,0,32)
        n=14
        depth=obs.trace(heights,pose,n)[0][:,:,1]
        start=np.array([pose[0],pose[2],pose[1]])
        forward=np.array([math.cos(yaw),0,math.sin(yaw)])
        right=np.array([-math.sin(yaw),0,math.cos(yaw)])
        up=np.array([0,1,0])
        center=forward*math.cos(pose[4])-up*math.sin(pose[4])
        vertical=np.cross(right,center)
        rel=start-a;q=np.cross(rel,e)
        for j in range(n):
            for i in range(n):
                ray=center+math.tan(math.pi/6)*(((2*i+1)/n-1)*right+(1-(2*j+1)/n)*vertical)
                ray/=np.linalg.norm(ray)
                pv=np.cross(ray,f);inv=1/np.sum(e*pv,axis=1)
                u=np.sum(rel*pv,axis=1)*inv;v=(q@ray)*inv;t=np.sum(f*q,axis=1)*inv
                valid=(u>=0)&(v>=0)&(u+v<=1)&(t>=.1)&(t*math.hypot(ray[0],ray[2])<=15)
                rays+=1
                assert valid.any()==(depth[j,i]>=0)
                if valid.any():
                    hits+=1;worst=max(worst,abs(float(depth[j,i]-t[valid].min())))
    assert 0<hits<rays and worst<.0001
    return dict(rays=rays,hits=hits,maxDepthError=worst,triangles=len(faces))

def checks(root,obs):
    out={'H2':obs.check(),'brute':brute(obs)}
    # A reset while the very same page remains requested must discard the first request.
    A=(0,12,17);B=(0,14,21);C=(0,15,20)
    m=Media(root,32,'slow',{'pages':2})
    s=Counter();m.service(0,[A],set(),s);assert not m.cache
    m.service(1,[A],set(),s,True)
    m.service(20,[A],set(),s);assert not m.cache and s['lateDrops']==1
    m.service(40,[A],set(),s);assert A in m.cache
    tag=m.cache[A][0];seq=m.wanted[A][1]
    m.install(A,(0,m.epoch,seq-1,8192,0),41*STEP,s)
    assert m.cache[A][0] is tag and s['lateDrops']==2
    assert m.collision(30,40) is None
    m.f.close()
    out['staleAndMissing']=dict(rejected=s['lateDrops'],missingWait=True,sameKeyPreserved=True)
    m=Media(root,32,'ideal',{'pages':2})
    s=Counter();m.service(0,[A,B],set(),s)
    m.service(1,[C,B],{A,B},s);assert C not in m.cache
    m.service(2,[C,B],{B},s);assert set(m.cache)=={C,B}
    m.service(3,[A,B],{B},s);assert set(m.cache)=={A,B} and s['reloaded']==1
    m.f.close();out['pinEvictReload']=dict(evictions=s['evicted'],reloads=s['reloaded'],protected=True)
    # Verify all 7 phases of the offline pyramid, native tile containment and edge coordinates.
    for p in (32,64):
        m=Media(root,p,'ideal',{'pages':6});count=0
        assert np.array_equal(m.base,obs.src[::128,::128])
        for l,level in enumerate(m.meta):
            v=level['dim']-1
            for i,j in {(0,0),(v,v),(v,0),(0,v),(v//2,v//2),(v//3,v*2//3)}:
                x=i*p;z=j*p;a=m.fetch((l,i,j));h=obs.src[::1<<l,::1<<l][z:z+p+1,x:x+p+1]
                assert np.array_equal(a,h);count+=a.size
        for f,(x,z) in enumerate([(0,0),(32768,32768),(0,32768),(32768,0),(p*2,p*2),(p*2-.25,p*2+.125)]):
            from routes import ground
            m.service(f,[native(x,z,p)],set(),Counter())
            assert abs(m.collision(x,z)-ground(obs.src,x,z))<1e-4
        m.f.close();out['sampledSource'+str(p)]=count
    # Hold a fixed pose through 8-step publication, then a 180 degree turn and return.
    # Check every displayed version including frames not used by the main quality estimator.
    pose=bake(obs.src,'pressure')[0];sequence=[];ma=gap=drift=0.;last=None;points=0
    sim=Simulation(root,dict(p=64,tri=12288,ram=6291456,radius=4096,io='disc',route='check',strategy='view'),(0,0,32768))
    for f in range(330):
        t=list(pose);t[4]=180 if 110<=f<220 else 0
        stat=sim.update(f,t)
        draw=mesh(sim.tiles,sim.grids,sim.media.base)
        check=obs.compare(draw,t,4096,sim.domain)[0]
        gap=max(gap,check['edgeMax']);points+=int(check['edgePoints'])
        for k,(g,mask) in sim.grids.items():
            a,parent=sim.raw[k]
            assert np.array_equal(g[mask],a[mask])
            assert (g>=np.minimum(a,parent)-.0001).all() and (g<=np.maximum(a,parent)+.0001).all()
            ma=max(ma,float(abs(g-parent).max()))
            if last and k in last:drift=max(drift,float(abs(g-last[k]).max()))
        last={k:g for k,(g,_) in sim.grids.items()}
        if f%110>=100:
            assert not stat['transition'] and not stat['prepared'] and not stat['pendingSurface']
            sequence.append(draw.tobytes())
    assert len(set(sequence[:10]+sequence[-10:]))==len(set(sequence[10:-10]))==1
    sim.finish()
    out['reversal']=dict(frames=330,edgePoints=points,maxEdge=gap,stableEnds=30,bitExactReturn=True,
        maximumParentResidual=ma,maximumSingleUpdatePerRetainedGrid=drift)
    # Verify the diagonal prolongation independently from direct reconstruction.
    a=obs.src[9840:9849,6652:6661].copy()
    from routes import ground
    nativeGrid,parent=prepare(a)
    err=max(abs(float(parent[z,x])-ground(a[::2,::2],x,z)) for z in range(9) for x in range(9))
    assert err<1e-4
    out['parentError']=err
    print(json.dumps(out,indent=2))
    return out
