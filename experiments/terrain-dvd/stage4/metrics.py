"""Read light per-frame counters and retain the original QDR1 measurement boundaries."""
import argparse,csv,gzip,itertools,json,struct
from pathlib import Path
import numpy as np
HZ=294912
FIELDS='hits misses invalidations evictions steps queries fallback maxOperation service initial topology view resource refresh reused'.split()
def read_rows(path):
    with gzip.open(path,'rt') as f:return list(csv.DictReader(f))
def light(p):
    raw=p.read_bytes();_,_,stride,n=struct.unpack_from('<4I',raw);a=64+n*stride
    magic,size,rows,_=struct.unpack_from('<4I',raw,a)
    global FIELDS
    if size==76 and 'atoms' not in FIELDS:FIELDS=FIELDS[:8]+['atoms','deferred','abandoned','continued']+FIELDS[8:]
    if size==60 and 'atoms' in FIELDS:FIELDS=[k for k in FIELDS if k not in ('atoms','deferred','abandoned','continued')]
    assert (magic,size,rows)==(0x34434c50,4*len(FIELDS),n)
    return np.frombuffer(raw,offset=a+16,dtype='<u4').reshape(n,len(FIELDS))
def desc(series):
    return dict(zip(('p50','p95','p99','max'),map(float,np.percentile(series,[50,95,99,100]))))
def longest(mask):
    return max((len(list(g)) for k,g in itertools.groupby(mask) if k),default=0)
def measure(path,out):
    r=read_rows(path/'guest/frames.csv.gz');n=len(r)
    raw=light(path/'guest/payload.bin');fields=dict(zip(FIELDS,raw.T.astype('int64')))
    col=lambda k:np.array([int(x[k]) for x in r],dtype='int64')
    prep=col('q_prepare');select=col('q_select');service=fields['service']
    assert np.all(service<=prep)
    planner=select+prep-service
    paced=(path/'STAGE2.CFG').read_text().split()[6]=='0'
    work=col('clock_loop')-(col('clock_stall') if paced else 0)
    values={'planner':planner,'select':select,'prepare':prep,'service':service,'work':work,'submit':col('q_submit'),
       'endFrame':col('clock_end'),'presentWait':col('clock_stall'),'period':col('clock_period'),
       'fullLoop':col('clock_loop'),'singleExact':fields['maxOperation'],'decodeAtom':col('q_maxAtom')}
    dist={k:desc(v[1:]/HZ) for k,v in values.items()}
    out.mkdir(parents=True,exist_ok=True)
    hot=int(np.argmax(planner[1:])+1);cold=fields['misses']>0;invalid=fields['invalidations']>0
    def row(i):return {**{'frame':i},**{k:round(int(v[i])/HZ,6) for k,v in values.items()},
        **{k:int(v[i]) for k,v in fields.items() if k not in ('maxOperation','service')},
        **{k:int(r[i][k]) for k in ('q_queue','q_splits','q_merges','q_cancels','q_records','clock_stride1','q_realReads')}}
    with gzip.open(out/'planner.csv.gz','wt',newline='') as h:
        writer=csv.writer(h);writer.writerow(['frame',*FIELDS,'plannerTicks','workTicks'])
        writer.writerows((i,*map(int,raw[i]),int(planner[i]),int(work[i])) for i in range(n))
    windows=sorted(set(range(max(0,hot-3),min(n,hot+4)))|{i for i in (9593,9594,9595,9596,3656,3657,3658,3659,3660) if i<n})
    (out/'hot.json').write_text(json.dumps([row(i) for i in windows],indent=2))
    summ=dict(frames=n,postFrames=n-1,paced=paced,distribution=dist,start=row(0),worst=row(hot),
        over1=int(np.sum(planner[1:]>HZ)),over2=int(np.sum(planner[1:]>2*HZ)),over10Work=int(np.sum(work[1:]>10*HZ)),
        longestOver1=longest(planner[1:]>HZ),longestOver2=longest(planner[1:]>2*HZ),longestWorkOver10=longest(work[1:]>10*HZ),
        cold=desc(planner[1:][cold[1:]]/HZ) if any(cold[1:]) else None,invalidated=desc(planner[1:][invalid[1:]]/HZ) if any(invalid[1:]) else None,
        hotCache=desc(planner[1:][~cold[1:]]/HZ) if any(~cold[1:]) else None,
        counts={k:int(v[1:].sum()) for k,v in fields.items() if k not in ('service','maxOperation')},
        counters={k:int(col(k)[1:].sum()) for k in ('q_splits','q_merges','q_cancels','q_realReads','q_readBytes','q_geometryDone')},
        peakTriangles=int(col('clock_stride1').max()),peakQueue=int(col('q_queue').max()),
        receipt={k:json.loads((path/'guest/run.json').read_text())[k] for k in ('image_sha256','embedded_elf','pcsx2_sha256','passed')})
    (out/'summary.json').write_text(json.dumps(summ,indent=2));return summ
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    m=measure(a.run,a.out);print(m['worst'],m['distribution']['planner'])
