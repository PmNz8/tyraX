"""Export searchable clock distributions and every post-start overrun from the cold campaign."""
import argparse,csv,gzip,json
from pathlib import Path
HZ=294912
def main(work):
    clocks=work/'clocks';results=json.loads((clocks/'S3b-full.json').read_text())
    with (clocks/'distributions.csv').open('w',newline='') as d,gzip.open(clocks/'overruns.csv.gz','wt',newline='') as out:
        stats=csv.writer(d);over=csv.writer(out)
        keys=['p50','p95','p99','p999','max']
        stats.writerow(['coldBoot','range','units',*keys])
        over.writerow(['coldBoot','frame','workMs','fullLoopMs','periodMs','recordedPresentStallMs','selectMs','prepareMs','submitMs','endFrameMs','surfaceTriangles','records','sourcePackages'])
        for name,run in sorted(results.items()):
            for clock,record in dict(run['clock'],workingLoop=run['workClock']).items():
                stats.writerow([name,clock,'ms',*[record[k] for k in keys]])
            count=0
            with gzip.open(work/'cold/S3b'/name/'guest/frames.csv.gz','rt') as h:
                for r in csv.DictReader(h):
                    f=int(r['clock_index']);ms=lambda k:int(r[k])/HZ
                    workMs=ms('clock_loop')-(ms('clock_stall') if run['paced'] else 0)
                    if f and workMs>10:
                        count+=1
                        over.writerow([name,f,workMs,*[ms(k) for k in ('clock_loop','clock_period','clock_stall','q_select','q_prepare','q_submit','clock_end')],*[r[k] for k in ('clock_stride1','q_records','clock_stride2')]])
            assert count==run['workOver10']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('work',type=Path);main(p.parse_args().work)
