"""Attribute a moving reversal and a cold/warm identical-geometry control to observed counters."""
import argparse,csv,gzip,json
from pathlib import Path

def read(path):
    with gzip.open(path,'rt') as h:return [{k:int(v) for k,v in r.items()} for r in csv.DictReader(h)]

def main(a):
    q=read(a.dynamic);fixed=read(a.fixed)
    keys=('frame','clockLoop','heapUsed','drawHash','effectiveTris','records','packages','submittedBags','bakedHits','bakedBuilds','terrainBBoxHits','terrainBBoxMisses','terrainBaked','terrainBounds','kicks','waits','parserErrors','crossingVifWords','vifWords','sourcePackages')
    part=lambda r:{k:r[k] for k in keys if k in r}
    result=dict(dynamic=[part(r) for r in q if 1185<=r['frame']<=1193 or 1977<=r['frame']<=1985],
        calibratedFixed=[part(r) for r in fixed if r['frame'] in (0,1,2,3,4,10,119)])
    assert len({(r['drawHash'],r['records'],r['packages']) for r in fixed})==1
    result['sameDrawHashOnAll120']=len(fixed)==120
    a.out.write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('dynamic','fixed','out'):p.add_argument(k,type=Path)
    main(p.parse_args())
