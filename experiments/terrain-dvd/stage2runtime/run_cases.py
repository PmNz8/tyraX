"""Run regular terrain configurations with the verified Stage 1 optical harness."""
from pathlib import Path
import argparse
import importlib.util
import sys
import types
def run(args):
    runner=(args.kit/"study/run_matrix.py").read_text(encoding="utf-8")
    old='("speed",0),("badCrc",-1))]'
    new='("speed",0),("badCrc",-1),("strip",0),("stabilize",0),("frontier",1),("fixedCut",0))]'
    if runner.count(old)!=1:raise ValueError("Unexpected Stage 1 matrix option list")
    runner=runner.replace(old,new).replace('kit/"disc/build_disc.py"','cached_writer,"--kit",kit')
    module=types.ModuleType("regular_matrix")
    module.cached_writer=Path(__file__).resolve().with_name("disc_cached.py")
    exec(compile(runner,"run_matrix.py","exec"),module.__dict__)
    module.main(args)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("kit","repo","pack","elf","out","plan","cache"):
        p.add_argument("--"+name,type=Path,required=True)
    run(p.parse_args())

