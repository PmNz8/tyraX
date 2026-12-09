"""Pack one tracked experiment directory and its immutable master. Re-read all members."""
import hashlib,json,subprocess,sys,zipfile
from pathlib import Path
from datetime import datetime
HERE=Path(__file__).resolve().parent
def sha(f):return hashlib.file_digest(f,'sha256').hexdigest()
def digest(path):
    with path.open('rb') as f:return sha(f)
def git(*args):
    return subprocess.check_output(['git',*args],cwd=HERE.parent).decode().strip()
def verify(path):
    with zipfile.ZipFile(path) as z:
        j=json.loads(z.read('PACKAGE.json'))
        assert sorted(z.namelist())==sorted(['PACKAGE.json',*j['members']])
        for k,r in j['members'].items():
            assert z.getinfo(k).file_size==r['bytes']
            with z.open(k) as f:assert sha(f)==r['sha256'],k
        assert j['members']['gen/H2-32768.f32']['sha256']==json.loads(z.read('large-maps-1/data/master.json'))['sha256']
        print('verified',len(j['members']),'members plus PACKAGE.json, commit',j['commit'])
    return digest(path)
def pack(work,path):
    assert not git('status','--porcelain','--','.'),'Commit the measured tree before packaging'
    files={name:HERE.parent/name for name in git('ls-files','-z','--','.').split('\0') if name}
    master='gen/H2-32768.f32'
    files[master]=work/master
    assert digest(files[master])==json.loads((HERE/'data/master.json').read_text())['sha256']
    frozen=json.loads((HERE/'backup.json').read_text())
    for name,r in frozen['materials'].items():assert digest(files[name])==r['sha256']
    items={}
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for name,f in files.items():
            items[name]=dict(bytes=f.stat().st_size,sha256=digest(f))
            z.write(f,name)
        z.writestr('PACKAGE.json',json.dumps(dict(start='large-maps-1/README.md',report='large-maps-1/REPORT.md',
            commit=git('rev-parse','HEAD'),stage4=frozen['delivery'],members=items),indent=2)+'\n')
    result=verify(path)
    path.with_suffix(path.suffix+'.sha256').write_text(result+'  '+path.name+'\n',encoding='ascii')
    print(path,path.stat().st_size,result)
if __name__=='__main__':
    if len(sys.argv)==2:print(verify(Path(sys.argv[1])))
    else:pack(Path(sys.argv[1]),Path(sys.argv[2]))
