"""Write the EE pilot report from the retained run summaries."""
import argparse
import json
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def report(root):
    d=read(root/"runs.json")
    s=read(root/"secondary.json")
    frontier=read(root/"frontier.json")
    stream={}
    for group in ("runs","secondary"):
        for path in (root/group).glob("*/derived/stream.json"):
            stream[path.parent.parent.name]=read(path)

    out=["# Regular terrain EE pilots","",
        "These optical boots use the same R16 executable, the frozen replay, static diffuse A lighting, a 3 MiB stream arena, 64 descriptors and two 64 KiB DVD buffers. Each result in this report is one cold boot. Warm distributions exclude startup row zero. The first 2,010 legacy rows cover both instant turns. Rich runs instrument every frame and have independent optical and admission histories. The main report contains the replicated final boots, paced flight and framebuffer checks.","",
        "## Dynamic Q-match, nominal limits and instant turns","",
        "| Run | Nominal tris | Loop P99 / max, ms | >10 / >16.67 ms | Tris over limit, frames / longest | Worst tris | 1188 ms / tris | 1980 ms / tris |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k in ("D-list-10k","D-strip-10k","D-list","D-strip","D-strip-stable","D-strip-rich","D-strip-stable-rich","F-strip","D-G1-strip","D-G1-stable-strip"):
        v=(d|s)[k]; cap=v["triangleBudget"]; a,b=v["turns"]["1188"],v["turns"]["1980"]
        out.append(f"| {k} | {cap['nominal']} | {v['clock_loop']['p99']:.3f} / {v['clock_loop']['max']:.3f} | {v['over10']} / {v['over16_67']} | {cap['framesOver']} / {cap['longestRun']} | {cap['maximum']} | {a['loop']:.3f} / {a['triangles']} | {b['loop']:.3f} / {b['triangles']} |")
    out.extend(["","The limits gate the incremental publication of a split using actual mask-specific visible cost. A change of viewing direction can expose many already-published leaves before a merge is available. The triangles-over-limit columns count the submitted surface triangles on every warm frame. Both 10k and 15k admission settings overshoot in this replay. The guest preserves the cut while it coarsens. Treating a nominal cap as an absolute draw bound would misstate these results.","",
        "| Run | Selection / prepare / submit P99, ms | endFrame P99, ms | Split / merge / cancel | RAM refusals | Peak live arena bytes | Timed reads | Read / copied bytes |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"])
    for k in ("D-list","D-strip","D-strip-stable","F-strip","D-G1-strip","D-G1-stable-strip"):
        v=(d|s)[k]
        out.append(f"| {k} | {v['q_select']['p99']:.3f} / {v['q_prepare']['p99']:.3f} / {v['q_submit']['p99']:.3f} | {v['clock_end']['p99']:.3f} | {v['q_splits']} / {v['q_merges']} / {v['q_cancels']} | {v['q_blockedRam']} | {int(v['q_liveBytes']['max'])} | {v['q_realReads']} | {v['q_readBytes']} / {v['q_usedBytes']} |")
    out.extend(["","Copied bytes are logical bytes copied from staging into a slot grid. A second edge variant or retry can copy the same height samples again. Event 11 binds the initiating logical request to its read sequence. The event file records page start and observed completion with physical LBA, read extent and COP0 timestamp. Optical time on PCSX2 describes this emulator and drive model.","",
        "## Resident cost at identical cuts","",
        "The indexed template list and strip decode the same number of real, nondegenerate surface triangles. The row counts every submitted vertex record including strip seam/turn/padding degenerates. The parcel column sums ceil(records / bag.packageSize) before the native clipper and strip refinement. The count of resulting GS packets after clipping was not instrumented in these runs. The whole map rows disable application frustum/window/radius culling and retain the engine's normal precise clipping and native strip refinement. A whole-map submit can still contain many off-screen parcels. P99 here is the guest's complete loop. The synchronized throughput control is a separate instrument.","",
        "| Cut / run | Visible surface tris (peak) | List / strip records | List / strip source parcels | Peak bags | List / strip P99, ms |",
        "|---|---:|---:|---:|---:|---:|"])
    pairs=[("window R-list/R-strip",d["R-list"],d["R-strip"])]
    pairs+= [(f"all-{c}-0/1",s[f"all-{c}-0"],s[f"all-{c}-1"]) for c in [20,23,25,27]]
    for name,l,t in pairs:
        assert l["clock_stride1"]["max"]==t["clock_stride1"]["max"] and l["q_bags"]["max"]==t["q_bags"]["max"]
        out.append(f"| {name} | {int(t['clock_stride1']['max'])} | {int(l['q_records']['max'])} / {int(t['q_records']['max'])} | {int(l['clock_stride2']['max'])} / {int(t['clock_stride2']['max'])} | {int(t['q_bags']['max'])} | {l['clock_loop']['p99']:.3f} / {t['clock_loop']['p99']:.3f} |")
    out.extend(["","## Initial resident frontier comparison","","The root, four and sixteen initial leaves cover the same area. All three pilots stream from the G0 pack with strips and the 15k cap. The configuration chooses a minimum depth for coarsening. Runtime can retire superseded parent variants after the usual protection window. Startup time includes boot reads and expansion. Peak live bytes count allocated geometry stream blocks, within the full 3 MiB reservation.","",
        "| Run | Initial leaves | Boot-ready ms | Loop P99 / max, ms | Peak live stream bytes | Splits / merges | Peak visible triangles |",
        "|---|---:|---:|---:|---:|---:|---:|"])
    for k,n,group in [("frontier-0",1,"frontier"),("D-strip",4,"runs"),("frontier-2",16,"frontier")]:
        v=(frontier|d)[k]
        ms=read(root/group/k/"guest/pilot-summary.json")["header"]["bootTicks"]/294912
        out.append(f"| {k} | {n} | {ms:.2f} | {v['clock_loop']['p99']:.3f} / {v['clock_loop']['max']:.3f} | {int(v['q_liveBytes']['max'])} | {v['q_splits']} / {v['q_merges']} | {int(v['clock_stride1']['max'])} |")
    out.extend(["","## Deadline and optical history","","Coarse counts are desired node-frames covered by an actually drawn ancestor. This test counts conservative footprints. It does not measure pixel area. Stale durations describe completed episodes. The final row of each trace leaves open episodes. A group includes the new quartet or parent and its seam-changing neighbors. Admission is the common reservation frame of the ultimately committed variants, with already-ready cached variants retained. Committed-group statistics exclude transactions that were abandoned or never ready.","",
        "| Run | Verified cut states | Coarser / eligible desired node-frames | Complete stale P50 / P95, frames | Complete groups | Group-ready P95, guest ms | Reads / sequential transitions / repeated LBA | Sum absolute end-to-next-start sectors |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"])
    for k,v in sorted(stream.items()):
        stale=v['completeStaleFrames']; ready=v["admissionToGroupReadyGuestMs"]
        out.append(f"| {k} | {v['verifiedCuts']} | {v['coarser']} / {v['potential']} | {stale['p50']:.1f} / {stale['p95']:.1f} | {v['completeGroups']} | {ready['p95']:.1f} | {v['timedReads']} / {v['sequential']} / {v['repeatPages']} | {v['endToStartSectorSum']} |")
    out.extend(["","The G1 sibling-quartet layout increases discontinuous transitions on this workload and covers fewer desired footprints at the intended resolution. Retaining the pending split in B1 reduces retarget cancellations here. It leaves the stale-detail tail and turn cost high. G0 strip with ordinary Q4 retargeting and the four-leaf minimum is the selected comparison configuration.","",
        "Each rich trace includes raw optical start/completion events, admission/read/ready/publish/first-submit events, generation and edge mask, complete or truncated demand and reservation episodes, the five per-frame node masks, count of queued reservations superseded by a later reservation at the same generation, and ordered captured reads. Independently reconstructed cuts cover the domain, pass the 2:1 test and match actual submitted triangle, record and source parcel totals in every rich frame. Demand-to-first-submit quantiles are conditional on an exact node match. Revoked and still-unmatched demands are reported separately in stream.json. The event stream can identify cancellation with cached payloads and physical page re-reads. It does not isolate a unique cancellation cause for every individual copied byte.","",
        "## Faults and buffer lifetime","","F-strip adds five simulated frame delays, periodic modeled I/O failures and one intentional node CRC mismatch on top of genuine ISO reads. The retained run.json mailbox reports one rejected CRC and four injected I/O failures. The rich cut remained valid through those events. The EOF series exercises real corrupted files. The last grid read reached LBA 3437, read eleven sectors and booted. Changing one byte at that location caused three CRC rejections and a boot error of 15. Bad catalog magic returned 12. Truncating a final sector returned 11. Each case includes the ISO hash and guest mailbox.","",
        "The host lease test exercises the materialized transaction code and real selector/topology with a bounded store test double. A delayed incoming node, an exhausted slot reservation, a mismatched generation or edge mask, an obsolete epoch and a repeated revision all preserved the previous cut. The explicit generation/mask invariant trap signals diagnostic 22. Natural guest RAM refusals and CRC failures retain the previous cut while the planner continues. The two-frame slot retirement source audit is in lifetime.md.",""])
    paced=[]
    for speed in (20,40):
        run=root.parent/"finalist/runs"/f"rich-pace-{speed}"/"derived/stream.json"
        if run.is_file():
            obs=read(run)
            t=obs["admissionToGroupReadyGuestMs"]["p95"]/1000
            paced.append(f"| rich-pace-{speed} | {obs['completeGroups']} | {t:.3f} | {speed*t:.1f} |")
    if paced:
        out.extend(["## Measured horizon for a future paced prediction test","",
            "| Run | Committed groups | Admission to all ready P95, s | Distance at nominal speed, m |",
            "|---|---:|---:|---:|",*paced,"",
            "The table gives the horizon a later trial could use after admission on these two routes. Desired recognition, waiting for admission, cancelled groups and pivoting the camera need separate allowances. The finished selection retains the original predictor. A speed-dependent lookahead at the tabulated horizon remains an untested alternative.",""])
    return "\n".join(out)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("runtime",type=Path)
    a=p.parse_args();(a.runtime/"findings.md").write_text(report(a.runtime),encoding="utf-8")

