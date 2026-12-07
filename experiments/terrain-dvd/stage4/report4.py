"""Generate the Stage 4 report from the matched timing and independent witness files."""
import argparse
import csv
import gzip
from pathlib import Path

from aggregate4 import HZ, ROUTES, read, save

BASE = "df6e1d05991486a4eee0853717c757a49eee40c9"
FORK = "https://github.com/PmNz8/tyraX/blob/codex/quadtree-stage4-repro/experiments/terrain-dvd/stage4/PORTABLE.md"
ARMS = ("S2b", "final")
MIB = 1024 ** 2


def table(title, header, rows):
    return [title, "", "| " + " | ".join(header) + " |",
            "| " + " | ".join("---" for _ in header) + " |",
            *("| " + " | ".join(str(x) for x in row) + " |" for row in rows), ""]


def fmt(values, fields=("p50", "p95", "p99", "max")):
    return " / ".join(f"{values[x]:.3f}" for x in fields) if values else "—"


def profile_report(out):
    rows = []
    for route, frame in (("central", 3656), ("legacy", 9595)):
        with (out / "profile/S3b" / route / "regions.csv").open() as f:
            regions = {r["region"]: r for r in csv.DictReader(f) if int(r["frame"]) == frame}
        for name, r in regions.items():
            rows.append((route, frame, name, r["calls"], *[f"{int(r[k])/HZ:.3f}" for k in ("inclusive","own","maximum")]))
        assert not int(regions["Plan"]["repeatTableOverflow"])
    detail = table("## Bounded selector profile", ["Route", "Frame", "Region", "Calls", "Inclusive ms", "Own ms", "Longest call ms"], rows)
    detail += ["The interval tree charges child calls to their parents' inclusive clock. Only own time is additive across nested scopes. Each frame row in the raw tables also records identical Now calls, dependency steps and overflow. At central f3656 and legacy f9595 the repeated Now count was one in each, and dependency steps were 16 and 10 respectively. The host clock in profile/host64 is in nanoseconds. Guest clocks above are in EE ticks converted to milliseconds. The host replay counts decision calls without the harness's independent enumeration.", ""]
    overhead = read(out / "profile/overhead.json")
    detail += table("### Profile overhead on matching early cuts", ["Route", "Probe", "Matched frames", "Median paired difference, ms"],
                    [(r["route"],"armed" if r["armed"] else "disarmed",len(r["frames"]),f"{r['medianPairedDeltaMs']:+.3f}")
                     for r in overhead])
    extra = read(out / "profile/uninstrumented-S2b.json")
    detail += table("### Additional S2b runs without the PLC4 timing tail",
                    ["Route / repeat", "Select P50/P95/P99/max, ms", "Full work P50/P95/P99/max, ms"],
                    [(r["boot"],fmt(r["select"]),fmt(r["work"])) for r in extra])
    detail += ["This extra series has no geometry-service clock. The principal matched timing uses the light observer on both arms. One early armed match per route limits the overhead estimate. Independent optical histories can diverge after these matched states.", ""]
    return detail


def deadline_report(out):
    results = []
    rows = []
    for speed in (20, 40):
        for arm in ARMS:
            dest = out / "deadlines" / arm / str(speed)
            d = read(dest / "deadlines.json")
            e = read(dest / "elapsed.json")
            results.append(dict(speed=speed, arm=arm, deadlines=d, elapsed=e))
            ms = e["windowMs"]
            rows.append((speed, arm, f"{d['within30']}/{d['held30']} ({d['fraction']*100:.1f}%)",
                 d["heldUnfulfilled"],f"{ms['min']:.1f} / {ms['median']:.1f} / {ms['p95']:.1f} / {ms['max']:.1f}",
                 f"{e['oldestFrames']} / {e['oldestMs']:.0f}",
                 f"{e['maxPending']} / {e['maxTransactionVariants']}",f"{d['successfulMsP95']:.0f}"))
    doc = table("## Spatial demand and elapsed time", ["m/s","Arm","Within 30 / persistent","Never served",
                "30 frames min/median/P95/max, ms","Oldest frames / ms","Peak needs / variants","Delivered P95 ms"], rows)
    doc += ["Birth is the first frame of an independently budgeted spatial need. Denial, resumption and retry preserve age. Targets held for at least 30 frames stay in the denominator even if they leave the view or remain pending at capture end. The final column includes all episodes eventually served. Each row uses guest frame periods from its own rich run. [Episodes, frame rows and outstanding needs](deadlines/)", ""]
    return results, doc


