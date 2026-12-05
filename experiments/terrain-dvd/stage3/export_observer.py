"""Apply the sparse observer composition and retain the exact build overlay without recompiling."""
import argparse,inspect,sys,shutil
from pathlib import Path
def main(a):
    sys.path.insert(0,str(a.scripts))
    import build_cache
    code=inspect.getsource(build_cache.main)
    mark='        a.src=dst'
    assert code.count(mark)==1
    code=code.split(mark)[0]+'        shutil.copytree(dst,a.out,dirs_exist_ok=True)\n'
    scope=dict(build_cache.__dict__);exec(compile(code,'export_sparse_overlay','exec'),scope)
    a.pace_loop=False;scope['main'](a)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('scripts','kit','library','src','out'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
