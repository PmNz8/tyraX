"""Flatten the calibrated EE surface comparison by run, frame and native hit band."""
import argparse
import csv
import json
from pathlib import Path


def main(folder):
    data=[]
    for f in sorted(folder.glob('*/guest-depth.json')):
        meta=json.loads(f.read_text())
        for s in meta['samples']:
            q=s['quality'];exp=s.get('exposure',{});host=s.get('hostPlan',{})
            row=dict(run=f.parent.name,representation=meta['mode'],frame=s['frame'],reference=s['reference'],triangles=s['triangles'],
                     records=s['records'],published=len(s['cut']),drawn=len(s['drawn']),radius=exp.get('radius'),
                     aOnly=q['aOnly'],qOnly=q['qOnly'],aHit=q['aHitPixels'],qHit=q['qHitPixels'],aMaxXZ=q['aMaxXZ'],qMaxXZ=q['qMaxXZ'],
                     qP95XZ=(q['qHitXZP50P95P99'] or [None]*3)[1],skylineP95=q['skylineP95'],skylineMax=q['skylineMax'])
            for lower in ('0','32','96'):
                for measure in ('A','joint','missing','p50','p95','p99','max'):
                    row[f'from{lower}_{measure}']=q['radial'][lower].get(measure)
            for k in ('requiredArea','touchedArea','overshootBeforeFrustum','pixelsLostAfterCull','maxInverseDepthDeltaAfterCull','submittedArea','submittedOutsideRadius','visibleGroundPixelsBeyondRadius'):
                row[k]=exp.get(k)
            row['hostTriangles']=host.get('counts',{}).get('triangles')
            h=host.get('quality',{})
            row['hostP95XZ']=(h.get('qHitXZP50P95P99') or [None]*3)[1]
            row['hostMaxXZ']=h.get('qMaxXZ')
            row['hostNearP95']=h.get('radial',{}).get('0',{}).get('p95')
            for j,d in enumerate((0,32,96,256,384,512)):
                row[f'qHitFrom{d}']=(q.get('qHitBands') or [None]*6)[j]
            data.append(row)
    if not data:raise ValueError('no rich reports')
    with (folder/'samples.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
    print(len(data),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('folder',type=Path);main(a.parse_args().folder)
