"""Compare installed slot CRCs with the original heightmap and authoring outputs."""
from pathlib import Path
from functools import lru_cache
import zlib,re
import numpy as np
from run17 import RESULTS,WORK,BAKE,save,read_json
from lab16 import read,NONE,sha
from bake17 import MASTER
from rollup16 import series

class Terrain:
    def __init__(self):
        shape=16385,16385
        self.master=np.memmap(MASTER,'<f4','r',shape=shape)
        self.index=np.memmap(BAKE/'full/index.bin','u1','r',shape=shape)
        self.kind=np.memmap(BAKE/'albedo.bin','u1','r',shape=(*shape,4))[4::8,4::8,3]
    @lru_cache(maxsize=1024)
    def values(self,key):
        x,z,l=(key>>12)&4095,key&4095,key>>24
        assert l<7 and max(x,z)<256>>l
        step=1<<l
        xx=slice(x*64*step,(x*64+65)*step,step)
        zz=slice(z*64*step,(z*64+65)*step,step)
        colors=self.index[zz,xx]
        heights=self.master[zz,xx]
        assert colors.shape==heights.shape==(65,65)
        kinds=b''
        if l<3:
            side=8<<l
            v=self.kind[z*side:(z+1)*side,x*side:(x+1)*side].astype('u1').reshape(-1,4)
            kinds=(v[:,0]+4*v[:,1]+16*v[:,2]+64*v[:,3]).tobytes()
        return [zlib.crc32(x) for x in (heights.tobytes(),colors.tobytes(),kinds)]

def verify(parts=3):
    assert parts in (0,3)
    arm='trace17';label=f'long40-east_10_1_{parts}_1064'
    root=RESULTS/arm/label
    _,_,rows=read(root)
    log=root/'H17.log'
    entries=[list(map(int,l.split()[1:])) for l in log.read_text().splitlines() if l.startswith('slot ')]
    expected=[r for r in rows if r['done']!=NONE]
    assert len(entries)==len(expected) and entries
    terrain=Terrain()
    releases={};history={};occupied={};generations={}
    details=[]
    for fields,r in zip(entries,expected):
        k,key,slot,generation,victim,*checks=fields
        assert [k,key,slot,generation,victim]==[r[t] for t in ('k','done','slot','generation','evicted')]
        assert slot<51 and occupied.get(slot,NONE)==victim
        assert generations.get(slot,0)+1==generation
        assert key not in occupied.values()
        if victim!=NONE:releases[victim]=k
        occupied[slot]=key;generations[slot]=generation
        assert checks==terrain.values(key),(k,key,slot,checks,terrain.values(key))
        revisit=key in history
        if revisit:
            assert history[key][1:]==checks and history[key][0]<releases[key]<k
        details.append(dict(k=k,key=key,level=key>>24,col=(key>>12)&4095,row=key&4095,
            slot=slot,generation=generation,victim=victim,returned=int(revisit),
            prior=history[key][0] if revisit else None,eviction=releases.get(key),
            heightCRC=checks[0],indexCRC=checks[1],classCRC=checks[2]))
        history[key]=[k,*checks]
    again=[p for p in details if p['returned']]
    assert again and len(occupied)==51
    rec=dict(label=label,installs=len(entries),unique=len(history),evictions=sum(x['victim']!=NONE for x in details),
        rereads=len(again),fineRereads=sum(x['level']<3 for x in again),slots=len(occupied),mismatches=0,
        first=again[0],last=again[-1],trace=sha(root/'H6.bin.gz'),witness=sha(log))
    dest=RESULTS/'tables';dest.mkdir(parents=True,exist_ok=True)
    filename='returns' if parts==3 else 'returns-terrain'
    save(dest/(filename+'.json'),rec)
    series(dest/(filename+'.csv'),details)
    print(rec)
    return rec
if __name__=='__main__':verify()
