"""Verify fixed published quadtree IDs and actual framebuffer pairs."""
import argparse, csv, gzip, hashlib, importlib.util, json, struct
from pathlib import Path
import numpy as np
from PIL import Image

def main(a):
    spec=importlib.util.spec_from_file_location("frozen_vis",a.stage1/"visual/visual_suite.py")
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    a.out.mkdir(parents=True,exist_ok=True)
    tested={}; cuts={}
    for case in json.loads(a.plan.read_text()):
        label=case["name"];p=a.runs/label
        if not (p/"guest/payload.bin").exists():continue
        rgb,info=old.read_payload(p/"guest/payload.bin")
        mask=case["fixed"]-2
        expected={i for i in range(1,5) if not mask&(1<<(i-1))}
        for i in range(1,5):
            if mask&(1<<(i-1)):expected.update(range(4*i+1,4*i+5))
        wanted=sum(1<<n for n in expected)
        assert info["poseBits"]==case["poseWords"] and info["published"]==wanted,label
        assert info["submitted"] & ~wanted==0,label
        if case.get("noCull"):assert info["submitted"]==wanted,label
        tested[label]=info
        cuts[label]=rgb
        if not case.get("noCull"):
            Image.fromarray(rgb).save(a.out/(label+".png"))
    def diff(x,y):
        d=np.abs(x.astype(int)-y.astype(int))
        left=x[:,:,1]>x[:,:,2];right=y[:,:,1]>y[:,:,2]
        top=lambda a:np.where(a.any(axis=0),a.argmax(axis=0),len(a))
        delta=np.abs(top(left)-top(right))
        return dict(changedPixels=int(np.any(d,axis=2).sum()),meanChannel=float(d.mean()),maxChannel=int(d.max()),
                    leftOnlyGround=int((left&~right).sum()),rightOnlyGround=int((right&~left).sum()),
                    groundLeft=int(left.sum()),groundRight=int(right.sum()),skylineP95=float(np.percentile(delta,95)),skylineMax=int(delta.max()))
    results={"cases":tested,"cull":{},"listStrip":{},"pop":{}}
    for l,image in cuts.items():
        if l.endswith("-on") and l[:-2]+"off" in cuts:results["cull"][l]=diff(image,cuts[l[:-2]+"off"])
        if "-list-on" in l and l.replace("-list-on","-strip-on") in cuts:
            results["listStrip"][l]=diff(image,cuts[l.replace("-list-on","-strip-on")])
    for rep in ("list","strip"):
        a1=f"EDGE_COARSE-{rep}-on";b1=f"EDGE_VISIBLE-{rep}-on"
        if a1 in cuts and b1 in cuts:results["pop"][rep]=diff(cuts[a1],cuts[b1])
    if "POP-before" in cuts and "POP-after" in cuts:results["pop"]["legacy87to88"]=diff(cuts["POP-before"],cuts["POP-after"])
    (a.out/"comparisons.json").write_text(json.dumps(results,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("stage1","runs","out","plan"):p.add_argument("--"+n,type=Path,required=True)
    main(p.parse_args())

