"""Common locations. The recoverable C17c parent stays read-only."""
from pathlib import Path
import os,json,hashlib,sys,subprocess,time
import psutil

HERE=Path(__file__).resolve().parent
key=lambda k:Path(os.environ[k]).resolve()
PARENT=key('H18_PARENT')
MODELS=key('H18_MODELS')
SOURCE17=key('H18_17')
AREA=key('H18_LAB')
DATA=key('H18_DATA')
BAKE=key('H17_BAKE')
INPUT=key('H2SRC')
MASTER=INPUT/'gen/H2-32768.f32'
BASE=key('H17_BASE')
WORK=key('H2WORK')
RESULTS=key('H9_RESULTS')
GATE=key('H16_BASE')
PIN='bf9b09c2ed2fcbed56e925ab05ebc314f859456d'
def doc(p):return json.loads(Path(p).read_bytes())
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(s):return hashlib.sha256(s).hexdigest()
def write(p,b):
    if isinstance(b,str):b=b.encode('utf8')
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():
        if sha(p)!=digest(b):raise FileExistsError(p)
    else:
        with p.open('xb') as f:f.write(b)
    return p
def jsonbytes(d):return (json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def save(p,d):return write(p,jsonbytes(d))
def entry(p):return dict(bytes=p.stat().st_size,sha256=sha(p))
def signature(d):return digest(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def measure(args,**kw):
    before=time.perf_counter()
    p=psutil.Popen(list(map(str,args)),**kw)
    rss=private=0
    while p.poll() is None:
        try:
            v=p.memory_info()
            rss=max(rss,v.rss,getattr(v,'peak_wset',0))
            private=max(private,getattr(v,'peak_pagefile',0))
        except psutil.NoSuchProcess:break
        time.sleep(.04)
    if p.wait()!=0:raise subprocess.CalledProcessError(p.returncode,args)
    return dict(seconds=time.perf_counter()-before,peakResident=rss,peakPrivate=private)
def host_tool(stem,out):
    out.mkdir(parents=True,exist_ok=True)
    exe=out/(stem+'.exe')
    flags=['-std=c++17','-Wall','-Wextra','-O3','-mavx2','-fno-math-errno','-ffp-contract=off',
           '-static','-Wl,--no-insert-timestamp','-I'+str(SOURCE17)]
    subprocess.run(['g++',*flags,str(HERE/(stem+'.cpp')),'-o',exe],check=True)
    return exe
