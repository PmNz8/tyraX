"""Replay a small self-contained diagnostic slice without an atlas on disk."""
from reduce3 import *
from runner3 import Sky
def check(src,work,out):
    info=read(out/'metrics.json.gz')
    assert not info['partial'] and info['code']==sourceid()
    obs=Judge(src,work/'control')
    for arm,rt,kw,at in [('B1','turn',{},[30,150,270]),('B21','turn',{},[30,150,270]),
          ('F20','arc',dict(delay=True),[7,37,44,90]),('F1','pressure',{},[30,210]),
          ('F21','edge',dict(cap=3000),[30,119,150]),('F1','descent',{},[30,150,270])]:
        rec=pull(out,arm,rt,**kw);c=rec['config'];tape=rec['trace'];sim=Run(src,work,c)
        assert sim.mem==rec['memory']
        camera=route(rt,obs.src)
        for i,p in enumerate(camera[:max(at)+1]):
            t=sim.update(i,p)
            for k,value in t.items():
                if not k.endswith('Ns'):assert value==(tape[k][i] if k in tape else 0),(rt,i,k,value,tape.get(k,[None])[i])
            if i in at:
                q,img=Sky(work).see(obs,sim,p,t)
                for k in ('hits','credit','incomplete','tooCoarse','ratio','streammaxDepth','streammissing','edgeMax'):
                    assert t[k]==tape[k][i],(arm,i,k)
                grid_check(sim)
        sim.finish()
        print('Matched',spool(arm,c),len(at),'views and',max(at)+1,'service ticks',flush=True)
if __name__=='__main__':check(*map(Path,sys.argv[1:4]))
