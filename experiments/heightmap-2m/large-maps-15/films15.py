"""Encode real GS frames and compare post-flip pairs with matching draw state."""
from hashlib import sha256
from lab15 import *
import films14

def compare(left,right,l):
    recordings=[];index=[]
    stride=int(l.split("_")[-1])-1000
    def signature(r):
        import struct
        vals=[r[k] for k in "x z eye yaw pitch h heading actorY clip sample phase tri submitted".split()]
        return sha256(struct.pack("<13d",*vals)+r["active"].tobytes()+r["plan"].tobytes()).digest()
    for arm in (left,right):
        _,_,rs=read(RESULTS/arm/l)
        path=WORK/"runs"/arm/l/"elf/H6.gs"
        images=np.memmap(path,"u1","r").reshape(-1,448,448,4);recordings.append(images)
        index.append({(signature(rs[k-1]),signature(rs[k])):(k,bool(rs[k]["moved"])) for k in range(stride,len(rs),stride) if not rs[k]["screen"]&1})
    matches=[]
    for key in index[0].keys() & index[1].keys():
        (a,m),(b,n)=(idx[key] for idx in index)
        delta=np.abs(recordings[0][a//stride,:,:,:3].astype("i2")-recordings[1][b//stride,:,:,:3])
        matches.append([a,b,int(np.any(delta,axis=2).sum()),float(delta.mean()),bool(m and n)])
    return dict(pairs=len(matches),moving=sum(x[-1] for x in matches),identical=sum(x[2]==0 for x in matches),frames=sorted(matches))

def run():
    films14.OUT=OUT;films14.TAG=TAG;paired={}
    for left,right,l in (("A14","B15","nw-40-film_10_1_3_1006"),("A14x","bx15","cornerband-film_10_1_3_1006")):
        for a in (left,right):films14.encode(a,l)
        paired[l]=compare(left,right,l)
    save(RESULTS/"films15.json",paired)
if __name__=="__main__":run()
