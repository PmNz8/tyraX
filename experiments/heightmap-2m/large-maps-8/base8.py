"""Bind the immutable stage 7 readers to a separate experiment directory."""
import os,sys,math,json,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent
SEVEN=D.parent/'large-maps-7'
OLD=D.parent/'large-maps-6'
sys.path.insert(0,str(SEVEN))
R=D/'results'
os.environ['H7_RESULTS']=str(R)
from preflight import save,base
import run7 as runner,metrics7 as metrics,quality7 as quality
from trace7 import read,summary,MS,NONE,np
runner.D=metrics.D=D
length=640+48*math.pi
speeds=[20,40,76,120]
for i,v in enumerate(speeds):
    runner.CASES['speed'+str(v)]=(11+i,7168,1,math.ceil(length*60/v)+220,180,0)
runner.CASES.update(pivot=(15,7168,1,180,180,0),blind=(16,7168,1,845,180,0))
def events(arm,name):
    tag=name.split('-')[0]
    if tag=='pivot':quality.q.EVENTS[tag]=[0,45,90]
    elif tag=='blind' or tag.startswith('speed'):
        m,_,rows=read(R/arm/name)
        travel=76 if tag=='blind' else int(tag[5:])
        dist=0
        points=[0,160,240,320,320+24*math.pi,length-320,length-240,length-160]
        steps=[]
        for r in rows[m['prepare']:]:
            if points and dist>=points[0]:
                points.pop(0)
                steps.append(r['i'])
            if r['moved']:dist+=travel*r['dt']
        quality.q.EVENTS[tag]=steps
    elif tag in ('gsFlight','gsRestore'):
        quality.q.EVENTS[tag]=quality.q.EVENTS['flight-1' if tag=='gsFlight' else 'pressure']
def quality_run(src,host,arm,kind,names):
    for name in names:
        events(arm,name)
        quality.sample(src,host,arm,name,kind)
if __name__=='__main__':
    args=sys.argv[2:]
    if sys.argv[1]=='run':runner.execute(Path(args[0]).resolve(),Path(args[1]).resolve(),args[2],args[3:])
    elif sys.argv[1]=='quality':quality_run(Path(args[0]),Path(args[1]),args[2],args[3],args[4:])
    else:raise ValueError(sys.argv[1])