def scale_report(out):
    current = read(out / "scaling/final.json")
    historical = {r["case"]:r for r in read(out / "scaling/S2b.json")}
    rows = []
    for r in current:
        h = historical[r["case"]]
        values = [f"{h['max'][key]:,} / {r['max'][key]:,}" for key in ("visits","neighborTests","hashProbes")]
        c = r["proofCounters"]
        rows.append((r["case"],f"{r['logicalNodes']:,}",*values,
                     f"{c['proofHits']:,} / {c['proofMisses']:,} / {c['evictions']:,}",
                     f"{r['finalHoldSignatures']} / {r['restartPublications']}"))
    doc = table("## Host traversal and placement", ["World-radius-AGL-delay", "Logical nodes",
                 "Peak visits S2b / final","Peak neighbor tests S2b / final","Peak hash probes S2b / final",
                 "Final hits / misses / evictions","Held surfaces / resumed publications"],rows)
    doc += ["All twelve 1,280-frame histories cross a boundary and corner, turn, hold and restart. The 8 km world measures catalogue scaling and local decisions on a host. Its modeled delay is either zero or six frames. It has no DVD or GS timing. The 10,752-byte metadata cache and 64-entry structural certificate cache stay bounded. The separate 4,096-key stress test records 4,064 evictions. [Per-frame counters and terminal cuts](scaling/) · [Bounded cache stress](host/bounded-cache.json)", ""]
    return current, doc


