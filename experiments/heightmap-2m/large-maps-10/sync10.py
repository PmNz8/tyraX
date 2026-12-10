"""Single-factor emulator diagnostic. Both arms still drain and issue one GS FINISH."""
from lab10 import *
from protocol10 import disc
import guest6
if __name__=='__main__':
    disc()
    ref=load(N/'results/live/speed40-1_2_1_3/run.json')
    original=guest6.D
    a=original/'benchmark-profile.ini'
    assert sha(a)==ref['profile'] and a.read_bytes().count(b'vuThread = true')==1
    work=W/'profile-no-mtvu';work.mkdir(exist_ok=True)
    b=work/a.name;b.write_bytes(a.read_bytes().replace(b'vuThread = true',b'vuThread = false'))
    for tag,on in [('on',True),('off',False)]:
        label='long40-'+tag+'_2_1_3'
        guest6.D=original if on else work
        try:old.launch('split',[label])
        finally:guest6.D=original
        dest=R/'split'/label
        shutil.copyfile(W/'runs/split'/label/'host.json',dest/'host.json')
        info=load(dest/'run.json')
        for k in ['bios','application','gs','cpu']:assert info[k]==ref[k]
        assert info['speed']==dict(ref['speed'],vuThread=str(on).lower())
        assert info['profile']==sha(a if on else b) and info['hostfs']
        if not on:shutil.copyfile(b,dest/'profile.ini')
