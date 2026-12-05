"""Exercise the last regular grid and malformed extents with the normal measured game."""
import argparse,json,struct,subprocess,sys
from pathlib import Path
def main(a):
    a.out.mkdir(exist_ok=True,parents=True)
    index=bytearray((a.pack/"QINDEX.BIN").read_bytes());geom=bytearray((a.pack/"QGEOM.BIN").read_bytes())
    # Exchange only physical extents. Forced startup admits child 4 by reading the last page.
    field=lambda i:32+i*80+56
    o1,o2=[struct.unpack_from("<I",index,field(i))[0] for i in [4,1364]]
    assert o2>o1 and o2+1156<=len(geom)
    geom[o1:o1+1156],geom[o2:o2+1156]=geom[o2:o2+1156],geom[o1:o1+1156]
    for i,o in [(4,o2),(1364,o1)]:struct.pack_into("<I",index,field(i),o)
    results={}
    for case in ["last-grid","bad-grid-crc","bad-catalog","short-final-sector"]:
        p=a.out/case;p.mkdir(exist_ok=True)
        idx=bytearray(index);g=bytearray(geom)
        if case=="bad-grid-crc":g[o2+4]^=1
        if case=="bad-catalog":idx[3]=0
        if case=="short-final-sector":g.pop()
        (p/"QINDEX.BIN").write_bytes(idx);(p/"QGEOM.BIN").write_bytes(g)
        (p/"STAGE2.CFG").write_text("256 96 1 1 1 32 1 -1 -1 700 -1 -1 1 -1 0 0 2048\n")
        (p/"QTEST.CFG").write_text("0 15000 2000 0 0 0 0 0 0 0 -1 1 0 1 1\n")
        iso=p/"test.iso"
        build=[sys.executable,"-B",Path(__file__).with_name("disc_cached.py"),
               "--kit",a.kit,"--repo",a.repo,"--elf",a.elf,"--assets",a.kit/"reference_native/game/measured",
               "--index",p/"QINDEX.BIN","--geometry",p/"QGEOM.BIN","--output",iso]
        for key in ("QTEST.CFG","STAGE2.CFG"):
            build.extend(["--root-file",f"{key}={p/key}"])
        subprocess.run(build,check=True)
        run=p/"guest"
        cmd=[sys.executable,"-B",a.kit/"disc/run_disc.py","--iso",iso,"--out",run,"--host-tools",a.kit/"reference_native/repro","--cache",a.cache,"--mailbox","qdvd_mailbox","--symbols",a.elf.with_suffix(".elf.sym"),"--verify-entry","--timeout","240","--unlimited"]
        with (p/"commands.log").open("w") as log:
            print(subprocess.list2cmdline(list(map(str,cmd))),file=log,flush=True)
            cp=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        r=json.loads((run/"run.json").read_text());m=r["mailbox_words"]
        assert r["pine_entry"]["matches_elf"] and r["hostfs"] is False
        layout=json.loads(iso.with_suffix(".layout.json").read_text())
        entry=layout["files"]["QGEOM.BIN"]
        if case=="last-grid":
            assert cp.returncode==0 and m[1]==1 and m[13]==entry["lba"]+(o2//65536)*32
        else:
            assert m[1]==2 and m[4]=={"bad-grid-crc":15,"bad-catalog":12,"short-final-sector":11}[case]
            if case=="bad-grid-crc":assert m[8]==3
        results[case]={"passed":True,"ISO":layout["sha256"],"status":m[1],"error":m[4],"crcFailures":m[8],"lastLba":m[13],"finalReadSectors":(len(geom)%65536 or 65536)//2048}
    (a.out/"summary.json").write_text(json.dumps(results,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","kit","pack","elf","out","cache"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    for name,value in vars(a).items():setattr(a,name,value.resolve())
    main(a)

