"""Reorder families in local depth-first clusters without duplicating any payload."""
import argparse
from pathlib import Path
import json
from pack_regular import HEADER,NODE,sha,SECTOR
from validate import Package


def relayout(src,out):
    idx=(src/'QINDEX.BIN').read_bytes();geom=(src/'QGEOM.BIN').read_bytes();p=Package(idx,geom)
    order=[0]
    def families(i):
        if 4*i+1>=len(p.rect):return
        kids=list(range(4*i+1,4*i+5));order.extend(kids)
        for k in kids:families(k)
    families(0)
    buf=bytearray();newidx=bytearray(idx)
    for i in order:
        r=list(p.fields[i]);b=geom[r[14]:r[14]+r[15]]
        buf.extend(bytes((-len(buf))%16));r[14]=len(buf);buf.extend(b)
        NODE.pack_into(newidx,32+i*80,*r)
    buf.extend(bytes((-len(buf))%SECTOR))
    assert len(buf)==len(geom)
    q=Package(bytes(newidx),bytes(buf))
    assert all(a.tobytes()==b.tobytes() for a,b in zip(p.grids,q.grids))
    out.mkdir(parents=True,exist_ok=True)
    (out/'QINDEX.BIN').write_bytes(newidx);(out/'QGEOM.BIN').write_bytes(buf)
    (out/'layout.json').write_text(json.dumps(dict(order='root then DFS of contiguous child quartets',
        nodes=len(order),bytes=len(buf),duplicatePayloads=0,allNodesMatchG0=True,
        sha256={k:sha(out/k) for k in ('QINDEX.BIN','QGEOM.BIN')}),indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();relayout(a.source,a.output)

