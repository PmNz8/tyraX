"""Run ready-on-EE and injected DVD controls with the same measurement ELF."""
import argparse,inspect,json,sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'stage2study'))
import run_cases
def main(a):
    s=inspect.getsource(run_cases.run_cases)
    src='        roots=[]'
    assert s.count(src)==1
    s=s.replace(src,'''        if case.get("warmGroup"):conf["QREADY.CFG"]="1"
'''+src)
    scope=dict(run_cases.__dict__);exec(compile(s,'ready-optical-runner','exec'),scope)
    a.strip=1;a.persist=0;a.frontier=1
    a.out.mkdir(parents=True,exist_ok=True)
    a.plan=a.out/'plan.json'
    a.plan.write_text(json.dumps([
       dict(name='ready',frames=8,rich=1,warmGroup=True),
       dict(name='cold',frames=8,rich=1),
       dict(name='fault',frames=720,rich=1,speed=40,delay=3,fail=7,crc=5)][:2 if a.ready_only else 3],indent=2))
    scope['run_cases'](a)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('stage1','repo','pack','elf','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--ready-only',action='store_true');main(p.parse_args())
