"""Keep the archived EE compiler, loader and binary verifier for all comparisons."""
from pathlib import Path
import sys,shutil
D=Path(__file__).resolve().parent
OLD=D.parent/'large-maps-5'
sys.path.insert(0,str(OLD))
import native,verify5
native.D=verify5.D=D
native.TAGS=native.TAGS[:8]+['D2','Emit','Bounds','List','Both','ProfileD','ProfileF']
native.SOURCES=list(native.SOURCES[:-1])+['bench6.py','timers.hpp']
def one(work,out,key):
    tag,scope,job=key.split('-')
    assert job in ('check','time')
    folder=out/key
    if not (folder/'H4.done').is_file():native.execute(work,out,tag,scope,int(job=='check'))
    profile=work/'boots'/key/'elf/H6.profile'
    if profile.is_file():shutil.copyfile(profile,folder/profile.name)
    reference=out/native.label(tag,scope,1) if job=='time' else None
    if tag.startswith('Profile'):
        reference=out/native.label('D2' if tag=='ProfileD' else 'Both','all',1)
    return verify5.compare(folder,work,reference,(folder/'measure.json.gz').is_file())
if __name__=='__main__':
    work,out=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    for key in sys.argv[3:]:one(work,out,key)
