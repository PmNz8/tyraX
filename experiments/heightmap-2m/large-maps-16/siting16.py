"""Offline grade screening on all seven source lattices. Keep each settlement plan rigid."""
from world16 import *
import sys

def candidates(grid,sites,lanes,rest,radius=96):
    x,z=np.meshgrid(np.arange(-radius,radius+1,4),np.arange(-radius,radius+1,4))
    x,z=x.ravel(),z.ravel()
    length=np.hypot(x,z)
    eligible=length<=radius
    # Stay clear of other surveyed lots, the chase boom on each road and the edge.
    for a in sites:
        left=x+a["low"][0];right=x+a["high"][0]
        top=z+a["low"][2];bottom=z+a["high"][2]
        eligible&=(left>5)&(right<32763)&(top>5)&(bottom<32763)
        for axis,center,lower,upper in lanes:
            lo,hi,c,d=(left,right,top,bottom) if not axis else (top,bottom,left,right)
            eligible&=(hi<center-11.39)|(lo>center+11.39)|(d<lower)|(c>upper)
        for b in rest:
            if max(abs(a["x"]-b["x"]),abs(a["z"]-b["z"]))>radius+150:continue
            u=np.maximum(0,np.maximum(left-b["high"][0],b["low"][0]-right))
            v=np.maximum(0,np.maximum(top-b["high"][2],b["low"][2]-bottom))
            eligible&=(u*u+v*v>100)
    x,z,length=x[eligible],z[eligible],length[eligible]
    if not len(x):return []
    centreX=np.array([a["x"] for a in sites])
    centreZ=np.array([a["z"] for a in sites])
    height=np.array([a["high"][1]-a["base"] for a in sites])
    corners=np.array([[a["low"][0],a["high"][0],a["low"][2],a["high"][2]] for a in sites]).T
    xx=x[:,None,None]+np.array([centreX,*corners[[0,0,1,1]]]).T
    zz=z[:,None,None]+np.array([centreZ,*corners[[2,3,2,3]]]).T
    levels=[surface(grid,xx,zz,d) for d in (2,4,8,16,32,64,128)]
    detailed=levels[0]
    spread=np.ptp(detailed,axis=-1).max(axis=-1)
    base=detailed[:,:,0]+np.minimum(1,.04+.56*(detailed.max(axis=-1)-detailed[:,:,0]))
    deep=base-np.minimum.reduce(levels).min(axis=-1)+.22
    high=np.maximum.reduce(levels).max(axis=-1)-base
    fill=deep.max(axis=-1)
    bury=high.max(axis=-1)
    excess=lambda a,k:np.maximum(a-k,0)
    score=(length/42+excess(spread,2.)*.65+excess(fill,2.4)*.85+excess(bury,2.1)*.84+
           excess((deep/height).max(axis=-1),.43)*5+excess((high/height).max(axis=-1),.26)*7)
    reply=[]
    rank=list(np.argsort(score))[:4]+list(np.flatnonzero(length==0))
    for k in rank:
        reply.append(dict(x=int(x[k]),z=int(z[k]),score=float(score[k]),depth=float(fill[k]),
            rise=float(bury[k]),grade=float(spread[k]),relative=float((high[k]/height).max())))
    return reply


def search():
    h=np.memmap(MAP/"gen/H2-32768.f32","<f4","r",shape=(16385,16385))
    world=read_json(RESULTS/"catalogues/packed.json")
    out={}
    for g in world["groups"]:
        first,last=g["first"],g["first"]+g["count"]
        row=candidates(h,world["sites"][first:last],world["lanes"],world["sites"][:first]+world["sites"][last:])
        if g["name"] in ("West","Wind","Ridge","Plains","Gate","High pass","Lookout","Uplands","Fold"):
            wider=candidates(h,world["sites"][first:last],world["lanes"],world["sites"][:first]+world["sites"][last:],184)
            row=row[:-1]+wider
        out[g["name"]]=row
        show=lambda rec:[rec["x"],rec["z"],*[round(rec[k],2) for k in ("depth","rise","grade","score")]]
        if row and row[0]["score"]>0:print(g["name"],show(row[0]),"vs",show(row[-1]),flush=True)
        if not row:print("No move",g["name"],flush=True)
    save_json(RESULTS/"siting16.json",out)


if __name__=="__main__":search()
