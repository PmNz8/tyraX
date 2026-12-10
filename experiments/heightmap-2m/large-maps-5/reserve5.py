"""Independent replacement holdout after the walk revealed a port error."""
from pathlib import Path
import json,shutil,sys
import tape,native,verify5
D=native.D
def main(src,work,out,action):
    # Reuse the frozen encoder. Preserve the 33 preflight comparisons, then
    # run only the new continuous tape via the already defined 'long' scope.
    extra=dict(valley=['valley',0,401])
    if action=='capture':
        tape.shutil=shutil
        tape.STUDY.update(additional=extra,long=list(extra))
        tape.capture5(src,work,out/'ee')
        meta=out/'ee/replay.json.gz'
        r=tape.read(meta)
        r.update(replacement=extra,driver=native.sha(D/'reserve5.py'))
        tape.dump(meta,r)
        return
    mirror=work/'mirror'
    (mirror/'ee').mkdir(parents=True,exist_ok=True)
    shutil.copyfile(D/'plan.json',mirror/'plan.json')
    for name in ['ee/replay.bin','ee/replay.json.gz']:
        shutil.copyfile(out/name,mirror/name)
    rec=json.loads((D/'results/native/D2-all-time/build.json').read_text())
    for name,digest in rec['source'].items():
        assert native.sha(D/name)==digest
        shutil.copyfile(D/name,mirror/name)
    native.D=verify5.D=mirror
    assert tape.read(mirror/'ee/replay.json.gz')['replacement']==extra
    for check in [1,0]:
        key=native.label('D2','long',check)
        folder=out/'native'/key
        if action=='run':
            if not (folder/'H4.done').is_file():
                native.execute(work,out/'native','D2','long',check)
        else:assert action=='verify'
        verify5.compare(folder,work,None if check else out/'native/D2-long-check',
                        action=='verify' or (folder/'measure.json.gz').is_file())
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:4]),sys.argv[4])
