"""Collect verified cache runs, paired EE ledgers and the playable headroom control."""
import argparse,csv,gzip,json,os,shutil,subprocess,sys
from pathlib import Path
from ledger import frames,digest,HEAP,MIB

def package(a):
    a.out.mkdir(exist_ok=True,parents=True)
    root=a.work;src=Path(__file__).parent
    def cp(source,relative):
        target=a.out/relative;target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(source,target)
    for f in (root/"ledger").glob("*"):
        if f.is_file():cp(f,Path("ledger")/f.name)
    paired=json.loads((root/"ledger/paired.json").read_text())
    types=json.loads((root/"ledger/types.json").read_text())
    def numbers(r,keys):return " / ".join(f"{r[k]:,}" for k in keys)
    rows=["# Stage 2 EE memory, renderer caches and playable headroom","",
       "The selected G0 R16 15k strip uses the same scene, collision, original Precise StaPip, full VU1 clipping, 64 descriptors, 3 MiB stream reserve and two 64 KiB DVD pages as the regular list comparison. Each arm cold-boots a real ISO with HostFS disabled. The long pair and list use one ELF. Profile 9 skips terrain catalogue setup and terrain submission. The camera, character, other scene submissions, logger and collision heightfield remain loaded in all three.","","## Six-cycle paired memory","",
       "| Arm | Sampled peak including static / over (+) or under (−) 8 MiB | Peak frame | Min free EE / GS | Free EE difference vs heap difference, max |","|---|---:|---:|---:|---:|"]
    for arm,q in paired.items():
        peak=q["maxTerrain"]; rows.append(f"| {arm} | {peak:,} B ({peak/MIB:.3f} MiB) / {peak-8*MIB:+,} B | {q['peak']['ledger']['frame']} | {q['minFreeEE']:,} / {q['minFreeGS']:,} B | {q['matchedFreeEEUncertainty']} B |")
    q=paired["long-strip"];s=q["chargedSymbols"];pk=q["peak"]["ledger"]
    anon=json.loads((root/"ledger/anonymous.json").read_text())["extraAllowanceBytes"]
    rows+=["",f"Each replay spans 240 entry frames, six consecutive 4,770-frame legacy cycles and 600 stationary hold frames, without reloading. The observer retains {q['samples']} matched frame ends, all historical anchors and both reversal windows. A single {q['loggerBytes']:,}-byte buffer replaces both heavy row loggers. One inherited 64-byte row remains allocated. The largest observed cost represents the sampled frames. Sub-frame allocator peaks and peaks between observations may exceed it.","",
           f"Full terrain at the selected peak equals {pk['deltaHeap']:,} B of incremental allocated heap plus {q['totalStatic']:,} B of disjoint ELF symbols. Fixed charges include {s['collision']:,} B for the shared native collision heights exactly once, {s['Store']:,} B for Store and its initializer guard, {s['edge and strip templates']:,} B for both linked representations and seam masks, {s['other Q static']:,} B of other terrain state and {s['Q and enclosing generated text']:,} B of implementation code. The text charge conservatively includes the complete generated terrain methods and enclosing loop, even their shared instructions. Symbol addresses, lengths, overlap and classification are in ledger/symbols.csv. Anonymous section padding and unnamed compiler literals are part of remaining EE occupancy. The method is a measured attribution, not an instruction-by-instruction link map.","",
           f"At f{pk['frame']}, {pk['cacheDelta']:,} B of the heap difference is identified global renderer cache, {pk['allocatedGeometry']:,} B is the full geometry reserve, {pk['allocatedCatalogue']:,} B is 1,365 fixed 80-byte nodes and {pk['unclassifiedHeap']:,} B remains unclassified allocator overhead or other heap effects. The cache and catalogue are already included in the paired heap. The residual EE occupancy is {pk['residualEE']:,} B after subtracting free EE, terrain and the sparse logger plus named benchmark static storage. EE totals use a 32 MiB machine. GS capacity is reported independently.","",
           "| Cycle end or final hold | Zero terrain free | G-list free | G-strip free | Strip change from preceding endpoint | Strip full terrain |","|---|---:|---:|---:|---:|---:|"]
    last=None
    for i,(l,r) in enumerate(zip(paired["long-list"]["cycleEnds"],q["cycleEnds"])):
        change="—" if last is None else f"{r['freeEE']-last:+,}"
        rows.append(f"| {i+1 if i<6 else 'hold'} / f{r['frame']} | {r['zeroFreeEE']:,} | {l['freeEE']:,} | {r['freeEE']:,} | {change} | {r['fullTerrain']:,} |");last=r["freeEE"]
    rows+=["",f"As a conservative sensitivity check, charging **every** byte in allocated ELF sections uncovered by any sized function or object symbol, plus all gaps between allocated sections ({anon:,} B), brings the selected sample to {q['maxTerrain']+anon:,} B ({(q['maxTerrain']+anon)/MIB:.3f} MiB). This charges anonymous data and padding of the full renderer, game and SDK to terrain, including all VU text and exception frames. Even that allocation leaves {8*MIB-q['maxTerrain']-anon:,} B below the terrain target. The measured primary subtotal above keeps these whole-image costs separate. See ledger/anonymous.json.","",
      "## Arena and cached allocations","",f"The linked Store itself is {types['Store']:,} B. Its {types['allSlots']:,} B slot array contains 64 descriptors of {types['Slot']:,} B, including {types['oneGrid']:,} B of compact decode input per slot. The optical page manager occupies {types['Pages']:,} B including 131,072 B of aligned input buffers. The selector cut, free extents and two node lookups occupy {types['Cut']:,}, {types['spans']:,}, {types['byId']+types['drawn']:,} B inside Store. Topology and transaction state are separate ELF symbols of {types['Topology']:,} and {types['job']:,} B. The 3 MiB reserve includes both vertex and colour storage at 32 B per record.","",
           "| Strip geometry pool | Bytes at full-terrain peak |","|---|---:|"]
    for k in ("activeBytes","pinnedBytes","incomingBytes","cachedBytes","protectedBytes","heldBytes","waitingBytes","biggestFree","totalFree","arenaOverhead","arenaHigh"):
        rows.append(f"| {k} | {pk[k]:,} |")
    rows+=[f"| occupied slots / free extents | {pk['slotUse']} / {pk['freeSpans']} |","",
      "The first five lines partition live geometry. Published includes any visible or hidden leaf of the current topology. The pinned line counts the permanent root when it is outside that cut. Incoming counts leased transaction participants outside the cut, protected counts recently drawn retired slots and cached counts the rest. Held and waiting overlap these roles. Free-block coalescing and 32-record allocation rounding are visible independently. Cumulative reserve refusals are distinct from selector-cap denials in the primary records. The G0 reserve high-water includes allocations between sparse sampling points. The active-cut byte count includes offscreen leaves. The full category changes and physical eviction/refusal totals are preserved for every sampled frame.","",
      "| Category | Strip at peak (all / no terrain) | Strip peak frame for category |","|---|---:|---:|"]
    for k in HEAP:
        rows.append(f"| {k} | {q['peak']['cache'][k]:,} / {q['peak']['zeroCache'][k]:,} | {q['componentPeakFrames'].get(k,'see raw rows')} |")
    rows+=["",f"At the same peak, pointer-range attribution identifies {pk['terrainBaked']:,} B of the active Baked arenas and {pk['terrainBounds']:,} B of BBoxes as terrain-owned. Retired arenas are counted at their true allocator-usable size. The hook counts BBox hit/miss, Baked cache keys and build events around the original endFrame, and decodes actual VIF dispatches in selected windows. Stamps, retained streams, table capacity, crossing and bake scratch are global renderer categories. Detached entries can be identified without a stale terrain address. Their terrain-only ownership cannot always be recovered after retirement.","",
      "## Reversal observations","",
      "| Arm / frame | Surface / records / bags | Loop (ms) | BBox hits / misses | Baked hits / built package blocks | Version misses BBox / content | Retired entries / bytes | MSCAL or MSCALF / MSCNT |","|---|---|---:|---:|---:|---:|---:|---:|"]
    for arm in ("long-list","long-strip"):
        fr=frames(root/"runs"/arm)
        for f in (1188,1980):
            r=fr[f]
            rows.append(f"| {arm} f{f} | {numbers(r,['surface','records','submittedBags'])} | {r['clockLoop']/294912:.3f} | {numbers(r,['terrainBBoxHits','terrainBBoxMisses'])} | {numbers(r,['bakedHits','bakedBuilds'])} | {numbers(r,['bakedBBoxVersion','bakedContentVersion'])} | {numbers(r,['bakedRetiredEntries','bakedRetiredUsable'])} | {numbers(r,['mscal','mscnt'])} |")
    rows+=["","## Same-camera frozen surfaces","",
      "| Surface triangles | Geometry | Records / bags / packages | Warm terrain Baked / BBox | Warm global cache bytes | First / warm BBox misses | First / warm Baked builds |","|---:|---|---|---:|---:|---:|---:|"]
    for cut in (20,23,25,27):
        names=[f"qualified-{cut}-{g}" for g in ("list","strip")]
        left,right=[frames(root/"runs"/n) for n in names]
        assert all(left[f]["drawHash"]==right[f]["drawHash"] and left[f]["surface"]==right[f]["surface"] for f in left)
        for g,fr in zip(("list","strip"),(left,right)):
            r=fr[119];f=fr[0];rows.append(f"| {r['surface']:,} | {g} | {numbers(r,['records','submittedBags','packages'])} | {numbers(r,['terrainBaked','terrainBounds'])} | {r['measuredCacheHeap']:,} | {f['terrainBBoxMisses']} / {r['terrainBBoxMisses']} | {f['bakedBuilds']} / {r['bakedBuilds']} |")
    rows+=["","All eight tests use the same fixed pose and disable cut culling for an all-bags population. Each pair's actual draw hash and real-triangle count match for all 120 frames. The first draw and warmed f119 are reported from the same cache image. For cold and warm render timings without cache-observer overhead, see the primary G-list/G-strip comparison.","",
       "## Paced traversals and user build","",
       "| Speed | Frames | 4 × 192 m leg | First / second / third / fourth endpoint free EE, nearest sampled frame | Minimum sampled EE / GS | Last hold EE |","|---:|---:|---|---|---|---:|"]
    for speed in (20,40):
        name=f"paced-loop-{speed}";fr=frames(root/"runs"/name);ids=list(fr);samps=[]
        for i in range(1,5):
            expected=120+i*11520//speed
            at=min(ids,key=lambda x:abs(x-expected));samps.append(f"f{at} {fr[at]['freeEE']:,}")
        rows.append(f"| {speed} m/s | {ids[-1]+1} | X −320 to −128 and back twice | {' / '.join(samps)} | {min(v['freeEE'] for v in fr.values()):,} / {min(v['freeGS'] for v in fr.values()):,} | {fr[ids[-1]]['freeEE']:,} |")
    head=json.loads((root/"headroom/guest/run.json").read_text());v=head["controls"]
    iop=json.loads((root/"headroom/guest/iop-modules.json").read_text())
    old=json.loads((a.kit/"controls/iop-verified-A/iop-modules.json").read_text())
    same=iop["modules"]==old["modules"]
    rows+=["",f"The s2final free-flight binary was booted in normal player-controlled mode. The only added state is 1,172 B of fixed counters and samples. No scripted route or cache walk is enabled. Its own Info query reported at least {v['minFreeEE']:,} B free EE and {v['minFreeGS']:,} B free GS across {v['samples']} observations (every 64 displayed frames, f64 through f2048). This idle user-built measurement and the moving six-cycle minima describe different workloads. The 20/40 m/s repeat uses its own paced diagnostic DVD, four 192-m legs across LOD regions and 128 held frames. It changes only the test camera and uses the selected scheduler.","",
       f"The IOP list from the running user fixture contains {iop['module_count']} modules with {iop['section_totals']['sections']:,} B of text, data and BSS in total. Exact names, addresses, sizes and module IDs match the original A measurement: {same}. These are resident module sections, not a complete IOP heap measurement. The EE DVD front end requests no new IOP module or explicit IOP heap. All observed GS-free values can be checked in the raw rows. The selected cache ran with its original limits, including Baked eviction and epoch/version handling.","",
       "The sparse observer counts events in sampled frames. Global entry/capacity declines between samples can indicate expiry, eviction or replacement; their individual reasons are not uniquely recoverable from a population difference. The observed terrain peak is below 8 MiB, so the accepted configuration uses the original cache policy. See the runtime lease/fence proof and failed-read evidence for the independent lifetime checks."]
    (a.out/"ledger.md").write_text("\n".join(rows)+"\n",encoding="utf-8")
    keep=["long-list","long-strip","long-zero"]+[f"qualified-{c}-{s}" for c in (20,23,25,27) for s in ("list","strip")]+["paced-loop-20","paced-loop-40"]
    for n in keep:
        origin=root/"runs"/n
        boot=json.loads((origin/"guest/run.json").read_text())
        assert boot["passed"] and not boot["hostfs"] and boot["pine_entry"]["matches_elf"]
        for file in ("STAGE2.CFG","QTEST.CFG","commands.log","test.layout.json","guest/run.json","guest/cache-summary.json","guest/cache-frames.csv.gz","guest/emulog.txt","guest/settings.ini"):
            cp(origin/file,Path("runs")/n/file)
    for name in ("build2","build3","playable"):
        for n in ("bin/t2m.elf","bin/t2m.elf.sym","build.log","manifest.json"):cp(root/name/n,Path("builds")/name/n)
    for f in ("commands.log","QTEST.CFG","headroom.layout.json","guest/run.json","guest/headroom.csv","guest/headroom.bin","guest/iop-modules.json","guest/emulog.txt","guest/settings.ini"):cp(root/"headroom"/f,Path("headroom")/f)
    for f in ["long-strip.json","long-list.json","long-zero.json","fixed-qualified-list.json","fixed-qualified-strip.json","paced-20.json","paced-40.json"]:cp(root/f,Path("plans")/f)
    for f in src.iterdir():
        if f.is_file():cp(f,Path("repro")/f.name)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("work","kit","out"):p.add_argument("--"+n,type=Path,required=True)
    package(p.parse_args())
