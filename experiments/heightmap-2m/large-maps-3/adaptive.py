"""Separate causal probe. A near active support may force the entire skipped tick."""
from qualify import *
def override(sim,p):
    x,z=p[:2]
    for count,((e,i,j),phase) in enumerate(sim.logical.items(),1):
        if phase==16:continue
        side=4<<e
        dx=max(0,i*side-x,x-(i+1)*side)
        dz=max(0,j*side-z,z-(j+1)*side)
        if dx*dx+dz*dz<=32*32:return count,True
    return len(sim.logical),False
def probe(src,work,out):
    obs=Atlas(src,work)
    for rt,n in [('turn',318),('ridge',360),('start',72),('arc',140),('walk',120),('high',160)]:
        poses=obs.bind(rt,4096,32768)
        for arm in ('B20','B21'):
            c=variant(arm,rt);sim=Run(src,work,c);observer=Inspection(work);rows=[]
            nominal=c['offset']
            for i,p in enumerate(poses[:n]):
                count,extra=override(sim,p) if i%2!=nominal else (0,False)
                c['offset']=i%2 if extra else nominal
                t=sim.update(i,p);t['distanceTests']=count;t['override']=int(extra)
                observer.see(obs,sim,p,t)
                rows.append(t)
            c['offset']=nominal
            sim.finish()
            result=dict(config=c,id=digest(key(c,obs.refid),sha(HERE/'adaptive.py'),n),trace=cols(rows),
                        memory=sim.mem,events=windows(poses[:n],rows))
            dump(out/'adaptive'/(arm+'-'+rt+'.json.gz'),result)
            print(rt,arm,sum(t['override'] for t in rows),sum(t['blendVertices'] for t in rows),max(t['closeMax'] for t in rows),flush=True)
if __name__=='__main__':probe(*map(Path,sys.argv[1:4]))
