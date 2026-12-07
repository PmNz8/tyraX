"""Measure how long real DVD publications take to meet ideal and feasible targets."""
import argparse,csv,gzip,hashlib,json,math,struct,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from clock_report import read_frames

def ids(b):
    ans=set()
    while b:
        x=b&-b;ans.add(x.bit_length()-1);b^=x
    return ans

def pctl(v):
    return {} if not v else dict(zip(("p50","p95","p99","max"),map(float,np.percentile(v,(50,95,99,100)))))

def pose_at(f,h,speed):
    t=f/60
    if speed<100:
        adv=max(0,min(f-120,1200));leg=adv*speed/60%1280
        x=-320+(leg if leg<=640 else 1280-leg);z=-96
        dx=1 if leg<640 else -1;dz=0
        agl=12+40*min(1,adv/600)
    else:
        v=speed-100
        span=lambda a,b:max(0,min(t-a,b-a))
        arc=span(6,10)*math.pi/4
        x=-180+v*span(2,6)+v*4/math.pi*math.sin(arc)-v*span(10,14)+v*span(14,18)-v*span(27,30)
        z=120+v*4/math.pi*(1-math.cos(arc))
        yaw=math.pi if t>=27 else 0 if t>=14 else arc
        dx=math.cos(yaw);dz=math.sin(yaw)
        agl=32+100*span(6,12)/6-108*span(14,18)/4
    gx,gz=(x+512)/2,(z+512)/2
    ix,iz=int(gx),int(gz);u,w=gx-ix,gz-iz
    a,b=h[iz,ix:ix+2];c,d=h[iz+1,ix:ix+2]
    base=a+(b-a)*u+(c-a)*w if u+w<=1 else d+(b-d)*(1-w)+(c-d)*(1-u)
    eye=np.array([x,float(base)+agl,z])
    forward=np.array([dx*8.82947593,-4.69471563,dz*8.82947593]);forward/=np.linalg.norm(forward)
    r=np.cross(forward,[0,1,0]);r/=np.linalg.norm(r)
    up=np.cross(r,forward);s=math.tan(math.pi/6)
    planes=np.array([forward,-forward,r+forward*s*(512/448),-r+forward*s*(512/448),up+forward*s,-up+forward*s])
    return SimpleNamespace(eye=eye,planes=planes,offset=np.array([-.1,51200,0,0,0,0])-planes@eye,focal=224/s)

