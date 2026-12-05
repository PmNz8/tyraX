"""Flatten the static geometry and exposure comparisons for reproducible inspection."""
import argparse
import csv
import json
from pathlib import Path


def main(folder):
    cases=json.loads((folder/'geometry-views/static-cuts.json').read_text())
    out=[]
    for row in cases:
        q=row['quality'];bands=q['radial']
        r={k:row[k] for k in ('n','case','reference','cap','selected','visible','triangles','listRecords','stripRecords','listPackages','stripPackages','transitionPeakSlots','transitionPeakBytes')}
        r.update({k:q[k] for k in ('aOnly','qOnly','aMaxXZ','qMaxXZ','skylineP95','skylineMax')})
        for band in ('0','32','96'):
            for k in ('A','joint','missing','p50','p95','p99','max'):
                r[f'{band}m_{k}']=bands[band].get(k)
        out.append(r)
    with (folder/'static-cameras.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('folder',type=Path);main(a.parse_args().folder)

