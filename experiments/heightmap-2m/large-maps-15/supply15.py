"""Count installations observed in a published cut before their own generation is evicted."""
from collections import Counter
import gzip
import json
from lab15 import *
from metrics7 import bank

def run():
    output={}
    for arm in ("A14","B15","terrainA","terrainB","ax15","A14x","bx15","tripA","tripB","returnA","returnB"):
        for p in (RESULTS/arm).glob("*/summary.json"):
            name=p.parent.name
            if "-film_" in name or "-tune_" in name or "-pilot" in name or not (p.parent/"H6.bin.gz").exists():continue
            rays=RESULTS/"rays"/arm/(name+".json.gz")
            if not rays.exists():continue
            meta,_,rows=read(p.parent);pool={};installed=[];admission=[];revealed=False;relatches=[];missingCuts=0;last=True
            previous=None;planBank=set()
            for r in rows:
                panel=bool(r["screen"]&1);k=r["k"]
                if r["done"]!=NONE:
                    evt=dict(page=r["done"],slot=r["slot"],generation=r["generation"],installed=k,firstPublished=None,lastSeen=None)
                    old=pool.get(r["slot"])
                    if old is not None:assert old["page"]==r["evicted"]
                    pool[r["slot"]]=evt;installed.append(evt)
                if "active" in r:
                    active=r["active"][:,0].tobytes()
                    if active!=previous:
                        planBank={bank(int(v)) for v in r["active"][:,0]};previous=active
                    for e in pool.values():
                        if e["page"] in planBank:
                            if e["firstPublished"] is None:e["firstPublished"]=k
                            e["lastSeen"]=k
                else:missingCuts+=1
                if k>=meta["prepare"] and not panel and r["asked"]>0 and not r["moved"]:
                    admission.append([k,r["reason"],r["asked"],r["px"],r["pz"]])
                if revealed and panel and not last:relatches.append(k)
                if not panel:revealed=True
                last=panel
            rr=json.loads(gzip.decompress(rays.read_bytes()))
            shown=[r for r in rr if r["k"]>=meta["prepare"] and not r["panel"]]
            sourceMiss=sum(r["causes"][0] for r in shown);hits=sum(r["hits"] for r in shown)
            useful=sum(e["firstPublished"] is not None for e in installed)
            output[arm+"/"+name]=dict(installations=len(installed),seenInPublishedCut=useful,unobservedFrames=missingCuts,
                 usefulFraction=useful/len(installed) if installed else None,sourceReady=hits-sourceMiss,hits=hits,admission=admission,
                 relatches=relatches,lastFrame=rows[-1]["k"],initialReveal=next((r["k"] for r in rows if not r["screen"]&1),None))
    save(RESULTS/"supply15.json",output)
if __name__=="__main__":run()
