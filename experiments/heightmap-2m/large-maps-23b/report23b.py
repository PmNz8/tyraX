"""Read the stored optical traces. Keep VSync apart from active frame work."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import re
import sys
import numpy as np
from campaign23b import TIMED, REGRESSION, GROUND, SCREENS
from oxide23b import require

MS=294912.
G=1001/60
NONE=0xffffffff
LEGACY={"wallwood":785,"spokes":799}
LABELS=("Cull_C","Clip_C_FOLD","Cull_D_FOLD","Clip_C_FOLD","Cull_TD_FOLD",
        "Clip_TC_FOLD","Cull_TC","Clip_TC_FOLD","Cull_TCE_ENVN","Clip_TC_FOLD",
        "Billboard_C","Billboard_T")


def write(path,rows):
    if not rows:return
    with path.open("w",encoding="utf-8",newline="") as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def num(x):
    return round(float(x),6)


def stats(v):
    return dict(mean=num(v.mean()),p95=num(np.percentile(v,95)),p99=num(np.percentile(v,99)),peak=num(v.max()))


def layout(area,key,arm,log):
    require("H23B resident=31 clip=1 boards=1 finish=2042 buffer=460" in log,"Wrong VU1 set")
    actual=re.findall(r"H23B program=(\d+) dest=(\d+) pairs=(\d+)",log)
    with (area/"pair"/arm/"vu1.csv").open() as f:
        entries={r["symbol"]:r for r in csv.DictReader(f)}
    require(len(actual)==len(LABELS),f"No resident map in {key}")
    for i,name in enumerate(LABELS):
        row=entries["StaPipVU1"+name]
        require(actual[i]==(str(i),row["vu1_start"],row["pairs"]),f"Bad VU1 mapping {key}: {name}")


def load(args,key,arm):
    import compare20 as co, results22 as m, results23 as mixer, report21 as scene
    m.co=co
    path=args.area/"runs"/arm/key
    log=(path/"emulog.txt").read_text(errors="replace")
    layout(args.area,key,arm,log)
    require("H23 ready=1" in log and "H6 mounted DVD type=20" in log,"No audio/DVD")
    a,d,v=m.read_trace(path)
    name=key.removesuffix("-ground")
    if name in LEGACY:
        require(v.sum()>=LEGACY[name],"Too short a legacy run")
        v[np.flatnonzero(v)[LEGACY[name]:]]=False
    q=a[v]
    t=d.ticks[v].astype("int64")
    io=d.io[v]
    sound=np.fromfile(path/"H23.bin",mixer.SOUND).view(np.recarray)[v]
    flora=np.fromfile(path/"H18.bin",scene.FLORA).view(np.recarray)[v]
    houses=np.fromfile(path/"H16.bin",scene.BUILD,count=len(a),offset=32).view(np.recarray)[v]
    require((t[:,19]==q.service).all() and (t[:,20]+t[:,19]==t[:,21]).all()
            and (t[:,41]<=t[:,20]).all() and (t[:,44]>>16==1).all(),f"Bad VSync trace {key} {arm}")
    require((q.align==io[:,18]).all() and (q.interval==t[:,5]).all(),"Phase alignment")
    require((q.terrainTris<=7168).all() and (q.pages<=51).all(),f"Budget changed in {key}")
    if not key.endswith("-ground"):
        require((houses.draw.sum(1)==q.roofs).all(),"Wrong house LOD stream")
    require(np.max(q.h)<=256.001 and np.max(q.speed)<=40.001,"Flight cap")
    if key=="corner":
        require(not q.reason.any() and d.state[v,16].sum()>70,"Corner blocked")
    if key=="town":require(np.count_nonzero(q.hit)==2,"Hunt")
    if key=="ridge":require(q.h.max()>=255.99 and q.h.min()<=2.1,"Descent")
    if key=="sweep":require(np.max(abs(q.orbit))>=134.9,"Look angle")
    c=t[:,42];cl=t[:,43]
    count=np.stack((c&65535,c>>16,cl&65535,cl>>16),axis=1)
    require(count.sum()>0,"StaPip counters missing")
    if key.endswith("-ground"):
        require(not q.roofs.any() and not q.leaves.any() and not q.rocks.any() and not q.quads.any(),"Ground only")
    # Service extends through the return of endFrame, excluding the graph_wait_vsync call.
    # CP0 stamps before buffers and only after the swap. The recorder runs after the swap.
    cost=dict(service=t[:,21]-t[:,41],pre_end=t[:,19],end_gross=t[:,20],vsync=t[:,41],
              end_active=t[:,20]-t[:,41],inclusive=t[:,21],interval=t[:,5],
              submit_terrain=t[:,15],drain=t[:,16],align=io[:,18],graphics_tail=t[:,16]+io[:,18],
              stream=t[:,8]+t[:,9],selection=t[:,7],mesh=t[:,10]+t[:,11],uv=t[:,14],sound=sound.cycles)
    cost={k:v.astype("float64")/MS for k,v in cost.items()}
    cost["other"]=cost["service"]-cost["graphics_tail"]-cost["end_active"]
    cost["flora_submit"]=flora.timers[:,1].astype(float)/MS
    cost["actor_pose"]=q.actor.astype(float)/MS
    cost["scene_submit"]=d.shot[v,2].astype(float)/MS
    stats_sound=tuple(int(sound[k][-1]) for k in ("errors","quiet","drops","checks"))
    return dict(q=q,t=t,io=io,state=d.state[v],shot=d.shot[v],pose=d.pose[v],sound=sound,flora=flora,houses=houses,
                cost=cost,count=count,sound_stat=stats_sound,hw=np.fromfile(path/"H6.done","<u4"),
                dvd=int(re.search(r"H6 mounted DVD type=20 pages=(\d+)",log)[1]),path=path,
                readback=a.command[a.command>=0],sampled=d.ticks[a.command>=0])


def different(a,b):
    # Every unequal row counts once, including floating point fields, with NaN == NaN.
    mask=a!=b
    if np.issubdtype(a.dtype,np.floating):mask&=~(np.isnan(a)&np.isnan(b))
    return mask.reshape(len(a),-1).any(axis=1)


def changes(x,y,fields):
    delta=np.zeros(len(x),dtype=bool)
    for k in fields:delta|=different(x[k],y[k])
    return int(delta.sum())


def compare(key,a,b):
    require(len(a["q"])==len(b["q"]),key)
    for file in ("H6.cfg","T19.cfg"):
        f=a["path"]/file;g=b["path"]/file
        require(f.exists()==g.exists() and (not f.exists() or f.read_bytes()==g.read_bytes()),file)
    require(a["dvd"]==b["dvd"],"Different DVD extents")
    def fields(k,names):return changes(a[k],b[k],names.split())
    def diff(k,cols=None):
        x,y=a[k],b[k]
        if cols is not None:x,y=x[:,cols],y[:,cols]
        return int(different(x,y).sum())
    return dict(route=key,n=len(a["q"]),terrain=diff("t",[28,29,30,31,32,33,34,35,36,37,47,48,49,50,51]),
        qbuffer_counts=diff("count"),vertices_and_order=diff("io",[23,24,25]),
        vif_sequence=diff("t",[40]),near=diff("t",[44]),
        actor_and_objects=fields("q","roofs leaves rocks quads terrainTris drawn birds tris lod0"),
        models=diff("shot",[3,4,5,6,7,8,9,10,11,12,15]),model_state=diff("pose"),
        building_lods=fields("houses","seen draw tri cross changes groups tests reduced dropped moved vertices"),
        vegetation_lods=fields("flora","plants lod groups herbs peaks bags overflow clusters far other streams"),
        motion=fields("q","px py pz h yaw speed orbit roll mode pitch heading course fov eye camX camZ"),
        gameplay=fields("q","energy ready tap hit total tired active id kind biome reason"),
        optical=fields("q","started done bytes evicted pages invalid blocked"),
        audio=fields("sound","cues keys voices ops errors drops quiet"),gs=fields("q","gs"))


def phases(name,layer,A,H,rows,totals):
    common=dict(route=name,layer=layer,n=len(A["service"]))
    for label in A:
        am,hm=stats(A[label]),stats(H[label])
        rows.append(dict(**common,metric=label,**{f"{arm}_{k}_ms":v for arm,obj in (("A",am),("H",hm)) for k,v in obj.items()},
                         **{"delta_"+k+"_ms":num(hm[k]-am[k]) for k in am}))
    row=next(r for r in rows[::-1] if r["metric"]=="service").copy()
    for arm,data in (("A",A),("H",H)):
        work=data["service"]
        row[arm+"_late"]=int((work>G).sum())
        row[arm+"_lost"]=int(np.maximum(0,np.rint(data["interval"]/G)-1).sum())
        row[arm+"_over10"]=int((work>10).sum()) if layer=="terrain" else ""
        row[arm+"_reserve_ms"]=num(G-work.mean())
    delta=H["service"]-A["service"]
    row["delta_pct"]=num(100*delta.mean()/A["service"].mean())
    row["paired_median_ms"]=num(np.median(delta))
    row["H_faster_frames"]=int((delta<0).sum())
    row["H_slower_frames"]=int((delta>0).sum())
    totals.append(row)


def windows(key,A,H):
    # Non-overlapping windows avoid treating autocorrelated steps as independent trials.
    n=len(A["service"])
    for lo in range(0,n,120):
        end=min(lo+120,n)
        row=dict(route=key,start=lo,n=end-lo)
        for k in ("service","graphics_tail","vsync","end_active"):
            row[k+"_delta_ms"]=num((H[k][lo:end]-A[k][lo:end]).mean())
        yield row


def scene_row(key,arm,item):
    q=item["q"];t=item["t"];io=item["io"];cnt=item["count"]
    a=item["sound"]
    err,quiet,drops,checks=item["sound_stat"]
    return dict(route=key,arm=arm,n=len(q),min_height=num(q.h.min()),max_height=num(q.h.max()),
        max_orbit_deg=num(abs(q.orbit).max()),travel_m=num(item["state"][:,16].sum()),
        terrain_tris=int(q.terrainTris.sum()),actor_triangles=int(item["shot"][:,3].sum()),buildings=int(q.roofs.sum()),
        house_tris=int(item["houses"].tri.sum()),leaves_vertices=int(q.leaves.sum()),rock_vertices=int(q.rocks.sum()),
        sprites=int(q.quads.sum()),fauna_tris=int(q.tris.sum()),hits=int(np.count_nonzero(q.hit)),
        cullC=int(cnt[:,0].sum()),cullTC=int(cnt[:,1].sum()),clipC=int(cnt[:,2].sum()),clipTC=int(cnt[:,3].sum()),
        near_mask=int((t[:,44]&65535).sum()),vif_submits=int(t[:,40].sum()),
        cull_vertices=int(io[:,23].sum()),clip_vertices=int(io[:,24].sum()),
        reads=int((q.started!=NONE).sum()),bytes=int(q.bytes.sum()),installs=int((q.done!=NONE).sum()),
        evictions=int((q.evicted!=NONE).sum()),peak_pages=int(q.pages.max()),held=int(np.count_nonzero(q.reason)),
        bad_pages=int(q.invalid.sum()),blocked=int(q.blocked.sum()),overflow=int(q.overflow.sum()),fauna_limit=int(q.limit.sum()),
        gs_peak=int(q.gs.max()),heap_peak=int(q.heap.max()),stack_used=int(item["hw"][3]),
        sound_max_voices=int(a.voices.max()),sound_cue_steps=int(np.count_nonzero(a.cues)),
        audio_errors=err,quiet=quiet,dropped=drops,checks=checks)


def pictures(key,a,b):
    # The regression uses the previous real framebuffer, at native resolution.
    stride=int((a["path"]/"H6.cfg").read_text().split()[-1])
    images=[]
    for item in (a,b):
        data=np.memmap(item["path"]/"H6.gs",dtype=np.uint8,mode="r").reshape(-1,448,448,4)
        ids=item["readback"][item["readback"]%stride==0]
        require(len(data)==len(ids),f"Frame count mismatch {key}")
        images.append(dict(zip(ids,data)))
    require(images[0].keys()==images[1].keys(),f"Capture alignment {key}")
    for i,cmd in enumerate(images[0]):
        x=images[0][cmd];y=images[1][cmd]
        changed=np.any(x!=y,axis=2)
        rgb=np.any(x[:,:,:3]!=y[:,:,:3],axis=2)
        inside=int(rgb[24:-24,24:-24].sum())
        # Includes the fixed control tail, after normal route measurements.
        t=a["sampled"][cmd]
        yield dict(route=key,index=i,command=int(cmd),
                   differing_rgba=int(changed.sum()),differing_rgb=int(rgb.sum()),
                   rim24=int(rgb.sum())-inside,max_delta=int(np.abs(x.astype(int)-y).max()),
                   cullC=int(t[42]&65535),cullTC=int(t[42]>>16),
                   clipC=int(t[43]&65535),clipTC=int(t[43]>>16),
                   near_mask=int(t[44]&65535),triangles=int(t[31]))


def effects(trace,out):
    """Descriptive subsets of the same observations. Never add the repeat to the total."""
    names=list(trace["metrics"])
    def join(arm,suffix=""):
        return np.concatenate([trace[r+"_"+arm+suffix] for r in TIMED])
    diff=join("H")-join("A")
    tail=diff[:,names.index("graphics_tail")]
    work=diff[:,names.index("service")]
    flora=diff[:,names.index("flora_submit")]
    count=join("A","_parts")
    require(np.array_equal(count,join("H","_parts")),"Unequal package counts")
    clip=count[:,2:].sum(axis=1)>0
    rows=[]
    for group,mask in [("all",np.ones(len(work),dtype=bool)),("tail-faster",tail<0),
                       ("tail-equal",tail==0),("tail-slower",tail>0),("clip",clip),
                       ("no-clip",~clip),("clip-untextured",count[:,2]>0)]:
        if not mask.any():continue
        rows.append(dict(group=group,n=int(mask.sum()),H_faster_frames=int((work[mask]<0).sum()),
                         service_delta_ms=num(work[mask].mean()),tail_delta_ms=num(tail[mask].mean()),
                         flora_delta_ms=num(flora[mask].mean()),service_paired_median_ms=num(np.median(work[mask]))))
    write(out/"effects.csv",rows)
    if "ridge-check_A" in trace:
        n=len(trace["ridge-check_A"])
        rows=[]
        for key in ["ridge","ridge-check"]:
            a,h=[trace[key+"_"+arm][:n,names.index("service")] for arm in "AH"]
            rows.append(dict(route=key,n=n,order="AH",A_mean_ms=num(a.mean()),H_mean_ms=num(h.mean()),
                        delta_ms=num((h-a).mean()),A_1257_ms=num(a[1257]),H_1257_ms=num(h[1257])))
        write(out/"prefix.csv",rows)


def disc_summary(area,tag,out):
    """Report only complete retail log windows. No diagnostic hooks in this ELF."""
    log=(area/"runs/disc"/tag/"emulog.txt").read_text(errors="replace")
    profile=(area/"runtime/disc/PCSX2/inis/PCSX2.ini").read_text(encoding="utf-8-sig")
    require(re.search(r"(?mi)^HostFs\s*=\s*false\s*$",profile),"HostFS enabled")
    require(r"ELF Loading: cdrom0:\TYRAX.ELF;1" in log and "H6 mounted DVD type=20" in log
            and "H23 ready=1" in log and "H23B resident=" not in log,"Expected retail DVD")
    require(not any(x in log for x in ("H6 FAIL","H17 lost-post","H23 ready=0")),"DVD failure")
    def entries(prefix):
        return [{k:int(n) for k,n in re.findall(r"(\w+)=(-?\d+)\b",line)}
                for line in log.splitlines() if prefix in line]
    pulse=entries("H17 pulse k=")
    flight=entries("H20 k=")
    sound=entries("H23 k=")
    pads=[p for p in entries("H15 pad k=") if not p["panel"]]
    require(pulse and flight and sound and pads,"Missing retail telemetry")
    row=dict(boot="cdrom0",hostfs=0,override=0,
             world_lba=int(re.search(r"H6 mounted DVD type=20 pages=(\d+)",log)[1]),
             **{k:sum(r[k] for r in pulse) for k in ("n","late","lost","read","install","invalid","cancel","stale")},
             pre_end_peak_ms=num(max(r["service"] for r in pulse)/MS),
             interval_peak_ms=num(max(r["peak"] for r in pulse)/MS),
             heap_peak=max(r["heap"] for r in pulse),queue_depth=max(r["depth"] for r in pulse),
             modes=len({r["mode"] for r in flight}),speed_max=max(r["v"] for r in flight)/100,
             descent_min=min(r["vy"] for r in flight)/100,altitude_max=max(r["h"] for r in flight)/100,
             max_pages_sampled=max(r["pages"] for r in pads),pad_holds=sum(bool(r["reason"]) for r in pads),
             **{"audio_"+k:sound[-1][k] for k in ("k","rpc","busy","err","drop","queue","max","wing","step","land","jump","hit")})
    write(out/"disc.csv",[row])
    print("DVD",row)


def report(args):
    sys.path[:0]=[str(args.lark)]+[str(args.project/f"Etap{n}"/("Wydanie_Kamera" if n==20 else "Wydanie")/"src")
                                   for n in (22,21,20,19)]
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    reference=defaultdict(list)
    rows=[];totals=[];objects=[];checks=[];shots=[];blocks=[];events=[]
    more=("ridge-check",) if (args.area/"runs/A/ridge-check/H6.done").exists() else ()
    private={}
    for key in TIMED+GROUND+REGRESSION+more:
        a,b=[load(args,key,arm) for arm in "AH"]
        checks.append(compare(key,a,b))
        if key in SCREENS:
            shots.extend(pictures(key,a,b))
        layer=("full" if key in TIMED else "terrain" if key in GROUND else
               "check" if key in more else "regression")
        for arm,item in zip("AH",(a,b)):
            objects.append(scene_row(key,arm,item))
            if layer in ("full","terrain"):
                reference[layer,arm].append(item["cost"])
            if layer=="regression":continue
            cost=item["cost"]
            q=item["q"]
            private[key+"_"+arm]=np.stack([cost[f] for f in cost],axis=1)
            private[key+"_"+arm+"_commands"]=q.command
            private[key+"_"+arm+"_parts"]=item["count"]
            bad=np.flatnonzero((cost["service"]>G)|(cost["interval"]>1.5*G))
            for j in np.unique(np.r_[bad,cost["service"].argmax()]):
                events.append(dict(route=key,arm=arm,index=int(j),step=int(q.step[j]),command=int(q.command[j]),
                       **{label+"_ms":num(val[j]) for label,val in cost.items()},
                       triangles=int(q.terrainTris[j]),cull=int(item["count"][j,:2].sum()),
                       clip=int(item["count"][j,2:].sum()),read=int(q.started[j]!=NONE),
                       install=int(q.done[j]!=NONE)))
            if key=="ridge":private["first_"+arm]=q
            if key=="ridge-check":
                orig=private["first_"+arm][:len(q)]
                require(not changes(q,orig,"px pz h speed orbit mode terrainTris roofs leaves rocks".split()),
                        "Tiebreaker no longer follows the same flight")
        if layer=="regression":continue
        phases(key,layer,a["cost"],b["cost"],rows,totals)
        blocks.extend(windows(key,a["cost"],b["cost"]))
    for layer in ("full","terrain"):
        def concat(arm):
            return {k:np.concatenate([part[k] for part in reference[layer,arm]]) for k in reference[layer,arm][0]}
        phases("all-"+layer,layer,concat("A"),concat("H"),rows,totals)
    for filename,items in [("frames",totals),("phases",rows),("scene",objects),("checks",checks),
                           ("images",shots),("windows",blocks),("events",events)]:
        write(out/(filename+".csv"),items)
    private["metrics"]=np.array(list(a["cost"]))
    effects(private,out)
    if args.per_step:
        np.savez_compressed(args.area/"per-step.npz",**private)
    print("Paired rows with differences:",[{k:v for k,v in row.items() if v and k!="n"} for row in checks if any(list(row.values())[2:])])
    print("GS readbacks",len(shots),"different pixels",sum(i["differing_rgba"] for i in shots))
    for r in totals:
        print(r["route"],r["n"],r["A_mean_ms"],r["H_mean_ms"],r["delta_mean_ms"],r["A_late"],r["H_late"],r["A_lost"],r["H_lost"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("project","area","out"):p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("--lark",type=Path,default=Path(__file__).resolve().parent.parent/"large-maps-23")
    p.add_argument("--per-step",action="store_true")
    p.add_argument("--disc-flight",metavar="TAG",help="Summarize an existing direct DVD flight only")
    args=p.parse_args()
    if args.disc_flight:
        args.out.mkdir(exist_ok=True,parents=True)
        disc_summary(args.area,args.disc_flight,args.out)
    else:
        report(args)
