"""Lock the historical yardsticks before testing any change of policy."""
from base8 import *
from metrics7 import groupby,loadz,origin
def sequence(folder,file,event=345,stop=800):
    m,t,rs=read(folder)
    g=rs[m['prepare']:]
    data=[x for x in loadz(file) if x['i']>=0]
    assert len(g)==len(data)
    scores={}
    for metric in ('geometric','credit'):
        def good(o):return o['hits']>0 and 100*o[metric]>=95*o['hits']
        passed=[good(x['obs'][0]) for x in data]
        gaps=[(z[0],z[-1])for ok,v in groupby(range(len(data)),lambda i:passed[i])if not ok for z in [list(v)]]
        times=[x['ms']-origin(g[event]) for x in data]
        due=next(i for i,t in enumerate(times)if t>=500.5)
        first=next((i for i in range(due,stop)if passed[i]),None)
        last=max((i for i in range(due,stop)if not passed[i]),default=due-1)
        stable=last+1 if last+1<stop else None
        scores[metric]=dict(passFrames=sum(passed),total=len(g),maxGap=max((b-a+1 for a,b in gaps),default=0),
            gaps=gaps,due=due,dueMs=times[due],dueOK=passed[due],first=first,firstMs=times[first] if first!=None else None,
            stable=stable,stableMs=times[stable] if stable!=None else None,
            fallbacks=sum(not x for x in passed[first:stop]) if first!=None else None,
            points={n:[x['i']for x in data if any(e[1]=='500ms' for e in x['events'])and good(x['obs'][j])]for j,n in enumerate([48,144])})
    return scores
def main():
    record={}
    for arm in ['control','final']:
        for k in range(1,4):
            path=f'{arm}/flight-{k}'
            row=sequence(R/'pin'/path,R/'pin/quality'/(path+'.json.gz'))
            print(path,row['geometric'])
            record[path]=row
    for name in ['flight','traverse']:
        record[name]=metrics.timing('pin/final',[f'{name}-{r}' for r in range(1,4)])
        print(name,record[name]['service'])
    save(R/'pin/preflight.json',record)
if __name__=='__main__':main()
