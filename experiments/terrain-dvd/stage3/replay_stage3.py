"""Run a serial, clean cold-boot campaign for one measured candidate."""
import argparse,json,subprocess,sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'stage2study'))
from run_cases import run_cases

def main(a):
    a.out.mkdir(exist_ok=True,parents=True);a.strip=1;a.persist=0;a.frontier=1
    cases=[]
    for repeat in range(1,(3 if a.full else 1)+1):
        for name,options in [('legacy',dict(frames=9780 if a.full else 2010,route=1)),
                             ('central',dict(frames=8220,route=0)),('pace20',dict(frames=1500,speed=20,paced=True)),('pace40',dict(frames=1500,speed=40,paced=True))]:
            if not a.full and name=='central':continue
            cases.append(dict(name=f'{name}-{repeat}',**options))
    a.plan=a.out/'plan.json';a.plan.write_text(json.dumps(cases,indent=2))
    run_cases(a)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('repo','stage1','pack','elf','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--full',action='store_true');main(p.parse_args())
