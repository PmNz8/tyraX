"""Verify the control implementation, camera, contact and final fence against PR 23."""
import zipfile
from paths16 import *


def block(data,start,end):
    assert data.count(start)==1,start
    first=data.index(start)
    return data[first:data.index(end,first+len(start))].strip()


def audit():
    prior=PARENT/"results"
    current=RESULTS
    before,after=(read_json(d/"SOURCES.json") for d in (prior,current))
    assert before["builds"]["B15"]["commit"]==before["builds"]["minB"]["commit"]==after["control"]
    assert before["disc"]==after["baseline"]
    assert after["disc"]["files"]["PAGES.BIN"]["sha256"]==before["disc"]["files"]["PAGES.BIN"]["sha256"]
    assert sha(prior/"source.zip")==before["archive"] and sha(current/"source.zip")==after["archive"]
    details={}
    with zipfile.ZipFile(prior/"source.zip") as old,zipfile.ZipFile(current/"source.zip") as fresh:
        for arm in after["release"]:
            rec=read_json(current/arm/"build.json");parent=rec["parent16"]
            src=read_json(prior/parent/"build.json")
            def units(archive,record):
                files={k:archive.read(h+"/"+k) for k,h in record["source"].items()}
                assert all(hashlib.sha256(v).hexdigest()==record["source"][k] for k,v in files.items())
                return files
            ref,now=units(old,src),units(fresh,rec)
            different=sorted(f for f in ref if ref[f]!=now[f])
            assert different==["config.hpp","game.cpp","scene.hpp"]
            delta=rec["preamble"].removeprefix(src["preamble"])
            assert all(l.startswith("#define H16_") for l in delta.splitlines())
            assert now["config.hpp"].replace(delta.encode(),b"")==ref["config.hpp"]
            # Compare critical regions of the three changed translation units too.
            ranges={}
            for key,first,last in [
                ("planning",b"bool steering=std::abs(delta)",b"U contact=stamp()"),
                ("renderAndSync",b"tx::begin(cam.x",b"U flip=stamp()")]:
                a,b=(block(src["game.cpp"],first,last) for src in (ref,now))
                assert a==b,(arm,key)
                ranges[key]=hashlib.sha256(b).hexdigest()
            a=block(ref["scene.hpp"],b"    void animate(",b"    float anchor(")
            b=block(now["scene.hpp"],b"    void animate(",b'#include "buildings16.inc"')
            assert a==b
            ranges["actorAnimation"]=hashlib.sha256(a).hexdigest()
            details[arm]=dict(parent=parent,changed=different,extra=sorted(set(now)-set(ref)),
                              identical=sorted(set(ref)-set(different)),blocks=ranges)
    save_json(RESULTS/"inherited16.json",dict(parent=after["base"],source=after["control"],
        previous=before["archive"],next=after["archive"],pages=after["disc"]["files"]["PAGES.BIN"]["sha256"],cases=details))
    print("Verified",len(details),"B15 pairs",flush=True)


if __name__=="__main__":audit()
