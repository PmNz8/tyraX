"""Reopen the independent ray observations at matched poses. Count actual player visits."""
import gzip,collections,csv
import numpy as np
from paths18 import *
import score18 as scoring
import measure18 as read
from campaign18 import TIMED,MAIN,CONTROLS

def per_frame(arm,l):
    with gzip.open(RESULTS/'rays'/arm/(l+'.json.gz'),'rb')as f:
        rows=json.load(f)
    keyed={r['k']:r for r in rows}
    assert len(keyed)==len(rows)
    return keyed

def compare(a,b,l):
    x,i=scoring.at(a,l)
    y,j=scoring.at(b,l)
    n=min(len(x),len(y))
    together=(x[:n,2]==1)&(y[:n,2]==1)
    complete=together&(i[:n,2]!=np.void(bytes(16)))&(j[:n,2]!=np.void(bytes(16)))
    valid=complete&(i[:n]==j[:n]).all(axis=1)
    left,right=per_frame(a,l),per_frame(b,l)
    out=collections.Counter()
    out.update(dict(cases=1,matched=int(valid.sum()),both=int(together.sum()),observedBoth=int(complete.sum())))
    for k in np.flatnonzero(valid):
        r,s=left[k],right[k]
        assert not r['panel']and not s['panel']
        out['noHit']+=int(not r['hits'] and not s['hits'])
        for name in ('hits','good','full'):
            out[name+'Mismatch']+=int(r[name]!=s[name])
        for ledger,v in [('A',r),('B',s)]:
            if v['hits']:
                out['scored'+ledger]+=1
                out['g95Failed'+ledger]+=int(v['good']*100<95*v['hits'])
                out['m1Failed'+ledger]+=int(v['full']*100<95*v['hits'])
    return out

def ray_counts():
    table=doc(scoring.OUT/'time.json')
    summary=collections.defaultdict(collections.Counter)
    records=[]
    with (scoring.OUT/'pairs.csv').open(encoding='utf-8',newline='')as f:
        for case in csv.DictReader(f):
            a,b,l,g=(case[k] for k in ('reference','arm','label','group'))
            row=compare(a,b,l)
            assert row['matched']==int(case['matched'])
            for k in scoring.names(g,l):
                if not k.startswith('case-'):summary[k].update(row)
            records.append(dict(group=g,control=a,treatment=b,test=l,parts=int(case['parts']),**row))
    for group,d in summary.items():
        if not d['matched']:continue
        for side in ('C17c','H18'):assert table[group+'-paired'][side]['n']==d['matched']
    scoring.csvfile('matchedQuality',records)
    save(scoring.OUT/'matchedQuality.json',summary)
    for k in ('main','representative','normal','full','terrain'):print(k,dict(summary[k]),flush=True)

def visits():
    paths=[];stats=[];records=collections.defaultdict(collections.Counter)
    for g,a,l in scoring.cases(TIMED):
        if not l.endswith('_3')or a in CONTROLS:continue
        data,_=scoring.at(a,l)
        m,t,rows,log=read.load(RESULTS/a/l)
        assert len(rows)==len(data)
        mask=scoring.visible(data)
        def route_stream():
            part=[]
            for q,ok in zip(rows,mask):
                if not ok:
                    if part:yield part
                    part=[]
                    continue
                x,z=q['px'],q['pz']
                if part and np.hypot(part[-1][1]-x,part[-1][2]-z)>8:
                    yield part
                    part=[]
                part.append((q['k'],x,z))
            if part:yield part
        local=collections.Counter();spans=[]
        for segment in route_stream():
            kept=[]
            for k,x,z in segment:
                assert 0<=x<=32768 and 0<=z<=32768
                local[min(7,int(z/4096))*8+min(7,int(x/4096))]+=1
                point=[int(round(x)),int(round(z))]
                if not kept or abs(point[0]-kept[-1][0])+abs(point[1]-kept[-1][1])>=10:kept.append(point)
            last=[int(round(v))for v in segment[-1][1:]]
            if kept[-1]!=last:kept.append(last)
            spans.append(kept)
        assert sum(local.values())==int(mask.sum())
        for part in scoring.names(g,l):
            if not part.startswith('case-'):records[part].update(local)
        stats.append(dict(group=g,arm=a,test=l,n=sum(local.values()),regions=len(local),
                          bits=' '.join(map(str,sorted(local)))))
        paths.append(dict(group=g,arm=a,test=l,spans=spans))
    result={k:dict(n=sum(q.values()),regions=len(q),byRegion=[q[i]for i in range(64)])for k,q in records.items()}
    for part in ('full','main','representative','normal'):
        assert result[part]['n']==doc(scoring.OUT/'time.json')[part]['H18']['n']
        print('Region',part,result[part]['n'],result[part]['regions'])
    save(scoring.OUT/'tracks.json',paths)
    save(scoring.OUT/'regions.json',result)
    scoring.csvfile('visits',stats)
if __name__=='__main__':
    for action in sys.argv[1:]or ['rays','visits']:
        {'rays':ray_counts,'visits':visits}[action]()
