"""Assemble the compact release from actually completed runs and their immutable inputs."""
import argparse,gzip,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
HERE=Path(__file__).parent
def sha(data):return hashlib.sha256(data).hexdigest()
def get(p):return json.loads(p.read_bytes())
def write(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
def dump(p,x):write(p,(json.dumps(x,indent=2)+'\n').encode())
def cp(src,dst):assert src.is_file(),src;write(dst,src.read_bytes())
def setfiles(src,dst,names):
    for n in names:cp(src/n,dst/n)
def globcopy(src,dst,patterns):
    for pat in patterns:
        for p in src.glob(pat):
            if p.is_file():cp(p,dst/p.relative_to(src))
def archive_run(src,dst,raw=False):
    rec=get(src/'guest/run.json');assert rec['passed'],src
    globcopy(src,dst,['*.CFG','test.layout.json','guest/*.json','guest/frames.csv.gz','guest/cache-frames.csv.gz','guest/settings.ini','derived/*.gz','derived/*.json','derived/optical-events.csv'])
    if raw:
        b=(src/'guest/payload.bin').read_bytes()
        assert sha(b)==rec['payload_sha256']
        write(dst/'guest/payload.bin.gz',gzip.compress(b,compresslevel=5,mtime=0))
def collect(a):
    w,o,z=a.work,a.out,a.stage2
    cp(w/'reference/controls.json',o/'controls/inputs.json')
    setfiles(HERE,o,['verify_stage3.py','restore_overlay.py'])
    cp(HERE/'repro_stage3.md',o/'repro.md');cp(HERE/'game_stage3.md',o/'game/README.md')
    archive_run(w/'q2/q2-pace40',o/'controls/q2-original-paced40')
    archive_run(w/'runs/trace/pace40-stop-resume',o/'controls/q2-trace',True)
    globcopy(w/'baseline-witness',o/'stability/Q2',['*.json','*.gz'])
    cp(w/'host/Q2/checkpoint.txt',o/'stability/checkpoint.txt')
    variants=['S1','S1b','S1c','S2','S3','S2b','S3b']
    ovs={k:w/('overlay-'+k) for k in variants+['trace']}
    ovs.update(Q2=w/'reference/q2-overlay',film=w/'film-overlay-S3b')
    ovs.update({f'ready-{v}':w/('overlay-ready-'+v) for v in ('Q2','S1c')})
    for k in ('S2','S3','S2b','S3b'):ovs['ram-'+k]=w/('composed-ram-'+k)
    overlays={}
    for k,d in ovs.items():
        assert d.is_dir(),d
        files={}
        for p in sorted(d.iterdir()):
            if not p.is_file():continue
            b=p.read_bytes();s=sha(b);files[p.name]=s
            if not (o/'overlays/blobs'/s).is_file():write(o/'overlays/blobs'/s,b)
        assert 'qcut.hpp' in files and 'transaction.inc' in files
        overlays[k]=files
    dump(o/'overlays/index.json',overlays)
    builds={v:(w/('build-'+v),v) for v in variants+['trace']}
    builds.update({'ram-'+k:(w/('build-ram-'+k),'ram-'+k) for k in ('S2','S3','S2b','S3b')})
    builds.update(film=(w/'build-film-S3b','film'),playable=(w/'game/S3b/build','S3b'))
    builds.update({f'ready-{v}':(w/('build-ready-'+v),'ready-'+v) for v in ('Q2','S1c')})
    for k,(d,ov) in builds.items():
        man=get(d/'manifest.json')
        assert all(overlays[ov][n]==h for n,h in man['overlay_sources'].items()),(k,[(n,h,overlays[ov].get(n)) for n,h in man['overlay_sources'].items() if overlays[ov].get(n)!=h])
        assert sha((d/'bin/t2m.elf').read_bytes())==man['elf_sha256']
        cp(d/'manifest.json',o/'builds'/(k+'.json'))
    for v in ['Q2']+variants:
        h=w/'host'/v
        globcopy(h,o/'host'/v,['host.json','*.csv.gz','*.needs'])
        if v!='Q2' and (w/'runs'/v).is_dir():
            globcopy(w/'check'/v,o/'stability'/v,['*.json','*.gz'])
            globcopy(w/'reason'/v,o/'reasons'/v,['*.json','*.gz'])
            for folder in (w/'runs'/v).iterdir():
                if folder.name=='writer':continue
                if (folder/'guest/run.json').is_file():archive_run(folder,o/'runtime/pilots'/v/folder.name,raw=v in ('S1c','S2b','S3b') and ('rich' in folder.name or 'stop-resume'==folder.name))
        if (w/'scene'/v).is_dir():
            globcopy(w/'scene'/v,o/'quality'/v,['seven.json']+(['*.png'] if v in ('Q2','S3b') else []))
            globcopy(w/'quality'/v,o/'quality'/v,['*/guest-depth.json'])
    for k in ('S2','S3'):
        sc=w/'scale'/('final-'+k)
        globcopy(sc,o/'scaling'/k,['*.json','*.csv.gz','*.cut','*.png'])
    cp(w/'tests/checks.json',o/'scaling/checks.json')
    if (w/'scale/equivalent.json').is_file():cp(w/'scale/equivalent.json',o/'scaling/equivalent.json')
    for d in (w/'cold/S3b').iterdir():
        if (d/'guest/run.json').exists():archive_run(d,o/'runtime/cold'/d.name)
    cp(w/'cold/S3b/plan.json',o/'runtime/cold/plan.json')
    for v in ('S1c','S2b'):
        for d in (w/'clean'/v).iterdir():
            if (d/'guest/run.json').exists():archive_run(d,o/'runtime/clean-pilots'/v/d.name)
    globcopy(w/'clocks',o/'clocks',['**/*.json','*.csv','*.csv.gz'])
    for v in ('Q2','S1c','S2b','S3b'):
        globcopy(w/'deadlines'/v,o/'deadlines'/v,['*/*.json','*/*.gz'])
    cp(z/'stream/feasible-strip-20.csv.gz',o/'deadlines/targets-20.csv.gz');cp(z/'stream/feasible-strip-40.csv.gz',o/'deadlines/targets-40.csv.gz')
    for v in ('S2b','S3b'):
        r=w/'ram'/v
        for d in (r/'runs').iterdir():
            if (d/'guest/run.json').exists():archive_run(d,o/'ram'/v/'runs'/d.name)
        globcopy(r/'ledger',o/'ram'/v/'ledger',['*.json','*.csv','*.gz'])
        globcopy(r,o/'ram'/v,['cache-window.json'])
        ext=w/'extra'/v
        for name in ('ready','cold','fault'):archive_run(ext/name,o/'controls'/v/name,True)
        cp(ext/'controls.json',o/'controls'/v/'controls.json')
    for v in ('Q2','S1c'):
        ext=w/'extra'/v
        for name in ('ready','cold'):archive_run(ext/name,o/'controls'/v/name,True)
        cp(ext/'controls.json',o/'controls'/v/'controls.json')
    fp=w/'film/S3b'
    for d in (fp/'pictures').iterdir():cp(d,o/'quality/GS'/d.name)
    cp(fp/'coverage/scene-horizon.json',o/'quality/GS/scene-horizon.json')
    globcopy(w/'scene/S3b-GS',o/'quality/GS/reconstructed',['seven.json','*.png'])
    for n in ('strip-GS-legacy','strip-GS-central'):archive_run(fp/n,o/'quality/GS/receipts'/n)
    globcopy(w/'popping/S3b',o/'quality/popping',['*.png','*.json'])
    cp(w/'stability.png',o/'stability/hold-and-restart.png')
    game=w/'game/S3b';g=o/'game'
    cp(game/'build/bin/t2m.elf',g/'Skalna-Dolina-etap3.elf')
    cp(game/'Skalna-Dolina-etap3.iso',g/'Skalna-Dolina-etap3.iso')
    cp(game/'Skalna-Dolina-etap3.layout.json',g/'layout.json')
    assert (game/'independent.iso').read_bytes()==(g/'Skalna-Dolina-etap3.iso').read_bytes()
    cp(game/'guest/run.json',g/'run.json');cp(game/'guest/controls/flight.json',g/'flight.json')
    cp(game/'guest/iop-modules.json',g/'iop-modules.json');cp(game/'guest/settings.ini',g/'settings.ini')
    cp(game/'QTEST.CFG',g/'QTEST.CFG')
    globcopy(w/'plans',o/'plans',['*.json'])
    git=lambda *c:subprocess.check_output(['git','-C',str(HERE.parents[2]),*map(str,c)],text=True).strip()
    base='7c9e449d9bfe77c8e18c58bd833c671bb5e7c0df';branch='codex/quadtree-dvd-stage3-scheduler'
    assert git('branch','--show-current')==branch and not git('status','--porcelain')
    git('diff','--check',base,'HEAD')
    pd=o/'patches';pd.mkdir(parents=True,exist_ok=True)
    git('bundle','create',pd/'stage3.bundle','refs/heads/'+branch,'^'+base)
    verify=git('bundle','verify',pd/'stage3.bundle')
    changes=[dict(commit=h,tree=git('rev-parse',h+'^{tree}'),subject=git('log','-1','--format=%s',h)) for h in git('rev-list','--reverse',base+'..HEAD').splitlines()]
    with tempfile.TemporaryDirectory(dir=w,prefix='index-replay-') as scratch:
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(scratch)/'index'))
        cmd=['git','-C',str(HERE.parents[2])]
        subprocess.run(cmd+['read-tree',base],env=env,check=True)
        for entry in changes:
            patch=subprocess.check_output(cmd+['show','--format=','--binary','--full-index','--no-ext-diff',entry['commit']])
            subprocess.run(cmd+['apply','--cached','--whitespace=nowarn','-'],input=patch,check=True,env=env)
            tree=subprocess.check_output(cmd+['write-tree'],env=env,text=True).strip()
            assert tree==entry['tree'],entry
    dump(pd/'commits.json',dict(base=base,branch=branch,head=git('rev-parse','HEAD'),commits=changes,independentlyReplayedTrees=len(changes),bundleSHA256=sha((pd/'stage3.bundle').read_bytes()),verified=verify))
    if (w/'diagnostic-builds.tar.xz').is_file():cp(w/'diagnostic-builds.tar.xz',o/'builds/diagnostic-builds.tar.xz')
    cp(w/'diagnostic-members.json',o/'builds/diagnostic-members.json')
    cp(w/'report.md',o/'report.md')
    for q in ['clocks/S3b-full.json','ram/S3b/ledger/high-water.json','controls/S3b/controls.json','quality/GS/scene-horizon.json','quality/popping/popping.json','builds/diagnostic-builds.tar.xz']:
        assert (o/q).is_file(),q

def seal(a):
    from verify_stage3 import main as verify
    o=a.out;index={}
    for f in sorted(o.rglob('*')):
        if f.is_file() and f!=o/'manifest.json':index[f.relative_to(o).as_posix()]=dict(bytes=f.stat().st_size,sha256=sha(f.read_bytes()))
    dump(o/'manifest.json',dict(format=1,files=index))
    final=a.archive;tmp=final.with_name(final.name+'.partial')
    with ZipFile(tmp,'w',ZIP_DEFLATED,compresslevel=8) as z:
        for path in sorted([*index,'manifest.json']):z.write(o/path,path)
    verify(tmp)
    if final.exists() and sha(final.read_bytes())!=sha(tmp.read_bytes()):raise FileExistsError(final)
    os.replace(tmp,final)
    print(sha(final.read_bytes()),final.stat().st_size,final)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','stage2','out','archive'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();collect(a);seal(a)
