"""Attribute live allocation snapshots to link symbols. Preserve unmatched bytes."""
from trace7 import *
import bisect
from collections import Counter
def sites(arm,case):
    build=D/'builds'/arm;f=R/arm/case
    syms=[]
    for line in gzip.decompress((build/'symbols.gz').read_bytes()).decode(errors='replace').splitlines():
        p=line.split(None,3)
        if len(p)==4 and p[2] in 'tTwW':syms.append((int(p[0],16),int(p[1],16),p[3]))
    syms.sort();keys=[k for k,n,v in syms]
    def symbol(address):
        i=bisect.bisect_right(keys,address)-1
        p,n,s=syms[i]
        return s if p<=address<=p+n else hex(address)
    raw=(f/'H7.alloc').read_bytes()
    peak,k,collision,miss=struct.unpack_from('<4I',raw)
    blocks=np.frombuffer(raw,'<u4',offset=16).reshape(2,8192,3)
    result=dict(peak=peak,step=k,replaced=collision,unknownFrees=miss)
    for when,table in zip(('peakSites','endSites'),blocks):
        by=Counter();calls=Counter()
        for addr,site,n in table.tolist():
            if not addr:continue
            label=symbol(site-8)
            by[label]+=n;calls[label]+=1
        result[when]=[(key,size,calls[key])for key,size in by.most_common()]
        result[when+'Bytes']=by.total()
    result['unattributed']=peak-result['peakSitesBytes']
    print(arm,case,'live',peak,'unattributed',result['unattributed'],'reuse',collision,'miss',miss)
    for key,n,num in result['peakSites'][:12]:print(n,num,key[:83])
    save(f/'allocation.json',result)
if __name__=='__main__':sites(*sys.argv[1:])