def main(a):
    sys.path.insert(0,str(a.regular));from validate import Package
    from cut_oracle import Oracle
    pack=Package((a.pack/"QINDEX.BIN").read_bytes(),(a.pack/"QGEOM.BIN").read_bytes());oracle=Oracle(pack)
    cfg=list(map(int,(a.case/"QTEST.CFG").read_text().split()))
    profile,cap=cfg[:2];speed=cfg[9];rep="strip" if cfg[11] else "list"
    h=np.frombuffer((a.stage1/"reference_native/game/measured/t2m.elf").read_bytes(),offset=3472824,count=513**2,dtype="<f4")
    assert hashlib.sha256(h.tobytes()).hexdigest()=="a9be79abf6fcb7caeb2aa654824abc349b80de1e55d2587ba7a6a6a2865a1975"
    h=h.reshape(513,513);rows=read_frames(a.case/"guest/frames.csv.gz");times=np.cumsum(rows["clock_period"]/294912)
    raw=a.case/"guest/payload.bin";b=raw.read_bytes() if raw.is_file() else gzip.decompress(raw.with_suffix(".bin.gz").read_bytes())
    head=struct.unpack_from("<16I",b);n=head[3];ofs=64+n*head[2]
    magic,nmask,ne,dropped,limit,size,esize,_=struct.unpack_from("<8I",b,ofs)
    assert nmask==n and esize==24 and not dropped
    ofs+=32;w=size//5
    timeline=[];admitted={};events=[];transitions={}
    for i in range(ne):
        f,kind,node,gen,birth,detail=struct.unpack_from("<6I",b,ofs+n*size+i*24)
        events.append((f,kind,node,gen,birth,detail))
    a.out.mkdir(parents=True,exist_ok=True)
    with gzip.open(a.out/"events.csv.gz","wt",newline="") as out:
        wr=csv.writer(out);wr.writerow(["frame","kind","id_or_lba","generation_or_count","birth_or_start","detail"]);wr.writerows(events)
    active={};finished=[];cancelled=[]
    for f,kind,i,g,birth,detail in events:
        k=(i,g)
        if kind==1:
            if k not in active:active[k]={"node":i,"gen":g,"admit":f}
        elif kind in (2,3,4,5,6) and k in active:
            r=active[k];r[{2:"read",3:"ready",4:"publish",5:"draw",6:"cancel"}[kind]]=f
            if kind==6:cancelled.append(active.pop(k))
            elif kind==5:finished.append(active.pop(k))
    observed=finished+cancelled+list(active.values())
    with gzip.open(a.out/"admissions.json.gz","wt") as out:json.dump(observed,out,separators=(",",":"))
    stage={}
    for x,y in (("admit","read"),("read","ready"),("ready","publish"),("admit","publish"),("publish","draw"),("admit","draw"),("admit","cancel")):
        pairs=[(r[x],r[y]) for r in observed if x in r and y in r and r[x]<=r[y]<n]
        stage[x+"_"+y]=dict(count=len(pairs),frames=pctl([q-p for p,q in pairs]),ms=pctl([times[q]-times[p] for p,q in pairs]))
    presolved=None
    if a.targets:
        with gzip.open(a.targets,"rt") as inp:
            presolved=[{int(i):int(m) for i,m in (part.split(":") for part in row[1].split())} for row in list(csv.reader(inp))[1:]]
        if len(presolved)!=n:raise ValueError("feasible camera count differs")
    waits={};episodes=[];previous_matching=set();previous_wanted=set()
    prev=None;feasible={};history={};spans=[];unique=0
    exact=total=good=0; idealn=idealhit=sampled=0
    for f in range(n):
        pos=ofs+f*size
        masks=[ids(int.from_bytes(b[pos+j*w:pos+(j+1)*w],"little")) for j in range(5)]
        ideal,ready,cut,draw,queued=masks
        assert draw<=cut<=ready
        if prev!=cut:
            actual=oracle.masks(cut);prev=cut;unique+=1
        cam=pose_at(f,h,speed)
        if profile==0:
            pe=pose_at(max(0,f-1),h,speed).eye
            delta=np.clip((cam.eye-pe)[[0,2]]*a.lead,-32,32)
            xz=cam.eye[[0,2]]
            tiles=lambda x:np.clip(((x+512)/32).astype(int),0,31)
            keep=tuple(np.r_[-512+32*np.maximum(0,tiles(xz+np.minimum(delta,0)-256)-2),
                              -512+32*np.minimum(32,tiles(xz+np.maximum(delta,0)+256)+3)])
        else:keep=None
        visible,_=oracle.visibility(cam,keep);pot={i for i in ideal if visible[i]}
        if f>=120:idealn+=len(pot);idealhit+=len(draw&pot)
        # Uniform time sampling in motion. Reuse an identical pose through every held frame.
        stationary=((speed<100 and (f<=120 or f>=1320)) or (speed>=100 and (f<=120 or 1080<=f<1620 or f>=1800)))
        sample=presolved is not None or stationary or f%a.stride==0
        if not sample:continue
        key=(*cam.eye, *cam.planes[0],*(keep or ()),cap,rep)
        if presolved is not None:
            wanted=presolved[f]
        elif key not in feasible:
            _,wanted,_=oracle.plan(cam,keep,cap,rep)
            feasible[key]=wanted
        else:wanted=feasible[key]
        matching={i for i,m in wanted.items() if i in draw and actual.get(i)==m}
        if f>=120:
            total+=len(wanted);exact+=len(matching);sampled+=1
            if len(matching)==len(wanted):good+=1
            if presolved is not None or a.stride==1:
                need=set(wanted.items());hit={(i,wanted[i]) for i in matching}
                for k in list(waits):
                    if k not in need:
                        reason="mask-change" if k[0] in wanted else "target-exit"
                        episodes.append((*k,waits.pop(k),f,reason))
                for k in need:
                    if k not in previous_wanted or (k in previous_matching and k not in hit):
                        waits.setdefault(k,f)
                    if k in waits and k in hit:episodes.append((*k,waits.pop(k),f,"match"))
                previous_wanted=need;previous_matching=hit
        timeline.append((f,len(pot),len(draw&pot),len(wanted),len(matching),len(cut),len(draw),len(queued)))
        # Count continuous, exact waiting episodes only within the every-frame final hold.
        if speed<100 and f>=1320:
            stale=set(wanted)-matching
            for i in list(history):
                if i not in stale:spans.append((history.pop(i),f,False))
            for i in stale:history.setdefault(i,f)
    spans.extend((t,n,True) for t in history.values())
    with gzip.open(a.out/"sampled-targets.csv.gz","wt",newline="") as out:
        wr=csv.writer(out);wr.writerow("frame ideal visibleIdealHit feasible exactMaskHit published drawn queued".split());wr.writerows(timeline)
    episodes.extend((*k,s,n,"right-censored") for k,s in waits.items())
    with gzip.open(a.out/"need-episodes.csv.gz","wt",newline="") as out:
        wr=csv.writer(out);wr.writerow(["node","mask","firstNeed","endExclusiveOrFirstMatch","status","frames","guestMs"])
        for node,mask,s,e,reason in episodes:wr.writerow([node,mask,s,e,reason,e-s,times[min(n-1,e)]-times[s]])
    hits=[e-s for _,_,s,e,r in episodes if r=="match"]
    episode_report=dict(all=len(episodes),matched=len(hits),waitMatchedFrames=pctl(hits),
        within12=sum(dt<=12 for dt in hits),within30=sum(dt<=30 for dt in hits),
        fractionAllReaching30=sum(dt<=30 for dt in hits)/max(1,len(episodes)),
        status={r:sum(x[-1]==r for x in episodes) for r in ("match","mask-change","target-exit","right-censored")})
    report=dict(frames=n,acceptedEvents=ne,distinctCutChanges=unique,observerStage=stage,capNeedEpisodes=episode_report,
        exactIdeal=dict(nodeFrames=idealn,matching=idealhit,ratio=idealhit/max(1,idealn)),
        feasible=dict(nodeFrames=total,matching=exact,ratio=exact/max(1,total),sampledFrames=sampled,allMatchFrames=good,movingStride=1 if presolved is not None else a.stride,heldSampling="every frame",target="independent bounded host oracle; actual published neighbor mask must also match"),
        holdWait=dict(completed=pctl([v-u for u,v,c in spans if not c]),rightCensored=[n-u for u in history.values()]),
        holdLast=timeline[-1],unresolvedAdmissions=len(active),cancelledAdmissions=len(cancelled),firstSubmits=len(finished))
    (a.out/"deadlines.json").write_text(json.dumps(report,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("regular","pack","stage1","case","out"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--stride",type=int,default=30);p.add_argument("--lead",type=float,required=True);p.add_argument("--targets",type=Path)
    main(p.parse_args())