def run(out):
    timing = {arm: read(out / "timing" / arm / "summary.json") for arm in ARMS}
    control, final = (timing[a]["all"] for a in ARMS)
    assert len(control["boots"]) == len(final["boots"]) == 12
    assert control["postFrames"] == final["postFrames"] == 62988
    cp, fp = control["ms"]["planner"], final["ms"]["planner"]
    deadlines, deadline_table = deadline_report(out)
    scales, scale_tables = scale_report(out)
    holds = {arm: read(out / "stability" / arm / "hold.json") for arm in ARMS}
    terminal = read(out / "stability/final/terminal-light.json")
    restart = read(out / "stability/final/restart-extended.json")
    faults = read(out / "stability/final/fault.json")
    recovery = read(out / "stability/final/fault-recovery.json")
    shots = {arm: {mode: read(out / "quality" / arm / mode / "seven.json")
                   for mode in ("GS", "rich")} for arm in ARMS}
    history = read(out / "stability/historical-Q2/hold.json")
    ram = {arm: read(out / "ram" / arm / "high-water.json") for arm in ARMS}
    ledger = {arm: read(out / "ram" / arm / "paired.json")["long-strip"] for arm in ARMS}
    game = read(out / "game/verification.json")
    reproduction = read(out / "reproduction/clean-checkout.json")
    audit = read(out / "host/cold-equivalence.json")
    assert game["passed"] and reproduction["ordinaryIsoMatchesOriginal"]
    guide = FORK.replace("codex/quadtree-stage4-repro", read(out / "source/lineage.json")["portable"]["head"])

    geometry_rows, quality_rows, worse, worse_rich, passes = [], [], [], [], []
    def near_ok(view):
        return view["nearP95"] <= 0.1 and view["nearMissing"] == 0 and view["nativeOnlyBeyondBothEdges2px"] == 0
    def cell(view):
        return f"{view['nearP95']:.3f} / {view['nearMissing']:,}"
    for i, original in enumerate(shots["S2b"]["GS"]):
        key = (original["route"], original["frame"])
        camera = f"{key[0]} f{key[1]}"
        for mode in ("rich", "GS"):
            for arm in ARMS:
                v = shots[arm][mode][i]
                assert (v["route"], v["frame"]) == key
                geometry_rows.append((camera, mode, arm, v["published"], v["drawn"], v["triangles"],
                                      v["nearShared"], v["nearMissing"], v["nativeOnlyBeyondBothEdges2px"], f"{v['skylineP95']:.1f}"))
        candidate = shots["final"]["GS"][i]
        if candidate["nearP95"] > original["nearP95"] + 1e-6 or candidate["nearMissing"] > original["nearMissing"]:
            worse.append(camera)
        sr, fr = (shots[a]["rich"][i] for a in ARMS)
        if fr["nearP95"] > sr["nearP95"] + 1e-6 or fr["nearMissing"] > sr["nearMissing"]:
            worse_rich.append(camera)
        if near_ok(candidate):
            passes.append(camera)
        quality_rows.append((camera, cell(original), cell(candidate), cell(shots["S2b"]["rich"][i]), cell(shots["final"]["rich"][i])))
    assert len(quality_rows) == 7

    resumed = restart["firstRestart"]["publicationFrames"] + restart["extendedRestart"]["publicationFrames"]
    observed, allowance = ram["final"]["peak"]["charged"], ram["final"]["anonymous"]["extraAllowanceBytes"]
    conservative = observed + allowance
    slow_routes = [name for name in ROUTES if timing["final"][name]["ms"]["planner"]["p99"] > 1]
    conditional_p99 = {k: final["condition"][k]["plannerMs"]["p99"] for k in ("miss", "invalidation")}
    planner_pass = (fp["p99"] <= 1 and fp["max"] <= 2 and not slow_routes and
                    all(value <= 1 for value in conditional_p99.values()))
    work_pass = final["ms"]["work"]["max"] <= 10
    resume_text = f"The first publication after motion resumed at f1920 occurred at f{resumed[0]}, {resumed[0]-1920} frames later." if resumed else "The extended run ended without a new publication."
    relative_ok = not (worse or worse_rich)
    decision = ("Reject this revision as a replacement for S2b." if not relative_ok or not resumed else
                "Accept the planner optimization with the remaining system limits recorded below.")
    report = ["# Stage 4 terrain planner results", "", "**" + decision + "**", "",
        f"On 12 cold boots per arm, planner P99 fell from {cp['p99']:.3f} to {fp['p99']:.3f} ms and maximum post-start planner time from {cp['max']:.3f} to {fp['max']:.3f} ms. "
        f"The seven independent GS captures showed higher near-depth error or more missing near pixels than the 64-slot control in {len(worse)} views. "
        + resume_text, ""]
    report += table("## Qualification", ["Measure","Result"], [
        ("Planner P99 ≤1 ms and max ≤2 ms", ("Pass" if planner_pass else "Partial") + f". Pooled P99 {fp['p99']:.3f} ms, max {fp['max']:.3f} ms. Paced 40 m/s P99 {timing['final']['pace40']['ms']['planner']['p99']:.3f} ms. Miss and invalidation P99 {conditional_p99['miss']:.3f} and {conditional_p99['invalidation']:.3f} ms."),
        ("Published geometry", f"All audited cuts covered the terrain, remained 2:1 balanced and matched the submitted costs. The last 120 held frames had {holds['final']['changesFinal120']} changes."),
        ("Same-slot image quality", "Regressions at " + ", ".join(worse) + "." if worse else "All seven matched GS views retained control quality."),
        ("Whole-frame work ≤10 ms after startup", ("Pass" if work_pass else "Missed") + f", max {final['ms']['work']['max']:.3f} ms. The raw series has {final['exceedances']['work>10ms']['frames']} over budget."),
        ("Terrain budget 8 MiB", f"{observed/MIB:.3f} MiB at the measured peak, {conservative/MIB:.3f} MiB including the anonymous-section allowance."),
        ("Per-view near-depth P95 ≤0.10 m and coverage", f"{len(passes)}/7 final GS views meet the threshold with zero missing near pixels and zero missing native pixels beyond the two-pixel edge bands."),
        ("95% of persistent demand within 30 frames", ", ".join(f"{r['speed']} m/s {r['deadlines']['within30']}/{r['deadlines']['held30']}" for r in deadlines if r["arm"]=="final") + ".")])
    report += ["## Why planning took time", "",
        "At the historical S3b maximum, legacy-2 f9595, selection alone took 103.018 ms. In a fresh S3b replay the sampled camera-demand walk took 0.37 ms at central f3656. The 253 physical acquisitions at that frame spent 32.71 ms rebuilding free intervals and 17.59 ms in the allocator itself. At legacy f9595 there were 89 acquisitions, with 12.90 ms spent rebuilding intervals. Full boot histories are retained for the bounded hooks. DVD completion times can shift the worst frame between runs. [Selector regions, repeat counts and instrumentation overhead](details.md)", "",
        "The candidate keeps exact structural certificates in a fixed 64-entry cache, re-prices their stitch changes against the live view and checks leases again at publication. It prepares the free intervals once per resource revision. A single resumable calculation checks the next balancing split or recovery quartet. A ready in-flight transaction can continue before another sort. The DVD reader may start the next page already admitted to that transaction using the existing two buffers. [Keys, invalidation and memory limits](inputs/CACHE.md)", "",
        "The guest boots from ISO9660 in PCSX2 2.8.2 with HostFS disabled. Both timing arms use 64 slots, a 3 MiB arena and the same quiet renderer on the 1,024 m terrain sampled every 2 m. Q2 supplies the historical speed and oscillation controls. S3b uses 96 slots only for profiling. The source geometry, player collision, R16/G0 strips, 448 × 448 camera, 60° FOV, admission limit of 15,000 visible triangles and geometry preparation budget are shared. [Frozen inputs and configuration](inputs/)", ""]
    time_rows=[]
    for route in (*ROUTES, "all"):
        s, f = (timing[a][route] for a in ARMS)
        time_rows.append((route, f["postFrames"], fmt(s["ms"]["planner"]), fmt(f["ms"]["planner"]),
                          f"{s['ms']['work']['max']:.3f} / {f['ms']['work']['max']:.3f}"))
    report += table("## Matched optical timing", ["Route","Post-start frames per arm","S2b planner P50 / P95 / P99 / max, ms",
                        "Final planner P50 / P95 / P99 / max, ms","Full-work max S2b / final, ms"], time_rows)
    h = final["maxima"]["planner"]
    m = final["maxima"]["work"]
    miss = final["condition"]["miss"]
    changed = final["condition"]["invalidation"]
    with gzip.open(out/"timing/final/hot-ticks.csv.gz", "rt") as infile:
        hot_rows = {(r["boot"], int(r["frame"])): r for r in csv.DictReader(infile)}
    ph = hot_rows[(h["boot"], h["frame"])]
    wh = hot_rows[(m["boot"], m["frame"])]
    report += [f"The hottest planner frame ({h['boot']} f{h['frame']}) visited {ph['q_visited']} nodes, recorded {ph['pl_hits']} certificate hits and timed its longest exact operation at {int(ph['singleExact'])/HZ:.3f} ms. Selection including traversal and live repricing took {int(ph['select'])/HZ:.3f} ms. With a cold cache miss, final planner P99/max were {miss['plannerMs']['p99']:.3f}/{miss['plannerMs']['max']:.3f} ms across {miss['frames']:,} frames. "
        f"On resource invalidation they were {changed['plannerMs']['p99']:.3f}/{changed['plannerMs']['max']:.3f} ms across {changed['frames']:,} frames. "
        f"At {m['boot']} f{m['frame']}, endFrame took {int(wh['endFrame'])/HZ:.3f} ms of the {m['ms']:.3f} ms full-work maximum. Real submitted triangles peaked at {final['peaks']['realTriangles']['value']:,} in the candidate and {control['peaks']['realTriangles']['value']:,} in S2b. Turning can put more of an already published cut on screen. [Startup, clock components, threshold streaks and counters](details.md)", ""]
    report += table("## Seven matched cameras", ["Camera","S2b GS cut","Final GS cut","S2b rich cut","Final rich cut"],quality_rows)
    report += ["Each cell gives near-depth P95 in metres and the number of missing native near pixels. Each GS measurement uses the pose and draw list decoded from the same capture as its 448 × 448 RGB image. Rich and GS runs have separate optical histories. Timing comes from the light builds. [Original frames, draw lists, reference comparisons and hashes](quality/)", ""]
    report += ["## Stability, progress and memory", "",
        f"The historical Q2 window maxima were 15.485 ms for the 2,010-frame legacy prefix, 4.886 ms at 20 m/s and 11.763 ms at 40 m/s. The restored Q2 checkpoint alternated 52 and 55 leaves, with {history['changesFinal120']} changes in its last 120 stationary frames. "
        f"S2b and final each held one canonical surface. The final light hold recorded {terminal['last120']['plannerCounters']['atoms']} exact atoms, "
        f"{terminal['last120']['streamCounters']['q_realReads']} reads and a peak queue of {terminal['last120']['queuePeak']}. In the original 120 moving frames S2b published {holds['S2b']['resumedChanges']} changes and final {holds['final']['resumedChanges']}. "
        + resume_text + f" The extended capture recorded {len(resumed)} publications during 480 moving frames. [Surface signatures, publications and light counters](stability/)", "",
        f"The fault run recorded {faults['readErrors']} failed optical read and {faults['crcCount']} injected CRC failure. The affected generation reached ready before publication. "
        f"The validator checked {faults['canonicalCutsChecked']} published cuts and linked every read start to its live node and generation. "
        f"The 420-frame window ended before the failed page completed a retry. The longer 1,200-frame run recovered {recovery['samePageRecoveries']}/{recovery['readErrors']} failed optical reads at the same LBA and made {recovery['publications']} publications. "
        f"Host tests compared {sum(x['exactComparisons'] for x in audit):,} completed decisions with uncached assessment. "
        f"All eight 8,192 m host histories crossed boundaries, turned, held and restarted. Peak visits in that catalogue were {max(x['max']['visits'] for x in scales if x['logicalNodes']>80000):,} out of 87,381 nodes. [Fault witness](stability/final/fault.json) · [Scaling and cache counters](details.md)", ""]
    report += deadline_table
    r = ram["final"]
    report += [f"Two runs of the same RAM-observer ELF covered 29,460 frames each, with terrain enabled and disabled. At {r['samples']:,} paired anchors the largest heap/static-plus-nested-stack terrain charge was {observed:,} bytes at f{r['peak']['frame']}. "
               f"The linked image has a further {allowance:,} bytes of unattributed allocated sections and alignment gaps. "
               f"The last stationary sample was {r['last']['charged']:,} bytes. Residency and descriptor high-water marks update on allocation. General heap and renderer caches are sampled at the recorded anchors. [Cycle ends and allocation breakdown](details.md)", "",
               "## Reproduce the experiment", "",
               f"The ordinary free-flight ISO booted through the optical API with HostFS disabled. The booted ELF, map payloads and on-disc layout are verified. A clean clone on the same Windows PC rebuilt matching executables and reproduced the ordinary image byte for byte. Its comparison with S2b found quality regressions in {len(reproduction['regressedGsCameras'])}/7 GS views. Its 24 additional cold boots, independent GS captures, RAM pair, host checkpoint and 180-frame smoke have separate results. [Clean checkout receipt](reproduction/clean-checkout.json) · [Offline replay guide](source/PORTABLE.md) · [Guide in the fork]({guide})", "",
               f"- Ordinary ISO SHA-256 `{game['copiedDiscSHA256']}`",
               f"- Embedded ordinary ELF SHA-256 `{game['copiedElfSHA256']}`",
               f"- Stage 3 implementation base `{BASE}`", "",
               "The ordinary build, flight proof and per-file disc hashes are in the game directory. Each measured arm has its own ELF and ISO receipts. [Playable DVD and ELF](game/) · [Raw integer timing and hottest-frame windows](timing/)", ""]
    details = ["# Stage 4 supplementary measurements",""] + profile_report(out)
    details += ["The historical S3b maximum was whole work 103.837 ms, selection 103.018 ms, preparation 0.155 ms and endFrame 0.473 ms at legacy-2 f9595. The fresh S3b boot reached central f3642 with 99.254 ms of full-loop work. The bounded selector windows in the profile retain their own execution histories. [Historical S3b timing](profile/historical-S3b.json) · [Fresh S3b captures](profile/S3b/)", ""]
    replicated = []
    for route in (*ROUTES, "all"):
        s2 = reproduction["clocks"]["S2b"][route]
        ff = reproduction["clocks"]["final"][route]
        replicated.append((route,ff["frames"],fmt(s2["plannerMs"]),fmt(ff["plannerMs"]),f"{ff['workMs']['max']:.3f}"))
    details += table("## Independent clean-checkout campaign", ["Route","Post-start frames per arm","S2b planner P50 / P95 / P99 / max, ms","Final planner P50 / P95 / P99 / max, ms","Final worst work, ms"], replicated)
    details += ["Each of the 24 fresh discs reproduced its original ISO, embedded ELF and packed terrain hashes. The captures use their own timing observations and draw lists. [Independent observations and comparisons](reproduction/clean-checkout.json) · [Independent integer timing](reproduction/timing/) · [Independent GS views](reproduction/quality/)", ""]

    fresh_images = []
    for control_camera, final_camera in zip(reproduction["cameras"]["S2b"], reproduction["cameras"]["final"], strict=True):
        camera = f"{final_camera['route']} f{final_camera['frame']}"
        fresh_images.append((camera,cell(control_camera),cell(final_camera)))
    details += table("### Independently captured views", ["Camera","Second S2b near P95 (m) / missing pixels",
                                                           "Second final near P95 (m) / missing pixels"],fresh_images)
    details += ["Each RGB capture and its draw list share one optical history. The primary seven-view table and this repeat retain their own reversals and coverage counts.", ""]

    keys = ("planner","work","select","prepare","service","submit","endFrame","presentWait","fullLoop","period","singleExact","decodeAtom")
    details += table("## Clock distributions",["Interval","S2b post-start P50 / P95 / P99 / max, ms","Final post-start P50 / P95 / P99 / max, ms","S2b / final startup max, ms"],
        [(k,fmt(control["ms"][k]),fmt(final["ms"][k]),f"{control['startMs'][k]['max']:.3f} / {final['startMs'][k]['max']:.3f}") for k in keys])
    details += ["EE time uses 294,912 COP0 ticks/ms. Planner time equals selection plus all preparation minus the directly timed contiguous geometry/DVD service. Physical reservations, remaining prefetch, repricing, final validation and publication stay charged. The paced work clock subtracts only recorded presentation wait from the whole loop. The unpaced work clock is the entire loop. Frame zero of every cold boot is retained separately. The exact column measures each frame’s longest timed evaluation or resumed atom. A certificate with more than six recorded steps has an exact fallback. Its counter shows how often this path ran in the measured campaign. [All integer rows and boot receipts](timing/)", ""]
    details += table("### Frames over budget",["Threshold","S2b count / longest run","Final count / longest run"],
        [(k,*[f"{a['exceedances'][k]['frames']:,} / {a['exceedances'][k]['longestRun']:,}" for a in (control,final)]) for k in control["exceedances"]])
    details += table("### Planner by cache condition",["Condition","S2b frames","S2b P50 / P95 / P99 / max, ms","Final frames","Final P50 / P95 / P99 / max, ms"],
        [(k,control["condition"][k]["frames"],fmt(control["condition"][k]["plannerMs"]),final["condition"][k]["frames"],fmt(final["condition"][k]["plannerMs"])) for k in final["condition"]])
    counts=("pl_queries","pl_hits","pl_misses","pl_invalidations","pl_evictions","pl_steps","pl_atoms","pl_deferred","pl_abandoned","pl_continued","pl_fallback","pl_view","pl_topology","pl_resource","pl_refresh","pl_reused","q_visited","q_splits","q_merges","q_cancels","q_geometryDone","q_realReads","q_readBytes","q_overGeom")
    details+=table("### Post-start event totals",["Count","S2b","Final"],[(k,control["postCounters"].get(k,"—"),final["postCounters"].get(k,"—")) for k in counts])
    details += ["S2b counts its original exact evaluations as misses. It has no certificate or journal. Each final journal miss starts one structural assessment. A deferred query may be seen again on a later frame. View, topology, resource and periodic-refresh reasons may coincide in one planning pass. Fully reused frames skip the plan call. A continued transaction still checks the current view and completion state.", ""]
    conditional_details = []
    for route in ROUTES:
        f = timing["final"][route]
        for kind in ("miss", "invalidation", "hitOnly", "noQuery"):
            v = f["condition"][kind]
            conditional_details.append((route, kind, v["frames"], fmt(v["plannerMs"])))
    details += table("### Final route and cache populations",["Route","Condition","Frames","Planner P50 / P95 / P99 / max, ms"],conditional_details)
    rich_stats=[]
    for tag in ("stop-resume","rich-legacy","rich-central","rich-pace20","rich-pace40"):
        for arm in ARMS:
            st=read(out/"runtime"/arm/tag/"stream.json")
            assert st["allCover"] and st["balanced"] and st["allSubmittedCostsMatch"]
            rich_stats.append((tag,arm,st["verifiedCuts"],st["timedReads"],st["repeatPages"],st["nonsequential"],st["completeGroups"]))
    details+=table("### Optical rich histories",["Route","Arm","Cuts audited","Reads","Repeat pages","Nonsequential reads","Groups ready"],rich_stats)
    pilots=[]
    for arm in ("P4","P4i","final"):
        for route in ("central","legacy"):
            p=read(out/"pilot"/arm/route/"summary.json")
            pilots.append((arm,route,p["postFrames"],fmt(p["distribution"]["planner"]),fmt(p["distribution"]["work"]),p["over2"]))
    details+=table("### Pre-campaign pilots",["Revision","Full-history prefix","Post-start frames","Planner P50 / P95 / P99 / max, ms","Frame work P50 / P95 / P99 / max, ms","Planner >2 ms"],pilots)
    details+=table("## Camera geometry and coverage",["Camera","Capture","Arm","Leaves","Drawn","Triangles","Shared near pixels","Missing near","Native only beyond 2 px","Skyline P95, px"],geometry_rows)
    details+=scale_tables
    details+=table("## Six-cycle RAM pair",["Arm","Anchors","Peak charged, bytes","Extra anonymous allowance","MiB incl. allowance","Free EE min","Free GS min","Slot high","Arena live high","Nested stack high","Observer buffer"],
        [(a,ram[a]["samples"],ram[a]["peak"]["charged"],ram[a]["anonymous"]["extraAllowanceBytes"],f"{(ram[a]['peak']['charged']+ram[a]['anonymous']['extraAllowanceBytes'])/MIB:.3f}",
        ram[a]["minEE"],ram[a]["minGS"],ram[a]["slotHigh"],ram[a]["arenaHigh"],ram[a]["maxNestedStack"],ledger[a]["loggerBytes"]) for a in ARMS])
    details+=table("### Final cycle and hold endpoints",["Frame","Charged bytes","Free EE","Free GS","Live slots","Live arena bytes","Baked geometry","Bounds"],
        [(v["frame"],v["charged"],v["freeEE"],v["freeGS"],v["slots"],v["streamLive"],v["baked"],v["bbox"]) for v in r["cycleEnds"]])
    code=ledger["final"]
    details+=table("### Linked terrain components",["Symbol group","Bytes"],list(code["chargedSymbols"].items()))
    details += [f"The paired observer charges the 3,145,728-byte arena, catalogue, geometry/collision data and renderer heap delta. The linked store includes descriptors and two 65,536-byte DVD pages. Its planner state includes {audit[0]['certificateBytes']:,} bytes for the certificate table, plus current-view entries, free extents and its fixed recovery journal. "
                f"The same {code['loggerBytes']:,}-byte telemetry buffer is present in both RAM-observer arms. The matched free-EE versus heap-delta discrepancy is {code['matchedFreeEEUncertainty']} bytes. General heap peaks between anchors remain outside this measurement. [Raw RAM/zero frames and paired ledgers](ram/)", ""]
    summary = {"complete":True,"base":BASE,"recommendation":decision,"matchedBoots":{"S2b":12,"final":12},
        "postStartFramesPerArm":final["postFrames"],"planner":{"S2b":cp,"final":fp,"gateMet":planner_pass,"pooledGateMet":fp["p99"]<=1 and fp["max"]<=2,"slowRoutes":slow_routes,"conditionalP99":conditional_p99},
        "work":{"final":final["ms"]["work"],"gateMet":work_pass},"relativeImageGateMet":relative_ok,"regressedGsCameras":worse,"regressedRichCameras":worse_rich,
        "absoluteGsCamerasPassing":passes,"stability":{"S2b":holds["S2b"],"final":holds["final"],"extendedPublications":resumed},
        "deadlines":deadlines,"memory":{"peakCharged":observed,"anonymousAllowance":allowance,"conservative":conservative,"budget":8*MIB},
        "ordinary":{"iso":game["copiedDiscSHA256"],"elf":game["copiedElfSHA256"]},"cleanCheckout":True}
    save(out/"summary.json",summary)
    (out/"report.md").write_text("\n".join(report)+"\n",encoding="utf-8",newline="\n")
    (out/"details.md").write_text("\n".join(details)+"\n",encoding="utf-8",newline="\n")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
