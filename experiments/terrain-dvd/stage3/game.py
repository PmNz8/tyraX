"""Build, independently reproduce and fly the selected ordinary DVD."""
import argparse,hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
def main(a):
    a.out.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location('serial_disc',a.stage1/'controls/named_disc.py')
    writer=importlib.util.module_from_spec(spec);spec.loader.exec_module(writer)
    env=dict(os.environ,TYRAX_STAGE1=str(a.stage1),TYRAX_WINDOW_PAD_DIR=str(a.stage1/'controls'),
        ZSTD_DLL=os.environ.get('ZSTD_DLL') or str(a.repo/'.tyrax-tools/msys64/ucrt64/bin/libzstd.dll'),TYRAX_FLIGHT_UNPACED='0')
    def call(*args):
        with (a.out/'commands.log').open('a') as h:
            print(subprocess.list2cmdline(list(map(str,args))),file=h,flush=True)
            subprocess.run(list(map(str,args)),stdout=h,stderr=subprocess.STDOUT,check=True,env=env)
    build=a.out/'build'
    if not (build/'manifest.json').exists():
        call(sys.executable,'-B',BASE/'quiet/build_fixture.py','--kit',a.stage1,'--repo',a.repo,
            '--library',a.library,'--project','s2final','--src',a.overlay,'--out',build)
    elf=build/'bin/t2m.elf';config=a.out/'QTEST.CFG'
    config.write_text('0 15000 2000 0 0 0 0 0 0 0 -1 1 0 1 0\n',encoding='ascii')
    binary=writer.compile_writer(a.repo,a.out);writer.compile_writer=lambda *args:binary
    kw=dict(repo=a.repo,elf=elf,assets=a.stage1/'reference_native/game/measured',index=a.pack/'QINDEX.BIN',
        geometry=a.pack/'QGEOM.BIN',root_file=['QTEST.CFG='+str(config)])
    iso=a.out/'Skalna-Dolina-etap3.iso';other=a.out/'independent.iso'
    for path in (iso,other):writer.build(argparse.Namespace(**kw,output=path))
    assert hashlib.sha256(iso.read_bytes()).digest()==hashlib.sha256(other.read_bytes()).digest()
    if a.build_only:return
    guest=a.out/'guest'
    if not (guest/'run.json').exists():
        call(sys.executable,'-B',a.stage1/'disc/run_disc.py','--iso',iso,'--out',guest,'--host-tools',a.stage1/'reference_native/repro',
          '--cache',os.environ.get('TYRAX_DVD_RUNTIME') or a.repo/'build-terrain-2m/emulator','--verify-entry','--symbols',elf.with_suffix('.elf.sym'),
          '--control-test',Path(__file__).with_name('flight_probe.py'),'--timeout','420')
    proof=json.loads((guest/'run.json').read_text());flight=json.loads((guest/'controls/flight.json').read_text())
    assert proof['passed'] and flight['passed'] and flight['CRC']==0 and flight['readCount'] and flight['submits']
    assert proof['image_sha256']==hashlib.sha256(iso.read_bytes()).hexdigest()
    assert proof['embedded_elf']['sha256']==hashlib.sha256(elf.read_bytes()).hexdigest()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('stage1','repo','library','pack','overlay','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--build-only',action='store_true');main(p.parse_args())
