"""Read a stationary camera fixture through the PCSX2 PINE interface."""
import csv
import socket
import struct
import time


def receive(sock, size):
    data=bytearray()
    while len(data)<size:
        part=sock.recv(size-len(data))
        if not part:
            raise ConnectionError("PINE closed")
        data.extend(part)
    return data


def words(sock, addresses):
    payload=b"".join(struct.pack("<BI",2,addr) for addr in addresses)
    sock.sendall(struct.pack("<I",len(payload)+4)+payload)
    size,=struct.unpack("<I",receive(sock,4))
    result=receive(sock,size-4)
    if result[0] or len(result)!=1+4*len(addresses):
        raise ValueError("PINE read unavailable")
    return struct.unpack_from("<"+"I"*len(addresses),result,1)


FIELDS="frame ticks triangles lod0 lod1 lod2 lod3 lod4 lod5 lod6 sel0 sel1 sel2 sel3 sel4 sel5 sel6 cache_misses native morph packs repacks recycles fences fence_ticks topology".split()
LOD=(61,44,38,23,18,16,11)
EE_HZ=294912000
EYE=(0x40c5c07b,0x437421d5,0xc3a38868)
TARGET=(0x40de377d,0x4374a1a6,0xc3a3bc97)


def verify_pose(sock, sym):
    """Find the generated TerrainGame on the EE stack and match six float words."""
    vtables=[value for name,value in sym.items()
             if name.startswith("vtable for ") and name.endswith("::TerrainGame")]
    if len(vtables)!=1:
        raise ValueError("Expected one generated TerrainGame vtable in the supplied symbols")
    vtable=vtables[0]
    for base in range(0x1ff0000,0x2000000,0x1000):
        for i,value in enumerate(words(sock,range(base,base+0x1000,4))):
            if value!=vtable+8:
                continue
            game=base+4*i
            offsets=(20288,20292,20296,20304,20308,20312)
            if words(sock,[game+offset for offset in offsets])==EYE+TARGET:
                return game
    raise ValueError("The live camera did not match the saved eye and look-at bits")


def counters(sock, sym, path):
    table=sym["cameraRows"]
    values=words(sock,range(table,table+64*len(FIELDS)*4,4))
    rows=[values[i:i+len(FIELDS)] for i in range(0,len(values),len(FIELDS))]
    assert [r[0] for r in rows]==list(range(1,65))
    assert all(r[2]==24832 and r[3:10]==LOD and r[-1]==2392129827 for r in rows)
    allocated,limit=words(sock,[sym["cameraBanks"],sym["cameraLimit"]])
    if limit:
        assert allocated==min(211,limit)
        assert all(r[17:20]==(0,0,0) for r in rows)
        if limit>=211:
            assert all(r[20:25]==(0,0,0,0,0) for r in rows)
        elif limit==128:
            assert all(r[20:24]==(211,211,211,2) and r[24]>0 for r in rows)
    with path.open("w",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(FIELDS+["allocated_banks","bank_limit"])
        for row in rows:
            if limit:
                writer.writerow([*row,allocated,limit])
            else:
                # The historical implementation reports only pack/rebuilt.
                writer.writerow([*row[:17],None,None,None,row[20],None,None,None,None,row[25],None,None])
    return rows


def period(sock, sym, seconds):
    addresses=[sym["g_frameStamp"],sym["g_frameClockLast"]]
    start_frame,start_ticks=words(sock,addresses)
    start=time.monotonic()
    while True:
        time.sleep(.04)
        frame,ticks=words(sock,addresses)
        elapsed=(ticks-start_ticks)&0xffffffff
        if elapsed>=seconds*EE_HZ:
            return (frame-start_frame)&0xffffffff,elapsed,time.monotonic()-start


if __name__=="__main__":
    import argparse
    import subprocess
    from pathlib import Path

    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf_symbols",type=Path,help="bin/NAME.elf.sym from this boot")
    parser.add_argument("output",type=Path,help="new CSV file")
    parser.add_argument("--nm",default="mips64r5900el-ps2-elf-nm")
    parser.add_argument("--port",default=28011,type=int)
    args=parser.parse_args()
    listing=subprocess.check_output([args.nm,"-n","-C",args.elf_symbols],text=True)
    sym={}
    for line in listing.splitlines():
        parts=line.split(maxsplit=2)
        if len(parts)==3:
            sym[parts[2]]=int(parts[0],16)
    deadline=time.monotonic()+300
    while True:
        try:
            sock=socket.create_connection(("127.0.0.1",args.port),timeout=10)
            break
        except ConnectionRefusedError:
            if time.monotonic()>=deadline:
                raise TimeoutError("PCSX2 PINE did not start listening")
            time.sleep(.2)
    with sock:
        while time.monotonic()<deadline:
            try:
                scene,stamp=words(sock,[sym["heightflight::(anonymous namespace)::scene"],sym["g_frameStamp"]])
                if 0x100000<scene<0x1f00000 and stamp>3:
                    verify_pose(sock,sym)
                    break
            except ValueError:
                pass  # The PINE server can start before EE memory and the camera are ready.
            time.sleep(.2)
        else:
            raise TimeoutError("The expected live camera was not found")
        if "cameraRowsReady" in sym:
            while words(sock,[sym["cameraRowsReady"]])!=(64,):
                if time.monotonic()>deadline:
                    raise TimeoutError("Incomplete counter table")
                time.sleep(.2)
            counters(sock,sym,args.output)
        else:
            period(sock,sym,3)
            with args.output.open("x",newline="") as stream:
                writer=csv.writer(stream)
                writer.writerow(("window","frames","ee_ticks","host_seconds"))
                for i in range(1,4):
                    writer.writerow((i,*period(sock,sym,3)))
