"""Inspect the historical horizontal bands on five already qualified views."""
from summarize import *
def detail(src,work,out):
    ledger=[];cases={}
    for rt,marks in [('descent',[150,270]),('edge',[150,371]),('high',[30])]:
        obs=Atlas(src,work);ps=poses(rt,obs.src)
        for arm in GROUP:
            sim=runtime(src,work,arm,rt,inputs(arm,rt));trace=raw(out,arm,rt)['trace']
            for i,p in enumerate(ps[:max(marks)+1]):
                t=sim.update(i,p)
                if i not in marks:continue
                q,v,img=obs.assess(sim.draw,p,4096,sim.domain,sim.media.cache)
                assert q['credit']==trace['credit'][i] and zlib.crc32(sim.output)==trace['crc'][i]
                key=f'{arm}-{rt}-{i}';counts={};a=-1
                for b,s in CFG['visible']['maxStepByDistance']:
                    mask=img['hit']&(img['reference']>a)&(img['reference']<=b)
                    shown=np.abs(img['step'][mask])
                    misses=int((shown>s).sum())
                    bins=Counter(map(int,shown))
                    row=[int(mask.sum()),int(img['credit'][mask].sum()),misses,int((img['step'][mask]<0).sum()),int((~img['available'][mask]).sum())]
                    counts[s]=[row,dict(bins)]
                    if row[0]:ledger.append([key,b,s,*row,' · '.join(f'{k}m ×{bins[k]}'for k in sorted(bins))])
                    a=b
                assert sum(row[0][2]for row in counts.values())==q['tooCoarse']
                cases[key]=counts
            sim.finish()
    dump(out/'bands.json.gz',dict(key=code(),driver=sha(HOME/'bands4.py'),cases=cases))
    save(out/'BANDS.md',['# Overhead and edge bands','','Horizontal upper bounds in metres. Counts may overlap. The signed endpoint test and historical miss classifier remain separate. The histogram uses absolute step and includes moving patches.','',*table('View Max-m Target-m Hits Credit Coarse Unsettled Absent Shown',ledger)])
if __name__=='__main__':detail(*map(Path,sys.argv[1:4]))
