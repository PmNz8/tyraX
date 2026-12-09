"""Independent stationary diagnostic at the low spawn that began below the coarse field."""
from bench import *
def diagnose(root,out):
    obs=Observer(root)
    pose=list(bake(obs.src,'high')[0]);pose[6:8]=(0.,0.)
    results=[]
    for strategy in ('view','axis'):
        for i in (0,2):
            c=case(strategy,64,t=i,b=i,route='high')
            sim=Simulation(root,c,domain(32768));rows=[]
            for frame in range(181):
                s=sim.update(frame,pose)
                draw=mesh(sim.tiles,sim.grids,sim.media.base)
                a,_,_=obs.compare(draw,pose,4096,sim.domain)
                eye=pose[2];err=None
                # A direct point sample on the displayed patch under the camera.
                from routes import ground
                for leaf in draw:
                    x,z,spacing=map(float,leaf[:3])
                    if x<=pose[0]<x+spacing*4 and z<=pose[1]<z+spacing*4:
                        H=ground(leaf[4:29].reshape(5,5),(pose[0]-x)*2/spacing,(pose[1]-z)*2/spacing)
                        err=H-(eye-pose[3]);break
                assert err is not None and abs(a['below']-max(0.,err-pose[3]))<1e-4
                collision=sim.collision is not None
                if collision:assert abs(sim.collision-(eye-pose[3]))<=.0001
                rows.append(dict(frame=frame,offset=err,clearance=pose[3]-err,collision=collision,
                    credit=float(a['credit']/a['hits']),settled=bool(not s['transition'] and not s['pendingSurface']),
                    bytes=s['bytes'],resident=s['resident']))
            def stable(fn):
                bad=[j for j,t in enumerate(rows) if not fn(t)]
                return 0 if not bad else None if bad[-1]==len(rows)-1 else bad[-1]+1
            safe=lambda a:a['collision'] and abs(a['offset'])<=.25 and a['clearance']>=.1
            rec=dict(config=c,rows=rows,tail=sim.finish(),
                clear=stable(lambda a:a['clearance']>=.1),collision=stable(lambda a:a['collision']),
                agrees=stable(safe),ready=stable(lambda a:safe(a) and a['credit']>=.95),
                settled=stable(lambda a:a['settled']))
            print(strategy,i,{k:v for k,v in rec.items() if isinstance(v,(int,type(None)))},rows[-1])
            results.append(rec)
    dump(out/'admission.json.gz',results)
if __name__=='__main__':diagnose(Path(sys.argv[1]),Path(sys.argv[2]))
