"""Bake the retail optical world from one little-endian 16384-square area raster."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import time
import zlib
import numpy as np

SIDE=16384
GROUP=65536
REGIONS=16
REGION_SAMPLES=1024
RECORD=struct.Struct("<IHHIHH")
HEADER=struct.Struct("<8I4f")
DIRECTORY=8192
BASE=(0,256,320,336,340,341,342)
MAGIC=0x33574648


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def encode(page):
    # Absolute row start; ordinary delta occupies one byte. Large jumps use
    # an escape followed by an absolute u16. Integers and CRC are lossless.
    a=page.astype(np.int32)
    delta=np.diff(a,axis=1,prepend=np.zeros((67,1),dtype=np.int32))
    escape=(delta < -127)|(delta > 127)
    escape[:,0]=True
    sizes=np.where(escape,3,1)
    sizes[:,0]=2
    starts=np.cumsum(sizes.reshape(-1))-sizes.reshape(-1)
    a=a.reshape(-1);delta=delta.reshape(-1);esc=escape.reshape(-1)
    first=np.arange(0,len(a),67)
    normal=~esc
    out=np.empty(int(np.sum(sizes)),dtype=np.uint8)
    out[starts[normal]]=(delta[normal]+127).astype(np.uint8)
    out[starts[esc]]=255
    raw=starts[esc]+1
    raw[np.cumsum(esc)[first]-1]-=1
    out[raw]=(a[esc]&255).astype(np.uint8)
    out[raw+1]=(a[esc]>>8).astype(np.uint8)
    return out.tobytes()


def keys(rx,rz):
    result=[]
    for lod in range(7):
        area=16>>lod
        if area:
            for z in range(area):
                for x in range(area):
                    result.append((lod,rx*area+x,rz*area+z,BASE[lod]+z*area+x))
        else:
            stride=1<<(lod-4)
            if rx%stride==0 and rz%stride==0:
                result.append((lod,rx//stride,rz//stride,BASE[lod]))
    def physical(key):
        lod,x,z,_=key
        x=(x<<lod)&15;z=(z<<lod)&15
        morton=sum(((x>>b)&1)<<(2*b) | ((z>>b)&1)<<(2*b+1) for b in range(4))
        return morton,-lod
    return sorted(result,key=physical)


def bake(source,out):
    if source.stat().st_size!=2*SIDE*SIDE:
        raise ValueError("This world requires exactly 16384 x 16384 u16 area samples")
    out.mkdir(parents=True,exist_ok=True)
    raw=np.memmap(source,dtype="<u2",mode="r",shape=(SIDE,SIDE))
    root_offsets=[]
    directory_crcs=[]
    root_low=np.empty((128,128),dtype="<u2")
    root_high=np.empty_like(root_low)
    for z in range(128):
        strip=raw[z*128:min(SIDE,(z+1)*128+1)]
        for x in range(128):
            tile=strip[:,x*128:min(SIDE,(x+1)*128+1)]
            root_low[z,x],root_high[z,x]=tile.min(),tile.max()
    axis=np.minimum(np.arange(129)*128,SIDE-1)
    coarse=raw[np.ix_(axis,axis)]
    totals=[0]*7;useful=0
    first=time.monotonic()
    with (out/"pages.tmp").open("w+b") as dvd:
        for rz in range(REGIONS):
            for rx in range(REGIONS):
                region=dvd.tell()
                assert region%GROUP==0
                root_offsets.append(region)
                directory=bytearray(DIRECTORY)
                dvd.write(directory)
                for lod,px,pz,record in keys(rx,rz):
                    axis=(np.arange(67)-1)*(1<<lod)
                    xs=np.clip(px*(64<<lod)+axis,0,SIDE-1)
                    zs=np.clip(pz*(64<<lod)+axis,0,SIDE-1)
                    page=raw[np.ix_(zs,xs)]
                    encoded=encode(page)
                    start=dvd.tell()
                    if start%GROUP+len(encoded)>GROUP:
                        dvd.write(bytes((-start)%GROUP))
                        start=dvd.tell()
                    dvd.write(encoded)
                    useful+=len(encoded);totals[lod]+=1
                    # Full-detail bounds are separate and measured at 64 m.
                    RECORD.pack_into(directory,record*RECORD.size,start,len(encoded),1,
                                     zlib.crc32(encoded),int(page.min()),int(page.max()))
                dvd.write(bytes((-dvd.tell())%GROUP))
                end=dvd.tell()
                dvd.seek(region);dvd.write(directory);dvd.seek(end)
                directory_crcs.append(zlib.crc32(directory))
            print(f"packed {rz+1}/16 region rows",flush=True)
    size=(out/"pages.tmp").stat().st_size
    with (out/"root.tmp").open("wb") as root:
        root.write(HEADER.pack(MAGIC,3,SIDE,REGION_SAMPLES,129,128,size,len(root_offsets),
                               -4096,.5,120,840/65535))
        root.write(np.array(root_offsets,dtype="<u4").tobytes())
        root.write(coarse.astype("<u2").tobytes())
        root.write(np.stack((root_low,root_high),axis=2).astype("<u2").tobytes())
        root.write(np.array(directory_crcs,dtype="<u4").tobytes())
    with (out/"root.tmp").open("rb+") as root:
        checksum=zlib.crc32(root.read())
        root.write(struct.pack("<I",checksum))
    os.replace(out/"pages.tmp",out/"pages.bin")
    os.replace(out/"root.tmp",out/"root.bin")
    manifest=dict(version=3,codec="row delta8/absolute escape",page_cells=64,page_samples=67,
                  transfer_bytes=GROUP,source_sha256=sha(source),pages_per_level=totals,
                  useful_bytes=useful,disc_bytes=size,root_bytes=(out/"root.bin").stat().st_size,
                  seconds=round(time.monotonic()-first,2),
                  files={s:sha(out/s) for s in ("root.bin","pages.bin")})
    (out/"world-pack.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(manifest))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args();bake(args.source,args.output)
