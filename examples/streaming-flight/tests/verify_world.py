"""Verify on-disc decoding, halo, vertex lighting and compatibility with the PR #4 field."""
import argparse
import json
from pathlib import Path
import struct
import sys
import zlib
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"authoring/pages"))
import bake_world as pack


def decode(encoded):
    a=np.empty((67,67),dtype="<u2")
    i=0
    for row in a:
        prev,=struct.unpack_from("<H",encoded,i);i+=2;row[0]=prev
        for col in range(1,67):
            token=encoded[i];i+=1
            if token==255:
                prev,=struct.unpack_from("<H",encoded,i);i+=2
            else:
                prev+=token-127
            if not 0<=prev<65536:
                raise ValueError("Delta overflow in encoded page")
            row[col]=prev
    if i!=len(encoded):
        raise ValueError("Encoded page length mismatch")
    return a


def legacy_field(path):
    blob=path.read_bytes()
    magic,w,h,block,step,_,_=struct.unpack_from("<4sIIHHff",blob)
    assert (magic,w,h,block,step)==(b"HMAP",4096,4096,16,4)
    base=np.frombuffer(blob,"<u2",1025**2,24).reshape(1025,1025)
    at=24+base.nbytes+2
    directory=np.frombuffer(blob,"<u4",256**2,at).reshape(256,256)
    payload=np.frombuffer(blob,"u1",offset=at+directory.nbytes)
    def sample(xs,zs):
        x,z=np.meshgrid(np.clip(xs,0,4095),np.clip(zs,0,4095))
        bx,bz=x//4,z//4
        wx,wz=x%4,z%4
        a,b,c,d=(base[iz,ix].astype(int) for ix,iz in ((bx,bz),(bx+1,bz),(bx,bz+1),(bx+1,bz+1)))
        pred=((a*(4-wx)+b*wx)*(4-wz)+(c*(4-wx)+d*wx)*wz+8)>>4
        desc=directory[z//16,x//16];mode=desc>>30;off=(desc&0x3fffffff).astype(int)
        i=z%16*16+x%16
        def byte(pos):
            return payload[np.minimum(len(payload)-1,pos)].astype(int)
        def word(pos):
            return byte(pos)+(byte(pos+1)<<8)
        def signed(pos):
            return ((word(pos)+32768)&65535)-32768
        lo,hi=signed(off),signed(off+2)
        nib=(byte(off+4+i//2)>>np.where(i%2,0,4))&15
        q=np.where(mode==1,byte(off+4+i),nib)
        den=np.where(mode==1,255,15)
        val=np.where(mode==2,word(off+4+i*2),np.clip(pred+lo+(q*(hi-lo)+den//2)//den,0,65535))
        return np.where((wx|wz)==0,a,val).astype("<u2")
    return sample


def legacy_checks(path):
    sample=legacy_field(path)
    pages=0
    for lod in range(7):
        stride=1<<lod
        for tx,tz in ((0,0),(2,3),(7,8),(63,62)):
            tx=min(tx,max(0,63>>lod));tz=min(tz,max(0,63>>lod))
            xs=(tx*64+np.arange(-1,66))*stride
            zs=(tz*64+np.arange(-1,66))*stride
            ref=sample(xs,zs)
            page=decode(pack.encode(ref))
            assert np.array_equal(page,ref)
            # Native PR #4 border normals use +/-1 stride; verify both
            # components at every output sample in a whole page/halo.
            for axis in (0,1):
                assert np.array_equal(np.diff(ref.astype(int),axis=axis),np.diff(page.astype(int),axis=axis))
            pages+=1
    return pages


def verify(raw,folder):
    rng=np.random.default_rng(20261203)
    data=(folder/"root.bin").read_bytes()
    header=pack.HEADER.unpack_from(data)
    assert header[:6]==(pack.MAGIC,3,16384,1024,129,128)
    off=pack.HEADER.size
    offsets=np.frombuffer(data,"<u4",256,off);off+=offsets.nbytes
    coarse=np.frombuffer(data,"<u2",129**2,off).reshape(129,129);off+=coarse.nbytes
    bounds=np.frombuffer(data,"<u2",128*128*2,off).reshape(128,128,2)
    off+=bounds.nbytes
    directory_crcs=np.frombuffer(data,"<u4",256,off)
    assert len(data)==off+directory_crcs.nbytes+4
    assert zlib.crc32(data[:-4])==struct.unpack_from("<I",data,len(data)-4)[0]
    mmap=np.memmap(raw,mode="r",dtype="<u2",shape=(16384,16384))
    assert np.array_equal(coarse,mmap[np.ix_(*[np.minimum(16383,np.arange(129)*128)]*2)])
    checked=0;worst=0
    with (folder/"pages.bin").open("rb") as dvd:
        assert header[6]==dvd.seek(0,2)
        for offset,expected in zip(offsets,directory_crcs):
            dvd.seek(int(offset))
            assert zlib.crc32(dvd.read(pack.DIRECTORY))==int(expected)
        for rz,rx in [(0,0),(15,15),(0,15),(15,0),*rng.integers(0,16,(12,2)).tolist()]:
            dvd.seek(int(offsets[rz*16+rx]))
            directory=dvd.read(pack.DIRECTORY)
            by_level={}
            for lod,x,z,entry in pack.keys(rx,rz):
                by_level.setdefault(lod,[]).append((x,z,entry))
            for lod,batch in by_level.items():
                for idx in set((0,len(batch)-1,int(rng.integers(0,len(batch))))):
                    x,z,idx=batch[idx]
                    offset,size,codec,crc,lo,hi=pack.RECORD.unpack_from(directory,idx*pack.RECORD.size)
                    assert size and codec==1 and offset%65536+size<=65536
                    dvd.seek(offset);encoded=dvd.read(size)
                    assert zlib.crc32(encoded)==crc
                    page=decode(encoded)
                    step=1<<lod
                    xs,zs=(np.clip((v*64+np.arange(-1,66))*step,0,16383) for v in (x,z))
                    reference=mmap[np.ix_(zs,xs)]
                    worst=max(worst,int(np.max(np.abs(page.astype(int)-reference.astype(int)))))
                    assert int(reference.min())==lo and int(reference.max())==hi and worst==0
                    checked+=1
    for z in range(128):
        for x in range(128):
            core=mmap[z*128:min(16384,(z+1)*128+1),x*128:min(16384,(x+1)*128+1)]
            assert tuple(bounds[z,x])==(core.min(),core.max())
    return dict(sampled_disc_pages=checked,max_error_u16=worst,all_conservative_blocks=128**2,
                exact_coarse_vertices=129**2)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw",type=Path);parser.add_argument("folder",type=Path)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=verify(args.raw,args.folder)
    result["legacy_field_and_halo_pages"]=legacy_checks(HERE.parents[1]/"heightfield-flight/res/heightflight/field.bin")
    text=json.dumps(result,indent=2); print(text)
    if args.out:
        args.out.write_text(text+"\n",encoding="utf-8")
