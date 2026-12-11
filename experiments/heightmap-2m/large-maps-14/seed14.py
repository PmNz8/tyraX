"""Import verified baseline observations only under an exact pose/publication/source/geometry identity."""
import gzip
import json
import struct
import zipfile
from lab14 import *
import qualify14 as monitor
from quality7 import q

def seed():
    old=Path(os.environ["H2ROOT"])/"Etap13"
    parent=old/"praca/results"
    with zipfile.ZipFile(old/"TyraX_H2_duze_mapy_etap13_ANALIZA.zip") as z:
        manifest=json.loads(z.read("PACKAGE.json"))["files"]
    database=monitor.connection()
    database.execute("create table if not exists rays(key blob primary key,data text) without rowid")
    fields=("hits","good","full","causes","seam","holes","extra","sources")
    runs={}
    for arm in ("terrainTimeB","B13","eastReturnB","proof"):
        for path in sorted((parent/"rays"/arm).glob("*.json.gz")):
            label=path.name[:-8]
            raw=parent/arm/label/"H6.bin.gz";quality=parent/"quality13"/arm/(label+".json")
            paths=(raw,path,quality)
            hashes={p.relative_to(parent).as_posix():digest(p) for p in paths}
            for k,h in hashes.items():assert manifest["results/"+k]==h,k
            check=load(quality);assert check["source"]==digest(raw) and check["maxContact"]<=.0001 and check["maxSeam"]<=.001
            rays={r["k"]:r for r in json.loads(gzip.decompress(path.read_bytes()))}
            dense={r["k"]:r for r in check["deep"]}
            _,_,rows=read(raw.parent);slots={};geometry=[];images=[]
            for r in rows:
                if r["done"]!=NONE:slots[r["slot"]]=q.triple(r["done"])
                if "active" not in r:continue
                k=r["k"];key=monitor.geometry_key(r,slots.values())
                geometry.append((key,check["maxContact"]))
                for n,im,diag in ((48,rays[k],True),(144,dense.get(k),False)):
                    if im is not None:
                        data={f:im[f] for f in fields}
                        images.append((key+struct.pack("<II",n,diag),json.dumps(data,separators=(",",":"))))
            database.execute("begin immediate")
            database.executemany("insert or ignore into verified values (?,?)",geometry)
            database.executemany("insert or ignore into rays values (?,?)",images)
            database.commit()
            runs[arm+"/"+label]=dict(hashes=hashes,recorded=len(rows),cuts=len(geometry),rayGrids=len(images))
    save(RESULTS/"seed-provenance14.json",dict(parent="f2cb2ccb255dea3be03b9dcbaf32a60c6991e3f4",runs=runs))
    print("Verified and indexed",len(runs),"archived observer runs.",flush=True)
if __name__=="__main__":seed()

