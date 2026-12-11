"""Continuous, silent readbacks. No retiming of guest motion to claim benchmark FPS."""
from lab11 import *
import film10 as codec
from film9 import OUT
from functools import lru_cache
import hashlib
SETS={
    'start':('start',3,1,[0,7,18,23,29,30,40,90,120,219]),
    'wejscie':('blind',3,1002,[-180,-172,-164,-154,-136,-110,-100,-2,0,120,400,624]),
    'zmiana':('relocate',3,1002,[-180,-150,-2,0,24,66,100,238,240,244,268,320,400,618]),
    'zawis':('hover',3,1,[0,12,23,32,45,87,105,203,319]),
    'sterowanie':('pad',3,2,[0,120,168,204,302,340,392,422,458,486,550,662,750,818]),
    'ruch':('mix',3,2,[0,40,76,98,128,196,280,320,380,472]),
    'lot':('speed40',3,4,[0,40,200,480,600,868,1000,1172]),
    'wiecej':('speed40',3,1004,[-180,-156,-92,0,40,200,480,600,868,1000,1172])}
codec.SETS=SETS
@lru_cache(maxsize=3)
def capture(arm,case):
    route,parts,rate,_=SETS[case]
    label=f"{route}_10_1_{parts}_{rate}"
    folder=R/arm/label
    src=W/'runs'/arm/label/'elf/H6.gs'
    stride=rate%1000
    m,_,rows=read(folder)
    g=rows[0 if rate>1000 else m['prepare']::stride]
    video=np.memmap(src,'u1','r').reshape(-1,448,448,4)
    assert len(video)==len(g) and all(a['i']+stride==b['i']for a,b in zip(g,g[1:]))
    return src,video,g,stride
codec.capture=capture
def correspondence(x,case,left,right):
    a=capture(left,case)[2];b=capture(right,case)[2]
    def normalized(r):
        table=r['active']
        return table[np.argsort(table[:,0])]
    for r,s,row in zip(a,b,x['records']):
        row['samePublishedSet']=np.array_equal(normalized(r),normalized(s)) and r['tri']==s['tri']
        row['sameView']=bool(row['delta']<1e-4 and r['sample']==s['sample'] and r['submitted']==s['submitted'])
        row['bothWorlds']=not bool((r['screen']|s['screen'])&1)
    common=[q for q in x['records']if q['bothWorlds']and q['samePublishedSet']and q['sameView']]
    x['commonWorld']=dict(n=len(common),exact=sum(not q['rgb']and not q['alpha']for q in common),
        sameSky=sum(not q['sky']for q in common),maxChanged=max((q['rgb']for q in common),default=None))
def verify(arm,case):
    src,video,g,stride=capture(arm,case)
    # Check every supplied sample, including the first and all replacement frames.
    masked=[];reveals=[];preceding=None
    for r,img in zip(g,video):
        hidden=bool(r['screen']&1)
        if hidden:
            assert tuple(img[30,30,:3])==(12,26,33)
            assert tuple(img[193,192,:3])==(230,239,232)
            assert tuple(img[187,232,:3])==(117,223,181)
            assert tuple(img[251,327,:3]) in ((40,70,83),(117,223,181))
            masked.append(r['i'])
        elif preceding:reveals.append(r['i'])
        if not hidden:assert not np.all(img[:,:,:3]==[12,26,33])
        preceding=hidden
    return dict(raw=sha(src),hidden=masked,reveals=reveals,
        fromLoopMs=g[0]['ms'],toLoopMs=g[-1]['ms'],first=g[0]['i'],last=g[-1]['i'])
def main(cases):
    OUT.mkdir(exist_ok=True,parents=True)
    file=R/'gs.json';data=load(file)if file.exists()else dict(captures={},comparisons={})
    for case in cases:
        k=list(SETS).index(case)*2+1
        left,right=('more','full')if case=='wiecej'else ('script','live')if case in ('sterowanie','zmiana','zawis')else ('base','live')
        for index,arm in enumerate([left,right],k):
            title=f'{index:02d}-{case}-{arm}'
            extra=verify(arm,case)
            data['captures'][title]=codec.encode(arm,case,title)|extra
        x=codec.compare(case,left,right);data['comparisons'][case]=x
        correspondence(x,case,left,right)
        save(file,data)
        print(case,x['samples'],x['equalRGBA'],x['matched'],data['captures'][title]['reveals'],flush=True)
    checks=[sha(p)+'  '+p.name for p in sorted(OUT.iterdir())if p.suffix in ('.png','.mp4')]
    (OUT/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n',newline='\n')
if __name__=='__main__':main(sys.argv[1:]or SETS)
