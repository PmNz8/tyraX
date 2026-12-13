"""Replay the preserved C17c post-budget witnesses against stage 18. No guest launch."""
import collections
from types import FunctionType
from paths18 import *
import streamcheck17 as replay
import campaign18 as runs
from score18 import OUT,csvfile

def bind(function,**overrides):
    names={**function.__globals__,**overrides}
    return FunctionType(function.__code__,names,function.__name__,function.__defaults__,function.__closure__)

def capture_at(folder):
    # The original reader resolves the town catalogue by arm name. Keep
    # both the caller and the companion reader local to their input tree.
    world=bind(replay.companion.__globals__['world_for'],RESULTS=folder)
    companion=bind(replay.companion,RESULTS=folder,world_for=world)
    return bind(replay.captured,RESULTS=folder,companion=companion)

def join(before):
    source=before/'boundTopology16.json'
    binding=doc(source)
    controls=capture_at(before)
    candidates=capture_at(RESULTS)
    for n in ('models.json','catalogues/anchored.json'):
        assert entry(before/n)==entry(RESULTS/n)
    totals={k:collections.Counter() for k in ('sameStep','firstMotion')}
    report={};links=[]
    for arm,target in runs.WITNESS.items():
        labels=sorted(tag.split('/')[1] for tag in binding if tag.startswith(arm+'/'))
        for label in labels:
            l=runs.legacy(label)
            a,b=before/arm/label,RESULTS/target/l
            old,new=doc(a/'run.json'),doc(b/'run.json')
            for k in ('application','profile','gs','config','bios','cpu','speed'):
                assert old[k]==new[k],(arm,label,k)
            for path,job in ((a,old),(b,new)):
                assert doc(path.parent/'build.json')['elf']==job['elf']
            checks=doc(RESULTS/'bind18'/target/(l+'.json'))
            left,first,details=controls(arm,label,binding)
            right,second,new_details=candidates(target,l,{target+'/'+l:checks})
            tag=arm+'/'+label
            rec=dict(arm=target,test=l,parent=details,treatment=new_details)
            for key,delta in (('sameStep',0),('firstMotion',second-first)):
                v=replay.compare(left,right,delta)
                totals[key].update(v['counts'])
                for i,j,strict,pressure,n,pose in v['pairs']:
                    links.append(dict(group=key,reference=arm,label=label,arm=target,test=l,k=i,peer=j,
                                      pressure=pressure,triangles=n,pose=pose,strict=strict,
                                      sameGrid=int(left[i][1]==right[j][1]),sameOrder=int(left[i][2]==right[j][2])))
                rec[key]=v
            report[tag]=rec
            print(tag,rec['sameStep']['counts'].get('withPose',0),flush=True)
    assert len(report)==34
    csvfile('positions',links)
    save(OUT/'positions.json',dict(source=entry(source),totals=totals,tests=report))
    for k,v in totals.items():print(k,dict(v))

if __name__=='__main__':join(Path(sys.argv[1]).resolve())
