"""Check the real feed against the scale assumed by the signed residual path."""
from report6 import *
import subprocess
def test(src,work):
    f=src/'gen/H2-32768.f32'
    with f.open('rb') as raw:h=hashlib.file_digest(raw,'sha256').hexdigest()
    assert h==json.loads((R/'preflight.json').read_text())['master']['gen/H2-32768.f32']['sha256']
    a=np.memmap(f,'<f4','r',shape=(16385,16385))
    zeros=0;least=math.inf
    for part in np.array_split(a,128):
        assert np.isfinite(part).all() and part.min()>=0 and part.max()<=841.5
        zeros+=int((part==0).sum());least=min(least,float(part.min(where=part>0,initial=np.inf)))
    assert least>=np.finfo('f4').tiny
    exe=work/'numeric6.exe'
    args=['g++','-std=c++17','-O3','-DH5_MODE=12','-Wall','-Wextra','-ffp-contract=off','-static','numbertest.cpp']
    subprocess.run(args+['-o',exe],check=True,cwd=D)
    record=dict(master=h,samples=a.size,zero=zeros,smallestPositive=least,max=float(a.max()),compiler=args,
                commandOutput=subprocess.check_output([exe],text=True).strip())
    data('numbers.json',record);print(record)
if __name__=='__main__':test(*map(Path,sys.argv[1:3]))
