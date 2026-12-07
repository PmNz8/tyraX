"""Build the sparse high-water observer and charge the new planner symbols."""
import argparse,subprocess,sys
from pathlib import Path
from compose4 import once
def main(a):
    base=Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable,'-B',base/'stage3/ram3.py','--overlay',a.overlay,'--out',a.out,'--variant',a.variant],check=True)
    d=a.out/'stage2ram';p=d/'ledger.py';s=p.read_text()
    s=s.replace('"regular_dvd::","terrain_scheduler::"','"regular_dvd::","terrain_scheduler::","planner_counts::"')
    assert s.count('"planner_counts::"')==2
    p.write_text(s,encoding='utf8',newline='\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--variant',required=True);main(p.parse_args())
