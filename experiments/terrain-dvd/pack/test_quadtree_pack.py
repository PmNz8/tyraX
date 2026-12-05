"""Reopen a real QDV1 image through sector reads, then inject package faults."""
import argparse
from collections import defaultdict
from pathlib import Path
import struct
import tempfile
import zlib

import numpy as np

import quadtree_pack as q


def must_reject(action, containing):
    try:
        action()
    except ValueError as exc:
        if containing in str(exc):
            return
        raise AssertionError(f"expected {containing!r}, got {exc!r}") from exc
    raise AssertionError(f"accepted invalid data, expected {containing!r}")


def paged_readback(folder):
    index = (folder/"QINDEX.BIN").read_bytes()
    path = folder/"QGEOM.BIN"
    length = path.stat().st_size
    _, entries = q.catalog(index,length)
    crossed, large, fetches, shared, previous = 0,0,0,0,-1
    with path.open("rb") as f:
        current = b""
        for node in entries:
            pos,end,crc = node.offset,node.offset+node.size,0
            crossed += pos//q.PAGE != (end-1)//q.PAGE
            large += node.size > q.PAGE
            shared += pos//q.PAGE == previous
            while pos < end:
                page = pos // q.PAGE
                if page != previous:
                    start = page * q.PAGE
                    requested = min(q.PAGE,length-start)
                    assert requested > 0 and requested%q.SECTOR == 0
                    f.seek(start)
                    current = f.read(requested)
                    assert len(current) == requested
                    previous = page
                    fetches += 1
                span = min(end-pos,len(current)-pos%q.PAGE)
                assert span > 0 and span%16 == 0
                crc = zlib.crc32(current[pos%q.PAGE:pos%q.PAGE+span],crc)
                pos += span
            assert crc == node.crc
        assert fetches == (length+q.PAGE-1)//q.PAGE
    return dict(payloads=len(entries),pageFetches=fetches,nodesCrossingPages=crossed,
                payloadsLargerThanPage=large,adjacentNodesSharingPage=shared,
                finalPageSectors=(length-(fetches-1)*q.PAGE)//q.SECTOR)


def sample_fixture(tmp,y):
    x,z = -512.0,-512.0
    points = [[x,y[0,0],z,1],[x+2,y[0,1],z,1],[x,y[1,0],z+2,1],[x+2,y[1,1],z+2,1]]
    records = np.array(points,dtype=q.F32)[[0,2,1,1,2,3]]
    payload = records.tobytes()
    rect = (x,z,x+2,z+2)
    draw = q.bounds(records[:,:3])
    e = q.Entry(draw,draw,0,0,0,len(payload),len(records),len(records)*32,zlib.crc32(payload),1)
    head = q.HEADER.pack(b"QDV1",1,32,80,1,0,q.PAGE,q.SECTOR)
    index = head+e.encode()
    image = payload + bytes(q.SECTOR-len(payload))
    (tmp/"QINDEX.BIN").write_bytes(index)
    (tmp/"QGEOM.BIN").write_bytes(image)
    assert q.verify(tmp,y)["valid"]
    assert paged_readback(tmp)["finalPageSectors"] == 1
    must_reject(lambda:q.catalog(index[:-1],len(image)), "catalog size")
    must_reject(lambda:q.catalog(index,len(image)-1), "file size")
    struct_offset = q.HEADER.size + 13*4 + 4
    bad = bytearray(index)
    struct.pack_into("<I",bad,struct_offset,0xFFFFFFF0)
    must_reject(lambda:q.catalog(bad,len(image)), "payload range")
    bad = bytearray(image)
    bad[8] ^= 0x40
    (tmp/"QGEOM.BIN").write_bytes(bad)
    must_reject(lambda:q.verify(tmp,y), "payload CRC")
    bad = bytearray(image)
    bad[-1] = 3
    (tmp/"QGEOM.BIN").write_bytes(bad)
    must_reject(lambda:q.verify(tmp,y), "final sector padding")
    original = records[:,:3].reshape(-1,3,3)
    def topo(tr):
        return q.validate_topology(tr,rect,y,defaultdict(lambda:[[],[]]),defaultdict(set),0)
    must_reject(lambda:topo(original[:1]), "segment")
    must_reject(lambda:topo(original[[0,0,1]]), "nonmanifold")
    bad = original.copy()
    bad[0,0,1] += 1
    must_reject(lambda:topo(bad), "locked height")
    must_reject(lambda:topo(original[:,::-1]), "projected area")
    return ["partial final page/EOF", "truncated index", "short pack", "overflowed offset",
            "bad checksum", "nonzero sector padding", "hole", "overlap", "displaced corner", "reversed winding"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pack",type=Path)
    p.add_argument("--heightfield",type=Path,required=True)
    p.add_argument("--json",type=Path,required=True)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        checks = sample_fixture(Path(temp),q.heights(args.heightfield))
    q.dump(args.json,dict(realPackage=paged_readback(args.pack),targetedChecks=checks,result="pass"))
