"""Build isolated Stage 3 overlays and run only the explicitly selected cases."""
from pathlib import Path
import sys, subprocess, zipfile, shutil, json
HERE=Path(__file__).resolve().parent
S3=HERE.parent/'stage3'
sys.path.insert(0,str(S3))
import experiment
from compact import replace,between,write,sha,read,save,runner,MAIN,setup,decode,metrics,MS,profile,paired,boot,np,differences
from qualify import WIN,ELF
from primary import load_size,stat,process,WINDOWS,ROUTES,merge
from observe import event,pivots,trace
SHORT=['flight','turn','pivot']
REF='runs/s3-'+WIN
PARENT='5607b6f5449634fc205ac3bb7bff429a6a56a2f8'

def base(w):
    root=w/'stage4/original'
    path=root/'stage3'/WIN
    meta=read(S3/'results/manifest.json')
    assert meta['winner']==ELF
    with zipfile.ZipFile(S3/'results/game.zip') as archive:
        for name,digest in meta['game'].items():
            if not (root/name).exists():archive.extract(name,root)
            assert sha(root/name)==digest
    with zipfile.ZipFile(S3/'results/measurements.zip') as archive:
        addr=json.loads(archive.read(REF+'/flight/guest/run.json'))['mailbox_address']
    script=runner(path,True)
    write(script,replace(script.read_text(),'0x455fb8',hex(addr)))
    return path

def build_path(w,tag):return w/'stage4'/tag
def runs(w,tag):return w/'runs'/('s4-'+tag)
def archive3(w):
    dest=w/'stage4/original'
    if not (dest/REF/'play/guest/run.json').is_file():
        with zipfile.ZipFile(S3/'results/measurements.zip') as archive:
            for name in archive.namelist():
                if name.startswith(REF):archive.extract(name,dest)
    return dest/REF
def call(w,path,script,*args):
    subprocess.run([sys.executable,'-B',path/script,w,*args],check=True)
def cases(w,tag,items):
    path=base(w) if tag.startswith('ref') else build_path(w,tag.removesuffix('-repeat'))
    if items==['screen']:items=SHORT
    if items==['all']:items=MAIN+['zero-'+k for k in ROUTES]+['central','legacy','play','bad']
    call(w,path,'run.py','--label','s4-'+tag,*items)

if __name__=='__main__':
    w=Path(sys.argv[1]).resolve()
    tag=sys.argv[2]
    items=sys.argv[3:]
    if tag=='controls':
        for name in ['ref1','ref2','ref3']:cases(w,name,SHORT)
        cases(w,'ref1',['zero-'+k for k in SHORT])
    else:
        if 'build' in items:
            from trials import make
            make(w,tag)
            items.remove('build')
        if items:cases(w,tag,items)
