"""Resolve thresholds, losses and readmission without the historical sampling interval."""
import run
from functools import lru_cache
from common import *
from schedule import finalist
from proof import Raster

if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4]);obs=Judge(src,work);raster=Raster(work)
    run.samples=lambda poses:range(len(poses))
    obs.reference=lru_cache(maxsize=2000)(obs.reference)
    for rt in ('start','turn','pressure','ridge','walk','valley','lap','high','long'):
        for s in ('view','axis','hull','belt'):
            group='main' if rt!='long' else 'long-'+('control' if s in ('view','axis') else 'candidate')
            if len(sys.argv)>4 and sys.argv[4] not in (group,rt):continue
            c=case(s,rt) if s in ('view','axis') else finalist(s,rt)
            dest=out/'dense'/(name(c)+'.json.gz')
            if dest.exists():continue
            checks=[]
            def observe(i,sim,judge,p,dom,old):
                if old:return
                depth=judge.last[0][:,:,1]
                err=raster.check(sim,p,dict(depth=depth,shown=depth>=0,hit=depth>=0))
                checks.append(err)
            result=run.run(src,work,c,obs,shots=observe)
            info={k:result[k] for k in ('events','score','errors','samples','config')}
            info['packed']=checks
            dump(dest,info)
