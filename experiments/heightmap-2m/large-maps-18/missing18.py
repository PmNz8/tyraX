"""Replay optical residency on visible full-scene steps and bound possible missing coverage."""
from paths18 import *
import struct,collections,csv
import measure18 as read
import score18,campaign18,release18
NIL=0xffffffff
TARGET=RESULTS/'missing18'
RECORD=struct.Struct('<2I5f51I')
HEADER='level views checks absent records inRange possible open frames worst openFrames nearest'.split()
def trace(a,l):
    root=RESULTS/a/l
    b=doc(root.parent/'build.json')
    for s in release18.KNOBS:
        k,v=s.split('=')
        assert b['settings18'][k]==int(v)
    m,t,rows,_=read.load(root)
    slots={};payload=bytearray()
    for r in rows:
        if r['done']!=NIL:
            assert slots.get(r['slot'],NIL)==r['evicted']
            slots[r['slot']]=r['done']
        if r['screen']&1 or r['i']<0:continue
        n=len(slots)
        assert n==r['resident']==len(set(slots.values()))
        payload+=RECORD.pack(r['k'],n,r['x'],r['eye'],r['z'],r['yaw'],r['pitch'],*slots.values(),*([NIL]*(51-n)))
    prefix=a+'/'+l
    assert len(payload)//RECORD.size==doc(RESULTS/'stats16'/a/(l+'.json'))['pop']['visible']['n']
    write(TARGET/(prefix+'.poses'),payload)
    return prefix

def summarize(prefix):
    a,l=prefix.split('/')
    rows=[]
    for s in (TARGET/(prefix+'.txt')).read_text().splitlines():
        bits=s.split(',')
        data=dict(zip(HEADER,[*map(int,bits[:-1]),float(bits[-1])],strict=True))
        assert data['views']*RECORD.size==(TARGET/(prefix+'.poses')).stat().st_size
        assert data['openFrames']<=data['frames']<=data['views']
        if not data['possible']:data['nearest']=None
        rows.append(dict(arm=a,test=l,**data))
    assert len(rows)==5
    with (TARGET/(prefix+'.csv')).open(newline='')as f:
        assert sum(1 for _ in csv.DictReader(f))==sum(min(4000,r['possible'])for r in rows)
    return rows

def coverage(choices):
    world=DATA/release18.WORLD
    exe=host_tool('missing18',WORK/'tools18')
    TARGET.mkdir(exist_ok=True,parents=True)
    total=[];queue=[]
    for g,a,l in score18.cases(campaign18.TIMED):
        if a in campaign18.CONTROLS or not l.endswith('_3'):continue
        if choices==['--ready']:
            if not campaign18.complete(a,l):continue
        elif choices and l.split('-')[0]not in choices:continue
        queue.append((a,l))
    args=[exe,MASTER,world/'sites.bin',world/'audit/herbs.bin',world/'pages64.bin',DATA/release18.ART/'library.bin']
    with subprocess.Popen(args,cwd=TARGET,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)as p:
        try:
            for a,l in queue:
                prefix=trace(a,l)
                p.stdin.write(prefix+'\n');p.stdin.flush()
                outcome=p.stdout.readline()
                assert outcome.startswith(prefix+' '),outcome
                print(outcome.strip(),flush=True)
                total+=summarize(prefix)
        finally:p.stdin.close()
        if p.wait()!=0:raise subprocess.CalledProcessError(p.returncode,args)
    if choices:return
    score18.csvfile('missing',total)
    summary={}
    for l in (0,2,4,5,6):
        group=[q for q in total if q['level']==l]
        counts={k:sum(r[k]for r in group)for k in 'views checks absent records inRange possible open frames openFrames'.split()}
        counts.update(worst=max(q['worst']for q in group),nearest=min((q['nearest']for q in group if q['possible']),default=None))
        summary[l]=counts
        print(l,counts)
    save(score18.OUT/'missing.json',summary)
if __name__=='__main__':coverage(sys.argv[1:])
