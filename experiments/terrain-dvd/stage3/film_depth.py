"""Calculate the same native/sky depth metric using the separately captured GS draw lists."""
import argparse,json,re
from pathlib import Path
from quality import main as compare

def main(a):
    w=a.work
    patterns=(Path(__file__).resolve().parents[1]/'regular/regular_patterns.hpp').read_text()
    tris={int(m):int(t) for m,t in re.findall(r'\{strip16_(\d+), \d+, (\d+), \d+\}',patterns)}
    assert len(tris)==16
    dest=w/'quality/film-S3b'
    for route in ('central','legacy'):
        originals=json.loads((w/'quality/S3b'/route/'guest-depth.json').read_text())['samples']
        references={r['frame']:r for r in originals}
        film=json.loads((w/'film/S3b/pictures'/('strip-GS-'+route+'.json')).read_text())
        rows=[]
        for shot in film:
            r=references[shot['frame']]
            rows.append(dict(frame=shot['frame'],pose=shot['pose'],cut=shot['cut'],drawn=shot['draw'],records=shot['records'],
                triangles=sum(tris[m] for m in shot['draw'].values()),reference=r['reference']))
        d=dest/route;d.mkdir(parents=True,exist_ok=True)
        (d/'guest-depth.json').write_text(json.dumps(dict(samples=rows),indent=2))
    compare(argparse.Namespace(kit=a.stage1,helpers=a.helpers,pack=a.pack,depth=dest,out=w/'scene/S3b-GS'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','stage1','pack','helpers'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
