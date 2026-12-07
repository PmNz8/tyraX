"""Pair early S3b uninstrumented and diagnostic frames by their recorded state."""
import argparse,csv,gzip,json
from pathlib import Path
import numpy as np
def main(w,out):
    out.mkdir(parents=True,exist_ok=True);rr=[]
    for name in ('central','legacy'):
        def rows(where):
            with gzip.open(w/where/(name+'-hot')/'guest/frames.csv.gz','rt') as h:return list(csv.DictReader(h))
        a,b=rows('baseline-hot'),rows('profile-runs')
        keys=['q_drawHash','q_cutHash','q_revision','q_records','q_queue','q_liveBytes','q_retiredBytes','q_ready','q_flags']
        frames=[i for i in range(1,240) if all(a[i][k]==b[i][k] for k in keys)]
        for active in (True,False):
            match=[i for i in frames if (i==120)==active]
            if not match:continue
            left=np.array([int(a[i]['q_select']) for i in match])/294912
            right=np.array([int(b[i]['q_select']) for i in match])/294912
            rr.append(dict(route=name,armed=active,frames=match,baselineMedianMs=float(np.median(left)),instrumentMedianMs=float(np.median(right)),
                           medianPairedDeltaMs=float(np.median(right-left)),minDeltaMs=float((right-left).min()),maxDeltaMs=float((right-left).max())))
    (out/'overhead.json').write_text(json.dumps(rr,indent=2));print([(d['route'],d['armed'],len(d['frames']),d['medianPairedDeltaMs']) for d in rr])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('work',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.work,a.out)
