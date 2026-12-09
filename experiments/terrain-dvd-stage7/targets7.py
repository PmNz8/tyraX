"""Use Stage 6 actual-pose targets. Cache only camera-independent topology and repeated poses."""
from pathlib import Path
from functools import lru_cache
import sys
import argparse
from read7 import unpack
import spatial
from restart import load_targets


class CachedOracle(spatial.Oracle):
    def owner(self,cut):
        return self._owner(frozenset(cut))

    @lru_cache(maxsize=4096)
    def _owner(self,ids):
        return super().owner(ids)

    def masks(self,cut):
        return self._masks(frozenset(cut))

    @lru_cache(maxsize=8192)
    def _masks(self,ids):
        return super().masks(ids)

    def closure(self,cut,i,owner):
        return self._closure(frozenset(cut),i)

    @lru_cache(maxsize=8192)
    def _closure(self,ids,i):
        return super().closure(set(ids),i,self.owner(ids))

    def plan(self,cam,keep,*args):
        if not hasattr(self,"solutions"):self.solutions={}
        key=cam.eye.tobytes(),cam.planes.tobytes(),cam.offset.tobytes(),keep,args
        if key not in self.solutions:
            self.solutions[key]=super().plan(cam,keep,*args)
        return self.solutions[key]


def solve(work,rows):
    spatial.Oracle=CachedOracle
    return spatial.targets(work,rows)


if __name__=="__main__":
    for label in sys.argv[2:]:
        work=Path(sys.argv[1])
        case=work/"runs"/label/label.split("-")[1]
        h,rows,*_=unpack(case)
        path=solve(work,rows)
        assert len(load_targets(path))==h["count"]
        print(label,path.name,flush=True)
