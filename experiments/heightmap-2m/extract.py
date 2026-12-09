"""Extract the canonical collision raster only from the verified Stage 4 archive."""
import hashlib, json, sys, tarfile, zlib
from pathlib import Path
import numpy as np

def sha(data):
    return hashlib.sha256(data).hexdigest()

def extract(archive):
    digest=sha(archive.read_bytes())
    assert digest=="4777f08ca44f754c63529e7a5ff8a20bb64d2beafb427e79ba4b2db6dde5dc68"
    with tarfile.open(archive) as kit:
        def read(name, expected):
            data=kit.extractfile("kit/reference_native/"+name).read()
            assert sha(data)==expected
            return data
        elf=read("game/measured/t2m.elf","8211dbaf8e657d86e9a71c429c43ecaab288f675118e20cee60a11d23f05ff33")
        raw=read("reference/scene/terrain-main.heights","6b0489b10870a6a94896e1145855378f572c4a595ba1a704ca892ec6e0db83c7")
    heights=np.frombuffer(elf,offset=3472824,count=513**2,dtype="<f4").reshape(513,513)
    txt=np.fromstring(raw.decode("ascii"),sep=" ")
    assert list(txt[:2])==[513,513]
    errors=np.abs(heights-txt[2:].reshape(513,513))
    points=heights[[0,0,-1,-1,256],[0,-1,0,-1,256]]
    assert errors.max()<.00054 and np.allclose(points,[151.827,137.758,64.3259,96.6567,54.4198],rtol=0,atol=.00005)
    payload=heights.tobytes()
    out=Path(__file__).parent/"inputs"
    out.mkdir(exist_ok=True)
    (out/"HEIGHT.BIN").write_bytes(payload)
    info=dict(base="34718723955d2e0590358758b1278b694764690b",kit=digest,elf=sha(elf),text=sha(raw),
              offset=3472824,sha256=sha(payload),crc32=zlib.crc32(payload),bytes=len(payload),dtype="<f4",
              origin=[-512,-512],spacing=2,units="m",axes=["+Z","+X"],samples=[513,513],cells=[512,512],
              points=points.tolist(),maxTextError=float(errors.max()),compared=errors.size)
    print(info)
    (out/"map.json").write_text(json.dumps(info,indent=2)+"\n",newline="\n")

if __name__=="__main__":
    extract(Path(sys.argv[1]))
