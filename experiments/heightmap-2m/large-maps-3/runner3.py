"""Campaign entry point. Empty sky has no ratio, and still has a service tick."""
from qualify import *
import qualify as engine
from contact import Contact
def ties(c):
    return not c['model'] and (c['route']=='exchange' or (c['route']=='ridge' and c['io']=='slow'))
class Sky(Inspection):
    def see(self,obs,sim,p,t,n=48):
        # A plain mapping can accept None. Counter.update adds its arguments to zero.
        view={}
        view['gap']=t['gap']
        q,img=super().see(obs,sim,p,view,n)
        for k,value in view.items():t[k]=value
        return q,img
def identity(c,ref):
    base=key(c,ref)
    if ties(c):return digest(base,sha(HERE/'contact.py'),sha(HERE/'runner3.py'),'stream-witness-1')
    return digest(base,sha(HERE/'runner3.py'),'sky-null-1') if c['route']=='edge' else base
def execute(src,work,out,arm,rt,kw):
    engine.Inspection=Sky if rt=='edge' else Contact if ties(variant(arm,rt,**kw)) else Inspection
    engine.key=identity
    return engine.qualify(src,work,out,arm,rt,kw)
if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4])
    args=sys.argv[4:]
    if args and args[0]=='one':
        print(execute(src,work,out,args[1],args[2],json.loads(args[3]) if len(args)>3 else {}))
    else:
        jobs=[(a,r,k)for r,k in matrix3() for a in ARMS if not args or r in args]
        with ProcessPoolExecutor(4 if args else 6) as pool:
            futures=[pool.submit(execute,src,work,out,*j)for j in jobs]
            for f in as_completed(futures):print(f.result(),flush=True)
