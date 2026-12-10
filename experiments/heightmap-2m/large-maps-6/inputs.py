"""Extend the pinned D2 encoder without changing the source service or clocks."""
from pathlib import Path
import sys,shutil
D=Path(__file__).resolve().parent
OLD=D.parent/'large-maps-5'
sys.path.insert(0,str(OLD))
import tape
def capture(src,work,dst):
    tape.shutil=shutil
    tape.STUDY=tape.read(D/'plan.json')
    tape.capture5(src,work,dst)
    path=dst/'replay.json.gz'
    obj=tape.read(path)
    obj.update(driver=tape.sha(D/'inputs.py'),plan=tape.sha(D/'plan.json'))
    runs={r['name']:r['rows'] for r in obj['tapes']}
    for a,b,c in zip(*(runs['walk'+k] for k in ('7168','4500','3000')),strict=True):
        for k in ('pose','ready','cache','state','selection','grid','boost'):
            assert a[k]==b[k]==c[k],(a['frame'],k)
    for name in ('walk4500','valley'):
        previous=OLD/('results/reserve/ee' if name=='valley' else 'ee')
        compare=next(t['rows'] for t in tape.read(previous/'replay.json.gz')['tapes']if t['name']==('holdout' if name=='walk4500' else name))
        assert [x['stream'] for x in compare]==[x['stream'] for x in runs[name]]
    tape.dump(path,obj)
    print('Three walks match in pose, state, source and phase. Matched valley and walk to D2.')
if __name__=='__main__':capture(*map(Path,sys.argv[1:4]))
