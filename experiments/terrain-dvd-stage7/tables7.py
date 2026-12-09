"""Write the numerical appendix of the Stage 7 report using only checked results."""
from collections import Counter
from read7 import portable

def write(work,dest,summary):
    lines=[]
    add=lines.append
    def table(labels):
        add("\n| "+" | ".join(labels.split("/"))+" |")
        add("|"+" --- |"*len(labels.split("/")))
    def put(*vals):add("| "+" | ".join(map(str,vals))+" |")
    def q(t):return " / ".join(f"{t[k]:.3f}" for k in ("p50","p95","p99","max")) if t else "—"
    def count(s,key):
        x=s["counts"][key]
        return f'{x["n"]} ({100*x["share"]:.3f}%)'
    def read(label,file):
        return portable.read(work/"runs"/label/label.split("-")[1]/"decoded"/(file+".json"))
    cases=summary["primary"]
    lights={k:v for k,v in sorted(cases.items()) if "-light-" in k and "-quick-" not in k}
    add("# Stage 7 numerical appendix")
    add("\n[Back to the report](../report.md) · [Per-boot checksums and statistics](summary.json)")
    add("\n## Independent starts")
    add("\nAll timing quartets give P50, P95, P99 and maximum in milliseconds. One field is 4,920,115 ticks. Counts and fractions exclude initialization and position zero. The first six columns describe work and overruns. Period includes waiting for the next pose. Slip is the final delay from the original absolute timeline.")
    table("Boot/Work/Planner/Sum work, ms/Above 10 ms/Above one field/Period/Slip, ms")
    for k,b in lights.items():
        put(k,q(b["work"]),q(b["planner"]),round(b["work"]["sum"],1),count(b,"over10"),count(b,"overField"),q(b["period"]),round(b["slip"],4))
    add("\n## Terrain cost and visible geometry")
    add("\nUpdate includes prewarming. The next column charges the entire shared endFrame to terrain as a sensitivity check. All timing columns use same-frame samples. The last three columns count excursions, affected frames and the longest consecutive run beyond admission.")
    table("Boot/Update/Update plus endFrame/endFrame/Max triangles/Runs/Frames/Longest")
    for k,b in lights.items():
        x=b["counts"]["over15k"]
        put(k,q(b["terrainUpdate"]),q(b["terrainAndEnd"]),q(b["end"]),b["maxTriangles"],x["runs"],x["n"],x["longest"])
    add("\n## Planner tails")
    add("\nEach flag selects a potentially overlapping subset of frames. The table gives the largest conditional P99 and largest conditional maximum. All flag distributions are in summary.json. An isolated category can consist of very few observations.")
    table("Boot/Highest P99 flag/P99, ms/Highest maximum flag/Maximum, ms")
    for k,b in lights.items():
        g={a:v for a,v in b["plannerGroups"].items() if v}
        p=max(g,key=lambda a:g[a]["p99"]);m=max(g,key=lambda a:g[a]["max"])
        put(k,p,round(g[p]["p99"],4),m,round(g[m]["max"],4))
    add("\n## Persistent needs")
    add("\nThe denominator includes every observed run of at least 30 positions. Time is measured through the end of the first frame with compatible geometry submitted. The success timing quartet includes late successes. Index count uses a difference of at most 30 positions. Short, still-open episodes appear separately.")
    table("Boot/Total/On time/Share/Late/Expired/Open/By index/Success timing, ms/Short censored")
    for k,b in lights.items():
        d=b["held"]
        put(k,d["total"],d["onTime"],f'{100*d["onTime"]/d["total"]:.2f}%',d["late"],d["expired"],d["open"],d["within30indices"],q(d["delayMs"]),read(k,"delivery")["shortCensored"])
    add("\n## Probe routes")
    add("\nAll counts and times below come from the diagnostic executable, excluding position zero. The byte counts refer to the endFrame path. Any earlier preparation is timed separately. The cache and scope files preserve individual frames.")
    table("Boot/BBox self, ms/Baked builds/Baked hits/Stamp hits/Retained builds/Retained hits/Copied bytes/Retired bytes/VIF qwords/VU launches")
    for k in sorted(cases):
        if "-probe-" not in k:continue
        d=read(k,"attribution")["all"];c=d["counters"]
        put(k,round(sum(v for n,v in d["selfMs"].items() if n.startswith("Box")),2),
            *[c[n] for n in "bakedBuilds bakedHits stampHits retainedBuilds retainedHits copiedBytes retiredBytes vifQwords launches".split()])
    add("\n## Cache causes by route")
    add("\nThese are per-key diagnostic spans attributed at their recorded address and version. They can overlap the exclusive scope breakdown. Byte columns describe construction allocations or copies charged to the event, not a second RAM ledger. Zero means no such byte charge. A retirement is an exit event, while TTL and eviction describe later misses.")
    table("Boot/Cache and event/Entries/Block builds/Attributed ms/Attributed bytes")
    for k in sorted(cases):
        if "-probe-" not in k or k.split("-")[1] not in ("T1","T2","circuit"):continue
        for reason,v in sorted(read(k,"attribution")["all"]["changes"].items()):
            put(k,reason,v["events"],v["blocks"],round(v["ms"],4),v["bytes"])
    add("\n## Exposure and execution time")
    add("\nTimes are post-start sums in milliseconds. Planner includes the historical select and prepare spans minus service. Grid is timed expansion. Stream is the remaining service plus polling. Submission is the terrain draw loop and sits inside terrain update. Stalls can lie within other phases. Neither this table nor the inclusive probes should be summed across columns.")
    table("Boot/Planner/Grid/Stream/Update/Submit/Prewarm/endFrame/Blocked/Pacing/Loop")
    for k in lights:
        t=read(k,"summary")["times"]
        put(k,*[round(t[n]["sum"],3) for n in "planner decode stream terrainUpdate submit warm end stall wait work".split()])
    add("\n## Delivery and resource pressure")
    add("\nThese are exposure times summed over all unsatisfied persistent demands, in seconds of demand. Different needs can wait during the same interval. The columns show the largest categories. Each delivery.json also includes all smaller categories, observed failures and representative histories. The peak slot column describes a hypothetical transition. Physical storage remains capped at 64 slots.")
    table("Boot/Other work/Slot bound/Stitch/Ranking/Assessment/Grid/Disc/Peak slots/Donors/Linked/With gain")
    for k in sorted(cases):
        if "-probe-" not in k or k.split("-")[1] not in ("T1","T2","circuit"):continue
        d=read(k,"delivery")
        put(k,*[round(d["waitMs"][n]/1000,3) for n in ("other transaction","slot limit","stitch or neighbor","rank or not selected","assessing","preparing grid","disc outstanding")],
            cases[k]["proof"]["maxPeak"],d["donors"],d["linked"],d["usefulLinks"])
    add("\n## RAM controls")
    add("\nAll sizes are bytes. Live and reserved totals add charged symbols, matched heap increments and the largest sampled stack depth. Watermark uses differences of allocator high-water counters at the same camera index. Envelope charges all process heap growth above the minimum sampled control live heap. It is intentionally conservative. The last column pairs work samples before taking quantiles.")
    table("Boot/Static/Live/Reserved/Watermark/Envelope/Protected geometry/Retired Baked/Incremental work, ms")
    for file in sorted((work/"memory").glob("*/*/ledger.json")):
        for x in portable.read(file):
            put(x["label"],x["static"],x["peaks"]["withObservedStack"],x["peaks"]["terrainReserved"],x["pairedWatermark"],x["conservativeFootprint"],
                x["highestGeometryRetired"],x["peaks"]["grave"],q(x["incrementalWork"]))
    add("\n## Seven camera controls")
    add("\nEach group uses one guest pose. Depth is the P95 of shared native near-ground pixels, in metres. The two missing counts cover the near band and the full view outside both two-pixel silhouettes. Range is the farthest reconstructed ground hit in the horizontal plane. Packages for hypothetical cuts use the frozen strip templates. The target and triangle-only peaks describe simulated transitions from the root.")
    table("Arm/Frame/Surface/P95/Missing near/Missing beyond edges/Range, m/Triangles/Packages/Mask frequencies/Peak slots/Peak bytes")
    for arm,views in portable.read(work/"quality/quality.json").items():
        for f,v in views.items():
            for kind in (["actual","target","triangleOnly","finest"] if arm=="B" else ["actual"]):
                t=v[kind];m=t["metrics"];o=t["oracle"];freq=Counter(t["draw"].values())
                put(arm,f,kind,round(t["nearP95"],6),m["radial"]["0"]["missing"],t["missingBeyond2"],round(m["qMaxXZ"],2),
                    t["triangles"],t["packages"],", ".join(f"{a}×{n}" for a,n in sorted(freq.items())),o.get("transitionPeakSlots","—"),o.get("transitionPeakBytes","—"))
    add("\n## Structural scaling")
    add("\nCase names give map side, far radius and altitude in metres, then completion latency in frames. Counts are per-frame maxima except for the sum of deferrals and the minimum tile width measured at the hold. Metadata uses 128 direct-mapped entries. Host storage and the independent verifier are separate.")
    table("Arm/Case/Visits/Child tests/Neighbours/Hash probes/Metadata reads/Misses/Queue/Slots/Max atoms/Deferred total/Min tile, m/Restart publications")
    for file in sorted((work/"scale").glob("*/scaling.json")):
        for a in portable.read(file):
            put(file.parent.name,a["case"],*[a["max"][k] for k in "visits children neighborTests hashProbes metaReads metaMiss queue slots atoms".split()],
                a["totals"]["deferred"],a["holdMinTileMetres"],a["restartPublications"])
    (dest/"tables.md").write_text("\n".join(lines)+"\n",encoding="utf-8",newline="\n")
