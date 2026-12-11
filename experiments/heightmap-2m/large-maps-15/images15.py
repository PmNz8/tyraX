"""Write lossless per-ray classes at the two worst matched interior cameras."""
from lab15 import *
from metrics7 import bank
from quality7 import q
from PIL import Image,ImageDraw,ImageFont
import json

palette=np.array([[45,52,61],[215,226,222],[222,91,67],[242,175,59],[111,111,225],[64,165,204],[163,68,155]],dtype="u1")
labels=["no master hit","meets G95","LOD spacing","height error","source missing","budget","morph"]
def run():
    label="interiorband-q1_10_1_3";arms=("A14x","bx15")
    sims={a:q.host(base.lab.SRC,base.lab.HOST) for a in arms}
    data={a:read(RESULTS/a/label)[2] for a in arms}
    worst=[load(RESULTS/"quality13"/a/(label+".json"))["frames"]["shown"]["worst"][0] for a in arms]
    offsets=[next(r["k"] for r in data[a] if not r["screen"]&1) for a in arms]
    offsets=[k-off for k,off in zip(worst,offsets)];folder=OUT/(TAG+"_GS");folder.mkdir(exist_ok=True)
    sheet=Image.new("RGB",(640,433),(26,32,39));d=ImageDraw.Draw(sheet);notes=[]
    for col,a in enumerate(arms):
        sim=sims[a];rows=data[a]
        eye0=next(r["k"] for r in rows if not r["screen"]&1);slots={}
        sample={eye0+off:i for i,off in enumerate(offsets)}
        for r in rows:
            if r["done"]!=NONE:slots[r["slot"]]=q.triple(r["done"])
            if r["k"] not in sample:continue
            sim.media.cache=set(slots.values());q.rebuild(sim,r,None)
            pose=tuple(r[k] for k in "x z eye h yaw pitch vx vz".split())+("",)
            _,_,im=sim.obs.assess(sim.draw,pose,4096,sim.domain,sim.media.cache,48)
            ref=im["reference"];hit=im["hit"];step=im["step"];bins=np.asarray(q.CFG["visible"]["maxStepByDistance"])
            limit=bins[np.searchsorted(bins[:,0],ref),1]
            geom=hit&(step!=0)&(abs(step)<=limit)&im["available"]&im["shown"]&(im["vertical"]<=np.maximum(.25,.008*ref))
            miss=hit&~geom;missing=miss&~im["available"];budget=np.zeros_like(hit)
            if r["pressure"] and miss.any():
                full=sim.full[:sim.lib.uncut(sim.full.ctypes.data)];_,_,ii=sim.obs.assess(full,pose,4096,sim.domain,sim.media.cache,48)
                budget=miss&~missing&ii["credit"]
            other=miss&~missing&~budget
            classes=np.zeros(hit.shape,"u1");classes[geom]=1;classes[other]=3;classes[other&(step<0)]=6;classes[other&(abs(step)>limit)]=2
            classes[budget]=5;classes[missing]=4
            i=sample[r["k"]];img=Image.fromarray(palette[classes]);x=40+col*300;y=28+i*192
            sheet.paste(img.resize((168,168),Image.Resampling.NEAREST),(x,y))
            title=("A14" if col==0 else "B15")+f"  k={r['k']}   {geom.sum()}/{hit.sum()}"
            d.text((x,y-16),title,fill=(245,247,247))
            notes.append(dict(arm=a,k=r["k"],hits=int(hit.sum()),good=int(geom.sum()),counts=np.bincount(classes.ravel(),minlength=7).tolist(),pose=pose[:8]))
    for j in (1,2,3,4,5,6):
        x=6+(j-1)*104;d.rectangle((x,414,x+9,423),fill=tuple(palette[j]));d.text((x+12,412),labels[j],fill=(245,247,247))
    p=folder/"interiorband-G95.png";sheet.save(p)
    save(RESULTS/"images15.json",dict(image=digest(p),labels=labels,views=notes))
if __name__=="__main__":run()
