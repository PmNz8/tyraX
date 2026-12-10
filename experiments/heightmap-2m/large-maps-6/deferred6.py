"""Control for HostFS logging during DVD requests. Same guest, extra recorder-only BSS."""
from campaign6 import *
TESTS=[name+'-'+str(i) for i in range(1,4)for name in ('flight','traverse','color','texture','walk4500','walk3000')]
def one(work,out,image,key):
    config=' '.join(map(str,CASES[key.split('-')[0]]))
    if not (work/key/'elf/H6.done').exists():run(D/'game/deferred/H6.elf',work/key,image,config)
    assert (work/key/'elf/H6.done').stat().st_size==40
    collect(work,out,key)
    assert 'H6 deferred' in (out/key/'guest.txt').read_text()
if __name__=='__main__':
    work,out,image=map(lambda x:Path(x).resolve(),sys.argv[1:4])
    assert sha(image)==json.loads((D/'game/disc.json').read_text())['sha256']
    for key in sys.argv[4:] or TESTS:one(work,out,image,key)
