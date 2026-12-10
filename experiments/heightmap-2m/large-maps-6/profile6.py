"""Inclusive probes on identical walk updates, independent from headline timing."""
from report6 import *
def split():
    bands='Linkage Envelope Blend Order IndexBuild Emit Classify Adjacency SplitFace SimpleFace CostQuery'.split()
    out=['# Walk timing probes','','Mean inclusive ms for three repeats after one warm-up, separate from the timing build. Only tape selection flags were changed. Order and IndexBuild are parts of budget reduction. CostQuery is the prefix lookup. Classification can occur during both construction and emission. Face times are inside Emit. Do not sum overlapping columns. The candidate caches four quadrant ranges only on fresh grids.','']
    out+=table('Work by limit and actual need for reduction','Limit Region Arm Steps '+' '.join(bands))
    records=[]
    for arm,build in [('D2','ProfileD'),('Both','ProfileF')]:
        folder=R/'profiles'/(build+'-screen-time')
        base=load(R/'bench'/(arm+'-all-check')/'measure.json.gz')
        pairs={(r['name'],r['frame']):r for r in base['rows']}
        rr=load(folder/'measure.json.gz')['rows']
        assert len(rr)==4*3*321
        matrix=np.fromfile(folder/'H6.profile','<u4').reshape(len(rr),len(bands),2)
        for limit in (7168,4500,3000):
            for name in ('all','first30','steady','pressure','fits'):
                idx=[]
                for i,x in enumerate(rr):
                    if x['pass']<=1 or x['name']!='walk'+str(limit):continue
                    y=pairs[x['name'],x['frame']]
                    assert x['crc']==y['crc']
                    if dict(all=True,first30=x['frame']<30,steady=x['frame']>=30,pressure=bool(y['discarded']),fits=not y['discarded'])[name]:idx.append(i)
                if not idx:continue
                mean=matrix[idx].mean(axis=0)
                row(out,limit,name,arm,len(idx)//3,*(mean[:,0]/MS).tolist())
                records.append(dict(arm=arm,cap=limit,region=name,steps=len(idx)//3,
                    bands=dict(zip(bands,[dict(ms=a/MS,visits=b) for a,b in mean]))))
    save('WALKS.md',out);data('walk-probes.json',records)
if __name__=='__main__':split()
