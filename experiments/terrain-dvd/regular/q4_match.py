"""Render the frozen QDV1 E32 triangles at the calibrated cameras used for R16/R8."""
import argparse
import json
from pathlib import Path
import struct
import sys
import zlib
import numpy as np
from compare import cases
from pack_regular import sha, read_source
from raster_oracle import image, metrics


def main(args):
    sys.path.insert(0,str(args.bundle/'offline/scripts'))
    from compare_cameras import Depth,FY
    cam=Depth(args.helpers);cam.focal=FY
    index=(args.pack/'QINDEX.BIN').read_bytes();payload=(args.pack/'QGEOM.BIN').read_bytes()
    magic,version,header,stride,n,depth,page,size=struct.unpack_from('<4s7I',index)
    assert magic==b'QDV1' and size==len(payload) and len(index)==header+n*stride
    entries=[struct.unpack_from('<13f7I',index,header+i*stride) for i in range(n)]
    def mesh(i):
        e=entries[i];node,offset,size,records,expanded,crc,version=e[13:]
        raw=memoryview(payload)[offset:offset+size]
        assert node==i and size==records*16 and zlib.crc32(raw)==crc and records%3==0
        v=np.frombuffer(raw,'<f4').reshape(-1,4)[:,:3]
        return v,np.arange(records,dtype='i4').reshape(-1,3)
    eh=np.fromfile(args.embedded,'<f4').reshape(513,513)
    h=read_source(args.bundle/'reference_native/reference/scene/terrain-main.heights')
    gx,gz=np.meshgrid(np.arange(-512,513,2),np.arange(-512,513,2))
    a=np.arange(513**2,dtype='i4').reshape(513,513)[:-1,:-1].ravel()
    dense=(np.column_stack([gx.ravel(),h.ravel(),gz.ravel()]),
           np.concatenate([np.column_stack([a,a+513,a+1]),np.column_stack([a+1,a+513,a+514])]))
    guest=json.loads((args.bundle/'offline/inputs/Q4-legacy-diag-turn-nodes.json').read_text())
    rows=[]
    for tag,pose,keep,ref,reference in cases(args.bundle,eh,dense):
        cam.set_camera(pose);A=image(cam,ref)
        for label,ids in [('root',[0]),('four',range(1,5)),('sixteen',range(5,21))]:
            # Rasterization cheaply clips the full frontier to prove actual nearest-hit coverage.
            meshes=[mesh(i) for i in ids];Q=image(cam,meshes)
            rows.append(dict(tag=tag,pose=pose,frontier=label,nodes=list(ids),trianglesBeforeCull=sum(len(f) for v,f in meshes),
                             reference=reference,quality=metrics(cam,A,Q)))
        if tag.startswith('A-signature'):
            ids=guest[tag.split('-')[-1]]['drawn']; meshes=[mesh(i) for i in ids];Q=image(cam,meshes)
            rows.append(dict(tag=tag,pose=pose,frontier='published Q4 in legacy diagnostic',nodes=ids,trianglesSubmitted=sum(len(f) for v,f in meshes),
                             reference=reference,quality=metrics(cam,A,Q)))
    result=dict(indexSHA256=sha(args.pack/'QINDEX.BIN'),geomSHA256=sha(args.pack/'QGEOM.BIN'),rows=rows)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(len(rows),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('bundle','helpers','embedded','pack','output'):a.add_argument(key,type=Path)
    main(a.parse_args())
