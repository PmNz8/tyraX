"""Read the published raw transfers directly, without the SDK or fixture."""
from pathlib import Path
import struct,sys,zipfile,csv,json,hashlib
rows="""due set submittedArea unused x y z atX atY atZ wait ended loop end stall plan prepare morph submit native pack terrain
fence deferred triangles packages records cacheMisses nativePrepared morphUpdates packWrites surfaceRepacks logicalBytes bankBytes
tileRecycles sequence recording address present flips read0 read1 bufferRecycles poolFences logicalSlots banks prepareFallbacks
readinessFallbacks agedFallbacks heapHigh writtenRecords replayFrames prepareFailures publications activeNodes retries""".split()
rows+=[f"{k}{i}" for k in ("tri","drawn") for i in range(7)]
rows+="firstDraws maxAge returns maxReturn cancelled root fullTris visit recycle".split()
mem="""frame ticks heap free ram high top aux grave graveN entries table retained boxes stamps scratch terrainBaked terrainBounds
crossSlots crossBounds active pinned pending cached retired largest freeArena gaps used peak held waiting evictions refusals waste records stack""".split()
folder=Path(sys.argv[1])
folder.mkdir(exist_ok=True,parents=True)
with zipfile.ZipFile(Path(__file__).parent/"results/measurements.zip") as z:
    for case in sys.argv[2:] or ["H2/T1-1"]:
        path="runs/"+case+"/guest/"
        data=z.read(path+"payload.bin")
        assert hashlib.sha256(data).hexdigest()==json.loads(z.read(path+"run.json"))["payload_sha256"]
        h=struct.unpack_from("<48I",data)
        assert h[19]==len(data) and h[20]==336 and h[24]==148
        offset=192
        for tag,n,keys,fmt in [("frames",h[1],rows,"<4Q6f69I4x"),("memory",h[23],mem,"<37I")]:
            with (folder/(case.replace("/","-")+"-"+tag+".csv")).open("w",newline="") as stream:
                writer=csv.writer(stream)
                writer.writerow((["frame","workMs","periodMs","newVertices","newTriangles"] if tag=="frames" else [])+keys)
                for i in range(n):
                    a=struct.unpack_from(fmt,data,offset)
                    offset+=struct.calcsize(fmt)
                    assert len(a)==len(keys)
                    prefix=[]
                    if tag=="frames":
                        prepared=a[keys.index("nativePrepared")]
                        prefix=[i,(a[12]-a[10])/294912,(a[1]-last)/294912 if i else 0,81*prepared,128*prepared]
                        last=a[1]
                    writer.writerow([*prefix,*a])
        print(case,h[1],h[23])
