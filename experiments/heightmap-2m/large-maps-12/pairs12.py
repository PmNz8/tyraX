"""Compare corresponding camera poses, budgets and effective published keys plus phase."""
from lab12 import *
import numpy as np
from collections import Counter
import math
def compare(left,right,name):
    ma,_,aa=read(RESULTS/left/name);mb,_,bb=read(RESULTS/right/name)
    assert ma["prepare"]==mb["prepare"]
    def section(a,b):
        if not a or not b:return None
        counts=Counter();maxima=Counter();paired=0;cuts=0;equalWorld=0
        for r,s in zip(a,b):
            assert r["k"]==s["k"]
            paired+=1
            for key in ["tri","n","submitted","actors","decor","materials","clip","sample","reason","resident","done","start"]:
                counts[key]+=r[key]!=s[key]
            for key in ["px","pz","x","z","eye","h","actualHeight","actorY","yaw","pitch","heading","moved"]:
                maxima[key]=max(maxima[key],abs(r[key]-s[key]))
            if "active" not in r or "active" not in s:continue
            cuts+=1
            v=r["active"];w=s["active"]
            same=np.array_equal(v[np.argsort(v[:,0])],w[np.argsort(w[:,0])])
            counts["publishedKeysOrPhase"]+=not same
            counts["plan"]+=not np.array_equal(r["plan"],s["plan"])
            equalWorld+=bool(same and r["tri"]==s["tri"] and all(r[k]==s[k] for k in ["x","z","eye","yaw","pitch","clip","sample"]))
        return dict(frames=[len(a),len(b)],paired=paired,withBothCuts=cuts,equalCutPoseTriangles=equalWorld,
                    differences=dict(counts),maximumDifference=dict(maxima))
    k=ma["prepare"]
    return dict(control=left,finalist=right,warmup=section(aa[:k],bb[:k]),controlled=section(aa[k:],bb[k:]))
def main():
    reports={}
    for p in (RESULTS/"B").glob("*/summary.json"):
        name=p.parent.name
        if name.startswith(("slope","ridge","border")):left="sourceA"
        else:left="A"
        if (RESULTS/left/name/"summary.json").exists():reports[name]=compare(left,"B",name)
    save(RESULTS/"correspondence.json",reports)
if __name__=="__main__":main()
