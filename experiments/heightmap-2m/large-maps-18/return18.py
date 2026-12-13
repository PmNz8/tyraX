"""An out-and-back test with a controller wait for an exact animation match."""
from measure18 import *
from collections import Counter
NONE=0xffffffff
STILLS=['roundwood-n9225_10_1_3_1354','roundwood-n9225_10_1_3_1295']

def check(arm,label):
    root=RESULTS/arm/label
    _,_,r,l=load(root)
    period=int(label.split('_')[-1])-1000
    start=period
    end=start+8850
    assert start in (354,295) and end<len(r) and end%period==0
    fields='px pz x z eye yaw pitch actorY phase tri tiles'.split()
    observer='root signature tree rock tree1 rock1 ground herbs peaks meshV cardV leafV stoneV gif'.split()
    keys={}
    for v in r[:start+1]:
        if v['done']!=NONE:keys[v['done']]=v['hash']
    gone={v['evicted']:v['k']for v in r[start+1:end] if v['evicted'] in keys}
    returns={v['done']:(v['k'],v['hash']) for v in r[start+1:end] if v['done'] in gone and v['k']>gone[v['done']]}
    assert all(v[1]==keys[k] for k,v in returns.items())
    assert {0,2}<=set(k>>24 for k in returns)
    assert not sum(v['invalid'] for v in r)
    path=WORK/'runs'/arm/label/'elf/H6.gs'
    raw=np.memmap(path,mode='r',dtype='u1').reshape(-1,448,448,4)
    left=raw[1];right=raw[end//period]
    diff=(left[:,:,:3]!=right[:,:,:3]).any(axis=2)
    y,x=np.nonzero(diff)
    def frame(k):
        return dict(k=k,view={n:r[k][n] for n in fields},cover={n:int(l[n][k])for n in observer},
                    rgb=digest(raw[k//period,:,:,:3].tobytes()),rgba=digest(raw[k//period].tobytes()))
    a,b=frame(start),frame(end)
    result=dict(start=a,end=b,view=a['view']==b['view'],cover=a['cover']==b['cover'],
                moved=sum(v['moved']for v in r),evictions=sum(v['evicted']!=NONE for v in r),
                initial=len(keys),gone=len(gone),again=len(returns),
                levels=dict(Counter(k>>24 for k in returns)),
                reloaded=[dict(key=k,level=k>>24,gone=gone[k],back=v[0],heightHash=v[1])for k,v in sorted(returns.items())],
                trace=sha(root/'H6.bin.gz'),rgbDiff=int(diff.sum()),
                bounds=[] if not len(y) else list(map(int,(x.min(),y.min(),x.max(),y.max()))))
    print(arm,label,a,b,result['levels'],result['rgbDiff'],result['bounds'])
    save(RESULTS/'return18'/arm/(label+'.json'),result)
    return result

if __name__=='__main__':
    a=sys.argv[1]
    result=[check(a,l) for l in (sys.argv[2:]or STILLS)]
    if len(result)==2:
        print('Start spatial fingerprint',result[0]['start']['cover']==result[1]['start']['cover'])
