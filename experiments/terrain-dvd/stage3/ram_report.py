"""Reconcile the six-cycle RAM ledger and continuously instrumented high-water marks."""
import argparse,csv,gzip,json,sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'stage2ram'))
from unattributed import estimate

def main(a):
    rows=list(csv.DictReader(gzip.open(a.runs/'long-strip/guest/cache-frames.csv.gz','rt')))
    zero=list(csv.DictReader(gzip.open(a.runs/'long-zero/guest/cache-frames.csv.gz','rt')))
    assert [r['frame'] for r in rows]==[r['frame'] for r in zero] and int(rows[-1]['frame'])==29459
    d=json.loads((a.ledger/'paired.json').read_text())['long-strip']
    anon=estimate(a.symbols)
    paired=list(csv.DictReader(gzip.open(a.ledger/'long-strip-ledger.csv.gz','rt')))
    assert len(rows)==len(paired)
    def val(i):return int(paired[i]['fullTerrain'])+int(rows[i]['nestedStackHigh'])
    worst=max(range(len(rows)),key=val)
    def entry(i):
        r=rows[i];l=paired[i]
        return dict(frame=int(r['frame']),fullHeapAndStatic=int(l['fullTerrain']),stack=int(r['nestedStackHigh']),charged=val(i),
          freeEE=int(r['freeEE']),freeGS=int(r['freeGS']),slots=int(r['slotUse']),slotHigh=int(r['slotHigh']),
          streamLive=int(r['live']),streamHigh=int(r['arenaHigh']),largestFree=int(r['biggestFree']),heapDelta=int(l['deltaHeap']),
          baked=int(r['terrainBaked']),bbox=int(r['terrainBounds']),actualTriangles=int(r['surface']),records=int(r['records']))
    assert all(int(r['observedSlotLive'])==int(r['slotUse']) for r in rows)
    result=dict(samples=len(rows),frames=29460,peak=entry(worst),last=entry(len(rows)-1),minEE=min(int(r['freeEE']) for r in rows),
       minGS=min(int(r['freeGS']) for r in rows),slotHigh=max(int(r['slotHigh']) for r in rows),arenaHigh=max(int(r['arenaHigh']) for r in rows),
       maxNestedStack=max(int(r['nestedStackHigh']) for r in rows),maxHeapAndStatic=d['maxTerrain'],anonymous=anon,
       cycleEnds=[entry(i) for i,r in enumerate(rows) if int(r['frame']) in [5009,9779,14549,19319,24089,28859,29459]],
       stackScope='largest observed render-entry SP minus SP inside the physical placement evaluator. Exact live arena/descriptor high-water counters update on allocation. Other renderer allocations are sampled at the sparse anchors.',
       stackAndHeapPeakArePaired=True)
    (a.ledger/'high-water.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['peak']))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('runs','ledger','symbols'):p.add_argument(k,type=Path)
    main(p.parse_args())
