"""Verify last-node CRC, final partial page, checksum exhaustion and malformed ISO file ranges on EE."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile


FIELDS="magic node generation version offset payloadBytes packBytes fileLba pageOffset pageBytes sectors readLba expectedCRC decodedCRC ready rootReady rootPublished readCalls readBytes attempts crcFailures retries beyondEndRejected failed recordsDone recordsExpected".split()


def main(args):
    work=args.work.resolve();out=args.out.resolve();out.mkdir(exist_ok=True,parents=True)
    pack=work/"pack/E32";build=args.build.resolve()
    sys.path.insert(0,str(work/"disc"));import build_disc
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        writer=build_disc.compile_writer(args.repo,tmp)
        build_disc.compile_writer=lambda *a: writer
        read_index=(pack/"QINDEX.BIN").read_bytes()
        node=struct.unpack_from("<13f7I",read_index,len(read_index)-80)
        good=pack/"QGEOM.BIN"
        result={}
        for case in ("last-node","bad-crc","bad-catalog-magic","short-final-sector"):
            where=out/case;where.mkdir(exist_ok=True)
            index=pack/"QINDEX.BIN";geom=good
            if case=="bad-crc":
                geom=tmp/"bad-CRC.bin";shutil.copyfile(good,geom)
                with geom.open("r+b") as f:
                    pos=node[14]+4;f.seek(pos);b=f.read(1);f.seek(pos);f.write(bytes([b[0]^1]))
            if case=="bad-catalog-magic":
                index=tmp/"bad-index.bin";index.write_bytes(b"X"+read_index[1:])
            if case=="short-final-sector":
                geom=tmp/"truncated.bin";shutil.copyfile(good,geom)
                with geom.open("r+b") as f:f.truncate(good.stat().st_size-1)
            (where/"QTEST.CFG").write_text("2 15000 2000 1 0 0 0 0 0\n",encoding="ascii")
            image=where/"case.iso"
            build_disc.build(argparse.Namespace(repo=args.repo,elf=build/"bin/t2m.elf",
                assets=work/"reference_native/game/measured",index=index,geometry=geom,output=image,
                root_file=["QTEST.CFG="+str(where/"QTEST.CFG")]))
            shutil.copyfile(image.with_suffix(".layout.json"),where/"layout.json")
            cmd=[sys.executable,str(work/"disc/run_disc.py"),"--iso",str(image),"--out",str(where/"run"),
                 "--host-tools",str(work/"reference_native/repro"),"--cache",str(args.repo/"build-terrain-2m/emulator"),
                 "--mailbox","qdvd_mailbox","--symbols",str(build/"bin/t2m.elf.sym"),
                 "--timeout","120","--unlimited","--verify-entry","--renderer","software"]
            fresh=not (where/"run/run.json").is_file()
            status=subprocess.run(cmd).returncode if fresh else None
            run=json.loads((where/"run/run.json").read_text())
            layout=json.loads((where/"layout.json").read_text())
            assert run["image_sha256"]==layout["sha256"] and run["pine_entry"]["matches_elf"] and run["hostfs"] is False
            if case in ("bad-catalog-magic","short-final-sector"):
                expected=12 if case=="bad-catalog-magic" else 11
                assert status!=0 and run["mailbox_words"][1]==2 and run["mailbox_words"][4]==expected
                result[case]=dict(guestError=expected,passed=True,isoSHA256=run["image_sha256"])
                continue
            assert run["passed"] and run["mailbox"][1]==1 and (where/"run/payload.bin").stat().st_size==104
            words=struct.unpack("<26I",(where/"run/payload.bin").read_bytes())
            fact=dict(zip(FIELDS,words));result[case]=fact
            assert fact["magic"]==0x31464f45 and fact["node"]==1364 and fact["expectedCRC"]==node[18]
            assert fact["rootReady"] and fact["rootPublished"] and fact["beyondEndRejected"]
            assert fact["offset"]+fact["payloadBytes"]==fact["packBytes"]
            assert fact["pageOffset"]+fact["pageBytes"]==fact["packBytes"] and fact["sectors"]==16
            assert fact["readLba"]==fact["fileLba"]+fact["pageOffset"]//2048
            if case=="last-node":
                assert fact["ready"] and not fact["failed"] and fact["decodedCRC"]==node[18]
                assert fact["readCalls"]==1 and fact["readBytes"]==16*2048
            else:
                assert not fact["ready"] and fact["failed"] and fact["attempts"]==fact["crcFailures"]==3
                assert fact["decodedCRC"]!=node[18] and fact["retries"]==3
            fact["passed"]=True;fact["isoSHA256"]=run["image_sha256"]
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("work","repo","build","out"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
