"""Export unannotated GS frames for the matched event analysis, with pixel checks."""
import csv
import numpy as np
from PIL import Image
from events17 import RESULTS, grab, Y, read_json, save, predicate, luma
from visual17 import OUT, put

TABLES=RESULTS/'tables'
SIDES=['C16b','C17']


def pixels(folder,pic,step,point):
    col,row=point
    assert pic.shape[:2]==(448,448)
    assert 8<col<440 and 8<row<440
    info=put(pic,folder/(str(step)+'.png'))
    with Image.open(OUT/info['name']) as image:
        check=np.asarray(image.convert('RGB'))
    assert np.array_equal(check,pic[:,:,:3])
    return dict(file=info,step=step,col=col,row=row,
                luma=[luma(check,col,row,k) for k in (1,3,5)])


def export():
    tasks=read_json(TABLES/'events17-sites.json')['tasks']
    assert read_json(TABLES/'events17-source.json')['gate']==predicate(tasks)
    report=read_json(TABLES/'events17.json')
    with (TABLES/'events17.csv').open(encoding='utf-8',newline='') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==report['total']
    data=[]
    files=set()
    for name,tests in sorted(tasks.items()):
        group=[r for r in rows if r['label'] in {q['label'] for q in tests}]
        assert len(group)==sum(len(t['marks']) for t in tests)
        matches=[r for r in group if r['status']=='paired']
        if not matches:continue
        streams=grab(name,tests)
        for rec in matches:
            assert rec['sameTransition']=='True'
            k=int(rec['k'])
            test=next(t for t in tests if t['label']==rec['label'])
            mark=next(m for m in test['marks'] if m['k']==k and
                      max(abs(m[v]-float(rec[v])) for v in ('x','z'))<1e-5)
            assert abs(mark['delta']-float(rec['mesh']))<1e-5
            sample=dict(case=name,arm=rec['arm'],label=rec['label'],mesh=mark,frames={},
                        margin=[float(rec['margin'+str(i)]) for i in range(2)])
            for side,(states,pics) in streams.items():
                target=int(rec[side+'Tick'])
                where=OUT/'events'/name.split('-events_')[0]/side
                pair=[]
                for i,t in enumerate((target-1,target)):
                    assert not states[t]['parts'] and states[t]['cap']==7168
                    pos=(int(rec[f'col{i}']),int(rec[f'row{i}']))
                    frame=pixels(where,pics[t],t,pos)
                    frame['exposure']=list(pics).index(t)
                    for width,value in zip((1,3,5),frame['luma']):
                        expected=float(rec[side+'_'+str(width)+('After' if i else 'Before')])
                        assert abs(value-expected)<1e-5
                    pair.append(frame)
                    files.add(frame['file']['name'])
                sample['frames'][side]=pair
            assert set(sample['frames'])==set(SIDES)
            data.append(sample)
    count=len({(s['case'],s['frames']['C17'][1]['step'],s['mesh']['x'],s['mesh']['z']) for s in data})
    assert count==report['unique'] and len(data)==report['counts'].get('paired',0)
    save(TABLES/'events17-frames.json',dict(weights=Y.tolist(),distinct=count,files=len(files),records=data))
    print('Matched observations',len(data),'distinct',count,'read-back PNGs',len(files))


if __name__=='__main__':
    export()
