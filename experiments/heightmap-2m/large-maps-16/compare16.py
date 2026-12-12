"""Check submitted state and unmodified GS bytes before ranking stream variants."""
from stats16 import *


def frames(arm,label):
    p=WORK/"runs"/arm/label/"elf/H6.gs"
    return np.memmap(p,mode="r",dtype=np.uint8).reshape(-1,448,448,4)


def compare(ref,other,label):
    a=frames(ref,label)
    b=frames(other,label)
    assert a.shape==b.shape
    counts=[int(np.count_nonzero(np.any(x[:,:,:3]!=y[:,:,:3],axis=-1))) for x,y in zip(a,b)]
    return dict(n=len(a),same=sum(n==0 for n in counts),pixels=counts,
                a=hashlib.sha256(a).hexdigest(),b=hashlib.sha256(b).hexdigest())


def shifts():
    results={}
    for arm in ("shift0","shift1","shift2","shift3"):
        item={}
        for label in ("shuttle-n805-s_10_1_3","bob-s_10_1_3","market-s_10_1_3"):
            p=RESULTS/arm/label
            m,t,rows=read(p)
            side=companion(p,rows,True)
            ref=RESULTS/"shift0"/label
            base=read(ref)[2]
            same=companion(ref,base,True)
            keep=rows[150:]
            assert side["history"][150:]==same["history"][150:]
            for r,b in zip(keep,base[150:]):
                for k in ("px","pz","yaw","pitch","h","eye","x","z","decor","submitted","clip","sample","phase"):
                    assert r[k]==b[k],(arm,label,k,r[k],b[k])
            stats=distribution(keep,COSTS+VILLAGE+["copied","copies","rebuilt","reused"])
            item[label]=stats
            print(arm,label,*(f"{stats[k]['mean']:.4f}/{stats[k]['peak']:.4f}"
                             for k in ("service","expand16","submit16","modelSend","copies")))
        item["gs"]=compare("shift0",arm,"shuttle-n805-test_10_1_3_1012")
        print(arm,"bit identical",item["gs"]["same"],"/",item["gs"]["n"])
        results[arm]=item
    save_json(RESULTS/"shifts.json",results)


if __name__=="__main__":
    shifts()
