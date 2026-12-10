"""Instrument the three full walks only. Change scope flags and nothing in a frame."""
from bench6 import *
import struct,hashlib,gzip,json
def profile(work,out):
    dst=out/'source'
    for f in [*native.SOURCES]:
        (dst/f).parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(D/f,dst/f)
    meta=verify5.load(D/'ee/replay.json.gz')
    blob=bytearray((D/'ee/replay.bin').read_bytes())
    plan=verify5.load(D/'plan.json');plan['screen']=['walk7168','walk4500','walk3000']
    for t in meta['tapes']:
        assert struct.unpack_from('<I',blob,t['offset'])[0]==t['id']
        struct.pack_into('<I',blob,t['offset']+24,int(t['name']in plan['screen']))
    meta['sha256']=hashlib.sha256(blob).hexdigest()
    (dst/'ee').mkdir(exist_ok=True)
    (dst/'ee/replay.bin').write_bytes(blob)
    (dst/'ee/replay.json.gz').write_bytes(gzip.compress(json.dumps(meta).encode(),mtime=0))
    (dst/'plan.json').write_text(json.dumps(plan,indent=2)+'\n',newline='\n')
    native.D=verify5.D=dst
    for tag,control in [('ProfileD','D2'),('ProfileF','Both')]:
        key=tag+'-screen-time';folder=out/key
        if not (folder/'H4.done').is_file():native.execute(work,out,tag,'screen',0)
        shutil.copyfile(work/'boots'/key/'elf/H6.profile',folder/'H6.profile')
        verify5.compare(folder,work,D/'results/bench'/(control+'-all-check'))
if __name__=='__main__':profile(*(Path(p).resolve()for p in sys.argv[1:3]))
