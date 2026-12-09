"""Short fixed screens, separate from the decision set."""
from runtime4 import Candidate,HOME
from runner3 import *
import build4
def trial(arm,rt,**kw):
    c=variant('F1',rt,**kw)
    return dict(c,boost=arm in ('quick','both'),predict=arm in ('probe','both'))
def screen(src,work,out):
    info=dict(code=build4.sources(),pilot=sha(HOME/'pilot.py'),cases={})
    assert info['code']==(work/'c1/source.txt').read_text()
    for rt,stop,cap in [('lap',73,7168),('exchange',82,7168),('turn',80,7168),('ridge',80,7168),('high',90,7168),
                       ('edge',161,7168),('walk',70,3000),('turn',88,4500),('turn',88,3000),('descent',275,7168)]:
        obs=Atlas(src,work);ps=obs.bind(rt,4096,32768)
        arms=['probe','quick','both'] if rt in ('lap','exchange','turn','ridge','high') and cap==7168 else ['both']
        for arm in arms:
            c=trial(arm,rt,cap=cap);sim=Candidate(src,work,c);see=Sky(work);rows=[]
            for i,p in enumerate(ps[:stop]):
                t=sim.update(i,p);q,img=see.see(obs,sim,p,t)
                rows.append(t)
            sim.finish()
            name=spool(arm,c)
            info['cases'][name]=dict(config=c,trace=cols(rows),reference=obs.refid,events=windows(ps[:stop],rows))
            print(name,'gate',[i for i,t in enumerate(rows) if t['gate']],'block',sum(t['unsafe'] for t in rows),
                'relapse',sum(t['relapse'] for t in rows),'quality',[round((t['ratio'] or 0)*100,2) for t in rows[30::120]],
                'peak delta',round(max(t['motion'] for t in rows),2),'over',sum(t['discarded']>0 for t in rows),flush=True)
            dump(out/'pilots.json.gz',info)
if __name__=='__main__':screen(*map(Path,sys.argv[1:4]))
