"""Generate the Stage 3 report from verified run receipts, measured frames and independent targets."""
import argparse,csv,gzip,json
from pathlib import Path
from measure import clocks

def main(w,z):
    j=lambda p:json.loads(p.read_bytes())
    def gz(p):
        with gzip.open(p,'rt') as h:return list(csv.DictReader(h))
    arms={'Q2':'Q2','S1c':'S1','S2b':'S2','S3b':'S3'}
    lines=[]
    def add(s):lines.extend((s,''))
    def table(headers,rows):
        lines.append('| '+' | '.join(headers)+' |');lines.append('|'+'|'.join('---' for h in headers)+'|')
        for r in rows:lines.append('| '+' | '.join(map(str,r))+' |')
        lines.append('')
    mb=lambda v:v/1048576
    ram=lambda v:j(w/'ram'/v/'ledger/high-water.json')
    demand=lambda v,speed:j(w/'deadlines'/v/str(speed)/'deadlines.json')
    full=j(w/'clocks/S3b-full.json');who,worst=max(full.items(),key=lambda kv:kv[1]['workClock']['max'])
    rr=ram('S3b');charged=rr['peak']['charged'];allow=rr['anonymous']['extraAllowanceBytes']
    quality={v:{r['frame']:r for r in j(w/'scene'/v/'seven.json')} for v in arms}
    d20,d40=[demand('S3b',s) for s in (20,40)]
    verdict='FAIL' if charged>8388608 else ('PASS, measured envelope' if charged+allow<=8388608 else 'PASS measured; conservative envelope exceeds target')
    add('# Stage 3 · Skalna Dolina DVD terrain')
    add('The planner fix works. The 96-slot candidate converged at the original optical stop and resumed refinement on movement. Four central cameras passed the 0.10 m near-depth threshold in the rich measurement. The separate GS capture also passed the held central view. Both reversals failed in both runs. The release includes the experimental 1 km free-flight disc and its embedded ELF.')
    table(['Gate','S3 result','Evidence'],[
      ['A · oscillation','PASS','One surface and an empty queue for the final 120 held frames, then three publications on restart. Q2 changed surface 119 times.'],
      ['B · timely progress','FAIL',f'{d20["within30"]}/{d20["held30"]} persistent budgeted spatial needs at 20 m/s and {d40["within30"]}/{d40["held30"]} at 40 m/s were served by 30 frames. Target 95%.'],
      ['C · image','FAIL','4/7 matched views passed on the rich run, 5/7 on the separate GS capture. Each reversal missed 1,359 native near-ground pixels in both runs.'],
      ['D · resources',verdict,f'{mb(charged):.3f} MiB attributed, {mb(charged+allow):.3f} MiB including the full anonymous ELF allowance.'],
      ['E · work time','FAIL',f'{worst["workClock"]["max"]:.3f} ms at {who} f{worst["workMaxFrame"]}, against 10 ms after start.'],
      ['F · radius','PASS on the host','Shared decision, admission and publication code converged on the 8192 m fixture at 4000 and 4096 m, with both altitudes and both availability models.']])
    add('## The original two-frame loop')
    add('The unmodified Stage 2 ELF reproduced 90 splits and 90 merges of parent 47 over the original 180-frame paced-40 stop. The rich replay preserved the full preceding approach and held through f1919. The canonical key hashes sorted node ID, stitch mask, immutable source CRC and source version. A separate key covers pending node/mask/parent and a named beneficiary. Lease generation, allocation age, epoch and the last-change word are excluded from surface identity. Publication still validates mask, generation and cut revision.')
    table(['Frame','Start leaves / visible triangles','Returned branch','Published result'],[[1319,'52 / 6592','Select split 193','Balancing prerequisite splits 47 (55 leaves)'],[1320,'55 / 8096','15 splits fail memoryFits, then fundedMerge selects 47 for blocked 193','Merge 47 (52 leaves)'],[1321,'52 / 6592','Select split 193','Split prerequisite 47 again'],[1322,'55 / 8096','15 splits fail memoryFits, same funded merge','Merge 47 again']])
    add('At 52 leaves the old bags <= 52 precondition allows the candidate. At 55 it denies all next splits although visible triangles remain below 15,000. The donor test allowed a quartet to be merged without proving that the proposed beneficiary could then be completed. Splitting 47 required 189:5, 190:4, 191:9, 192:8, 193:0, 195:8. Its reversal used 47:0, 193:1, 195:9. DVD reads and new builds were zero in the fixed-camera cycle because both surfaces were already cached. The trace identifies the fundedMerge return branch. The historical rendering spike has a separate cause. [Actual branch, lease and mask witness](stability/Q2/witness.json) · [Restart checkpoint](stability/checkpoint.txt)')
    add('## Admission, funding and stability')
    add('S1 projects exact strip records, rounded physical extents and actual quartet/neighbor masks through every balancing prerequisite. It checks post-split recovery capacity. Current leaves, coarse fallback, renderer-protected spans, an in-flight group and cache hits are retained as a union. Matching hits are pinned before misses are reserved. New variants must fit while the old surface is live. Publication is atomic after the leases and fresh visible cost validate. The inherited two-successful-outer-endFrame fence is backed by the renderer completion contract. Submitting the successor completes the previous VIF job. The nonpipelined path drains at frame end.')
    add('A funding merge now names a beneficiary and simulates both the donor and its complete refinement chain. S2 preserves a high-value near need through resource acquisition. Ranking uses 3D eye-to-terrain AABB distance and projected error. S3 changes only the descriptor cap from 64 to 96. All variants retain the G0 R16 sources, 3 MiB arena and nominal 15,000 visible triangles.')
    rows=[]
    for v,n in arms.items():
        h=j((w/'baseline-witness' if v=='Q2' else w/'check'/v)/'hold.json')
        host=j(w/'host'/v/'host.json');span=[x['resumePublications'] for x in host.values()]
        queue='0 / 120' if v=='Q2' else ', '.join(f'{size} / {count}' for size,count in j(w/'reason'/v/'diagnostic.json')['terminalHold']['queueSizes'].items())
        rows.append([n,h['distinctHold'],h['final120'],h['changesFinal120'],h['resumedChanges'],queue,f'{min(span)}–{max(span)}'])
    table(['Arm','Distinct surfaces in hold','Final 120 surfaces','Changes in final 120','DVD restart','Final queue size / frames','H restart range'],rows)
    add('Six host fixtures restore the actual camera, leases and cut and exercise nearby positions, rotation, delayed data, a permanent fault and changed render protection. A separate actual-store regression covers cancellation, stale generation and mask, stale cut revision, cache reuse, inability to hold a full group, atomic publication and protected extents. Rich optical cuts are checked independently for complete unique coverage, 2:1, edge masks and submitted strip record cost. [Hold and restart plot](stability/hold-and-restart.png) · [Fault and coverage tests](scaling/checks.json)')
    add('S1a stopped cycling but never changed its cut on restart. The next host pilot found a different prerequisite cycle and was rejected before optical qualification. Complete S1c closure converged and resumed. The first S2/S3 pilots left three/one queued leases throughout the terminal hold. Preparation already consumed 328,981–342,226 / 744,370–759,848 ticks before any decode atom could run, above the 126,812-tick slice. Moving admission and beneficiary financing to selection restored the geometry slice. S2b and S3b are the corrected optical variants. Their selection cost remains included in the primary clocks.')
    add('### A specific descriptor-only refusal')
    ex=j(w/'reason/S2b/diagnostic.json')['physicalNearExamples'];r=next(r for r in ex if r['target']==34 and r['frame']==420)
    add(f'On S2 at f420, parent 34 was {r["eyeToAABB"]:.3f} m away with {r["projectedPx"]:.3f} px projected error. Quartet 137:4, 138:6, 139:8, 140:10 and neighbor revisions 134:4, 136:0 changed visible cost from {r["beforeTriangles"]:,} to {r["afterTriangles"]:,} triangles. All {r["occupied"]} slots were occupied and {r["reclaimable"]} reclaimable. The unique transition required {r["peakSlots"]} slots. Incoming rounded geometry needed {r["incomingBytes"]:,} bytes and protected geometry {r["protectedBytes"]:,}. The largest current free span was {r["largestFreeBytes"]:,} bytes. Only the descriptor refusal bit was set. In a separate identical restored H checkpoint, target 196 returned a descriptor refusal at 64. At 96 the chain became admissible, beginning with parent 70. [Optical evidence](reasons/S2b/diagnostic.json) · [64-slot checkpoint needs](host/S2b/case-0.csv.needs) · [96-slot checkpoint needs](host/S3b/case-0.csv.needs)')
    add('Across the full approach, hold and restart, S3 recorded five served funded goals, one invalidation, one supersession and one open reservation at the capture boundary. S2 recorded 13 served, two invalidated, two superseded and one right-censored. Both ended the terminal 120-frame hold with an empty queue. The deadline denominator also includes goals that never obtained a lease.')
    add('S3 also reached a descriptor boundary after its stable hold. On restart at f1920, target 188 was 45.728 m away at 14.991 px error. The next prerequisite split of parent 10 needed variants 41:0, 42:0, 43:0, 44:0, 38:0, 49:0, 40:0 and 50:0. It left visible cost at 12,680 triangles, with 155,648 incoming bytes, 1,938,432 retained bytes and a 782,336-byte largest span. The required peak was 97 slots with 96 occupied and seven reclaimable. S3 still published three alternative changes during the restart. The 96-slot cost already exceeds the real 8 MiB target. [Full sampled assessments](reasons/S3b/refusals.json.gz)')
    add('## Near detail, missing ground and popping')
    gsDepth={r['frame']:r for r in j(w/'scene/S3b-GS/seven.json')}
    qual=[]
    for f in (1088,1092,1096,1104,1696,1188,1980):
        r=quality['S3b'][f];qual.append([f,*[f'{quality[v][f]["nearP95"]:.6f}' for v in arms],f'{gsDepth[f]["nearP95"]:.6f}',gsDepth[f]["nearMissing"],r['nearShared'],r['nearMissing'],r['nativeOnlyInsideNative2px'],r['nativeOnlyBeyondBothEdges2px'],r['experimentalOnly'],r['triangles']])
    table(['Frame','Q2 P95 m','S1 P95 m','S2 P95 m','S3 P95 m','GS cut P95 m','GS near missing','S3 near shared','Near missing','Inside native 2 px','Beyond both edges 2 px','Extra ground','S3 surface tris'],qual)
    add('The five central poses and both legacy reversals are the historical matched cameras. Each stream ran from f0. P95 measures the absolute depth difference over jointly hit pixels in the native 0–32 m horizontal band. The actual submitted draws and sky-depth-tested reconstructions use C0, 448 × 448 and the original 60° FOV. The 450 m sky dome writes depth in both arms. Q-match, triangle orientation 10–01, native light and materials and the triangular player were preserved. At each reversal, 795 missing pixels are inside the eroded native ground and 483 are clear of both two-pixel boundaries. These interior discrepancies invalidate coverage independently of shared P95. The additional 8,164 ground pixels per reversal fall beyond 256 m. Four central passes retained their complete native near surface. The fifth central view had no missing pixels and still failed depth. The retained Stage 2 immediate-data oracle reached 0.000629 m with 9,576 triangles on the matched reversal. The rich S3 guest submitted 28,200 and 26,200 triangles there. Total geometry alone does not ensure the right foreground allocation.')
    gs=j(w/'film/S3b/coverage/scene-horizon.json');matches=[]
    for arm,vals in gs.items():
        shots=j(w/'film/S3b/pictures'/(arm+'.json'));route='legacy' if arm.endswith('legacy') else 'central'
        dr={r['frame']:r for r in j(w/'quality/S3b'/route/'guest-depth.json')['samples']}
        for shot,m in zip(shots,vals):
            if shot['frame'] in quality['S3b']:
                h=dr[shot['frame']];matches.append((shot['draw']==h['drawn'],shot['cut']==h['cut']))
    add(f'The separate software-GS readback records RGB, pose, actual draw masks and source records. {sum(x[0] for x in matches)}/{len(matches)} draw sets and {sum(x[1] for x in matches)}/{len(matches)} whole cuts matched the rich histories exactly. The GS-cut columns independently reconstruct native-relative near depth using the captured submitted surfaces. At f1696 the rich run measured 0.531 m and the different cut published during GS capture was under 0.001 m. Both reversal failures reproduced. RGB coverage is compared to that same cut. GS synchronization is excluded from primary timing. [Seven camera panels and bands](quality/S3b/seven.json) · [GS readback and sky comparison](quality/GS/scene-horizon.json)')
    pop=j(w/'popping/S3b/popping.json');pp=pop['largest']
    add(f'Among {len(pop["pairs"])} consecutive equal-camera split publications, the largest change was f{pp["before"]} → f{pp["after"]}. Of {pp["sharedPixels"]:,} joint terrain pixels, {pp["changedOver10cm"]:,} shifted more than 0.10 m. These are terrain-only distances from an actual publication. Edge matching preserves boundaries while the patch interior changes. [Before and after](quality/popping/largest-pop.png)')
    add('## H, ready EE, and real ISO')
    control=[]
    for v in arms:
        ec=j(w/'extra'/v/'controls.json')
        for k,r in ec.items():
            first=r['firstPublicationCounters'] or {}
            control.append([arms[v],k,r['frames'],r['start']['q_ready'],r['start']['q_liveBytes'],r['firstPublication'] if r['firstPublication'] is not None else '—',first.get('q_realReads','—'),first.get('q_geometryDone','—'),len(r.get('crcFailures',[])),r.get('failedOpticalCompletions',0)])
    table(['Arm','EE input','Frames','Ready at f0','Live bytes f0','First published f','Reads on publication','Geometry done on publication','Injected CRC failures','Failed read completions'],control)
    add('All four ready-data controls published in f0 with 21 resident ready variants and 457,728 live geometry bytes. No cold arm published within eight frames. H replaces I/O and expansion with a bounded immediate store and a renderer-fence clock. R uses the actual EE binary and pre-expands every first-quadrant-split group before the first measured frame. Its full EE reservation includes the 3,145,728-byte arena, both 65,536-byte page buffers, the 109,200-byte catalogue allocation and all compiled descriptors. R prepays residency and boot time. D opens and reads the real authored ISO through libcdvd. Each matched ready/cold pair uses one ELF. Q2 and S1 have a separate bootstrap-only observation build for that comparison. Boot, per-frame allocations and post-start I/O are separate. A three-frame synthetic read age, every seventh read error and one CRC failure on node 5 exercised recovery. After the f0 CRC failure, S2 made node 5 ready at f61 and published it at f72. S3 did so at f58 and f69. Its first draw remained unobserved before the end of those 720-frame runs.')
    add('## Delivery deadlines')
    demands=[]
    for v in arms:
        for speed in (20,40):
            d=demand(v,speed)
            demands.append([arms[v],speed,d['episodes'],d['held30'],d['within30'],f'{100*d["fraction"]:.1f}%',d['heldUnfulfilled'],d['exactWithin30Held'],d['short'],d['shortRightCensored'],f'{d["successfulMsP95"]:.1f}'])
    table(['Arm','m/s','All episodes','Held ≥30','In ≤30','Within deadline','Held unfilled','Exact within 30','Short','Short censored','Success-only P95 ms'],demands)
    add('The independent balanced Stage 2 target is solved on every paced frame with real strip costs and transition limits. The same attainable target series is used in each arm, including at 96 slots. An episode begins when a spatial node and mask enter that target, before guest admission. A retry or new handle preserves age. A drawn equivalent or more detailed descendant counts as structurally sufficient. Same-level edge sampling must meet the requested mask. This optimistic spatial measure and exact node:mask matches are separate from pixel depth and coverage. Held unfilled needs stay in the denominator. Episodes distinguish first service, mask changes, view/budget exits and observation-end censoring. Guest milliseconds use recorded inter-frame periods. At 60 Hz 30 frames would be about 0.5 s, and paced overruns can extend that interval. [20 m/s episodes](deadlines/S3b/20/episodes.csv.gz) · [40 m/s episodes](deadlines/S3b/40/episodes.csv.gz)')
    for speed in (20,40):
        d=demand('S3b',speed)
        states=', '.join(f'{v} {k}' for k,v in d['states'].items())
        exits=', '.join(f'{v} {k}' for k,v in d['exit'].items())
        add(f'At {speed} m/s the S3 service outcomes were {states}. Across all episodes, interval endings were {exits}. Per-node optical starts, readiness, publication, first draw and complete-group timing are in the rich pilot derived directory.')
    stages=[]
    for speed in (20,40):
        d=j(w/'runs/S3b'/f'rich-pace{speed}'/'derived/stream.json')
        fmt=lambda x:f'{x["frames"]["p95"]:.1f} f / {x["guestMs"]["p95"]:.1f} ms' if x['frames']['n'] else '—'
        stages.append([speed,d['completeOrCensoredDesires'],d['revokedUnmatched'],d['openUnmatched'],d['completeGroups'],*[fmt(d['admissionIntervals'][k]) for k in ('requestToread','readToready','readyTopublish','publishTosubmit')],f'{d["admissionToGroupReadyFrames"]["p95"]:.1f} f / {d["admissionToGroupReadyGuestMs"]["p95"]:.1f} ms'])
    table(['S3 m/s','Ideal episodes','Revoked unmatched','Open unmatched','Complete groups','Admit to read P95','Read to ready P95','Ready to publish P95','Publish to draw P95','Admit to whole-group ready P95'],stages)
    add('## Frame time and attribution')
    add('Twelve fresh boots ran serially on the same PCSX2 profile, rich events off and no GS readback or cache observer. All 63,000 frames are retained. The conversion is 294,912 COP0 ticks/ms. Work is full loop through endFrame for unpaced replay, and full loop minus the recorded present stall for paced replay. Other synchronizations are included. endFrame contains CPU/queue and synchronization work. Source package counts describe input batches before clipping.')
    timing=[]
    for route in ('legacy','central','pace20','pace40'):
        for i in range(1,4):
            k=f'{route}-{i}';r=full[k];c=r['workClock'];ms=' / '.join(f'{c[key]:.2f}' for key in ('p50','p95','p99','p999','max'))
            timing.append([k,r['rows'],ms,r['workMaxFrame'],r['workOver10'],max((n for _,n in r['workOver10Runs']),default=0),f'{r["clock"]["clock_loop"]["max"]:.2f}',f'{r["clock"]["clock_period"]["max"]:.2f}',f'{r["clock"]["clock_stall"]["max"]:.2f}',f'{r["startup"]["workMs"]:.2f}',f'{r["finalDrainMs"]:.3f}'])
    table(['Cold boot','Frames','Work P50 / P95 / P99 / P99.9 / max ms','Max f','Over 10','Longest run','Loop max','Period max','Stall max','f0 loop','Drain ms'],timing)
    add('The [distribution table](clocks/distributions.csv) includes full loop, period, stall, selection, preparation, decode, submit and endFrame percentiles for each boot. The [overrun table](clocks/overruns.csv.gz) enumerates every post-start breach of the work target. Boot and drain, interval peaks and per-frame overruns can be recalculated from the adjacent raw CSVs. The nominal 15,000-triangle cap applies during admission. Turning into an already-published surface can temporarily exceed it.')
    surface=max(r['peakSurface'] for r in full.values());prep=max(r['clock']['q_prepare']['max'] for r in full.values())
    add(f'The primary campaign peaked at {surface:,} source triangles. The separate rich reversal at f1188 reached 28,200. Maximum preparation was {prep:.3f} ms against the approximately 0.5 ms slice.')
    trows=[]
    for name in ('legacy-1','central-1','pace20-1','pace40-1'):
        r=full[name];fs=sorted({r['workMaxFrame']}|({1188,1980} if name.startswith('legacy') else {1080} if name=='pace40-1' else set()))
        for f in fs:
            h=r['hotWindows'][str(f)]
            trows.append([name,f,*[f'{h[k]:.3f}' for k in ('clock_loop','clock_period','clock_stall','q_select','q_prepare','q_submit','clock_end')],h['clock_stride1'],h['q_records'],h['clock_stride2']])
    table(['Run','Frame','Loop','Period','Stall','Select','Prepare','Submit','endFrame','Tris','Records','Source packages'],trows)
    for v in ('S1c','S2b'):
        dirs=[p for p in (w/'clean'/v).iterdir() if (p/'guest/frames.csv.gz').exists()]
        assert len(dirs)==3
        out=w/'clocks/clean';out.mkdir(parents=True,exist_ok=True)
        (out/(v+'.json')).write_text(json.dumps({p.name:clocks(p) for p in dirs},indent=2))
    basis=[]
    for v,n in arms.items():
        paths=([z/'runtime/final-cold/legacy-1',z/'runtime/final-cold/pace-20-1',w/'q2/q2-pace40'] if v=='Q2' else [w/('cold' if v=='S3b' else 'clean')/v/(r+'-1') for r in ('legacy','pace20','pace40')])
        vals=[]
        for i,p in enumerate(paths):
            rs=gz(p/'guest/frames.csv.gz')[:2010 if i==0 else 1500]
            vals.append(max((int(r['clock_loop'])-(int(r['clock_stall']) if i else 0))/294912 for r in rs[1:]))
        basis.append([n,*[f'{x:.3f}' for x in vals]])
    table(['Matched-window maximum ms','Legacy first 2010','Paced 20','Paced 40'],basis)
    add('For this table Q2 and S3 use the first 2010 frames of a full cold legacy boot. S1 and S2 use the 2010-frame isolated pilot. The dedicated S3 pilot receipts are included separately.')
    c=j(w/'ram/S3b/cache-window.json');er=[]
    for side,frames in [('dynamic',(1188,1189,1980,1981)),('calibratedFixed',(0,1,2,119))]:
        for f in frames:
            row=next(r for r in c[side] if r['frame']==f);er.append([side,f,row['drawHash'],row['effectiveTris'],row['records'],row['packages'],row['terrainBBoxMisses'],row['bakedBuilds'],row['kicks'],f'{row["clockLoop"]/294912:.3f}'])
    table(['Cache observer','Frame','Draw hash','Tris','Records','Source packets','BBox misses','Baked builds','VU kicks','Observer loop ms'],er)
    h=worst['hotWindows'][str(worst['workMaxFrame'])]
    add(f'At the campaign maximum, selection took {h["q_select"]:.3f} ms, preparation {h["q_prepare"]:.3f} ms and endFrame {h["clock_end"]:.3f} ms. Candidate walking and speculative lease/closure checks are separate from BBox/Baked cold starts. The 120-frame fixed-cut control holds draw hash, records and packages constant. Observer clocks and dynamic cache rows come from separate boots. [All clock distributions and overrun ranges](clocks/S3b-full.json) · [Cache windows](ram/S3b/cache-window.json)')
    add('## Memory and the six-cycle run')
    money=[]
    for v in ('S2b','S3b'):
        r=ram(v);pk=r['peak'];b=pk['charged'];ax=r['anonymous']['extraAllowanceBytes']
        money.append([arms[v],r['samples'],pk['frame'],b,f'{mb(b):.3f}',ax,f'{mb(b+ax):.3f}',r['minEE'],r['minGS'],r['slotHigh'],r['arenaHigh'],r['maxNestedStack']])
    table(['Arm','Paired anchors','Peak f','Full bytes','MiB','Anonymous allowance B','MiB with allowance','Min free EE B','Min free GS B','Peak slots','Peak live arena B','Nested stack B'],money)
    led=j(w/'ram/S3b/ledger/paired.json')['long-strip'];ls=led['peak']['ledger']
    add(f'The long terrain and zero-terrain arms ran the same sparse-observer ELF through entry, six cycles and 600 held frames. The complete arena and catalogue are charged. Linked terrain symbols cover one FP32 collision grid, descriptor store, DVD page storage, R16 edge and strip templates, scheduler state and enclosing terrain code. At the heap/static maximum the static total was {led["totalStatic"]:,} bytes and matched heap delta was {ls["deltaHeap"]:,} bytes, including renderer cache delta {ls["cacheDelta"]:,} bytes. Slot/arena maxima update on allocation and release. Stack high water is the largest render-entry-to-placement SP difference observed. General heap and renderer caches are sampled at the original sparse anchors and reversal windows. Between-anchor general-heap peaks are outside this measurement. The anonymous allowance separately charges uncovered allocated sections and section gaps. [Matched RAM ledger](ram/S3b/ledger/paired.json) · [High waters](ram/S3b/ledger/high-water.json)')
    table(['Cycle end / hold f','Charged terrain B','Free EE B','Free GS B','Live slots','Live geometry B','Baked cache B','BBox cache B'],[[x['frame'],x['charged'],x['freeEE'],x['freeGS'],x['slots'],x['streamLive'],x['baked'],x['bbox']] for x in rr['cycleEnds']])
    inv=j(w/'game/S3b/guest/iop-modules.json');add(f'The ordinary-game inventory found {inv["module_count"]} loaded IOP modules with {inv["section_totals"]["sections"]:,} bytes of module text, data and BSS. This measures loaded sections. Free IOP heap is outside the inventory. GS availability is shown separately above. [IOP inventory](game/iop-modules.json)')
    add('## Bounded 8192 m world')
    add('One macro root covers the world at start. Arithmetic BFS children and a bounded 128-entry metadata adapter supply conservative 3D bounds and generated rough/smooth errors. A local owner lookup descends the hierarchy and the sparse edge adapter advances by neighboring leaf extents. Selection, admission, stitch evaluation and publication use the shared production implementation. Stable request revisions come from node identity and the fixed source version. A separate 256² host-only owner grid checks every publication for complete single coverage, 2:1 and edge masks. It is inaccessible to the scheduler. No 8 km dense heightmap or developed mesh is allocated. Real R16 records and package costs price each variant.')
    ss=[]
    for k in ('S2','S3'):
        rs=j(w/'scale'/('final-'+k)/'scaling.json')
        for r in rs:
            if r['world']!=8192:continue
            m=r['max'];ss.append([k,r['radius'],r['AGL'],r['latencyFrames'],r['holdMinTileMetres'],r['finalHoldSignatures'],r['restartPublications'],r['fundedReached'],r['fundedCancelled'],m['visits'],m['metaMiss'],m['neighborTests'],m['hashProbes'],m['live'],m['slots']])
    table(['Arm','Radius m','AGL m','Delay f','Smallest held tile m','Hold signatures','Restart pubs','Funded served','Cancelled','Peak visits','Metadata misses','Neighbor tests','Hash probes','Live bytes','Slots'],ss)
    add('Each 1280-frame route crosses a 1 km boundary and the corner of four tiles, turns 180°, holds for 600 frames, then moves. The 1 km control runs use the same code. The verifier checked parent bounds and monotone synthetic errors across 87,380 edges, and reached ID 87,380 by eight real splits. Ground points immediately inside and outside each 4 km cutoff were tested at both heights. The two large radii had the same final priority decisions on this route. At 500 m AGL the smallest held patch was 256 m in both slot configurations. At 30 m AGL it was 128 m with 64 slots and 64 m with 96. Per-patch 3D distances and projected errors are in the .cut snapshots. A 64-root control required 68 simultaneous descriptors for the first refinement. There was no directly admissible split left at the end of the stationary runs. The large hash-probe and neighbor-test counts remain a CPU concern. These host counters and model errors measure architecture and demand.')
    add('At the 4096 m, immediate-data hold, low-flight leaf 15019 had mask 1, width 64 m, eye distance 29.174 m and 25.534 px projected error. At 500 m AGL the nearest leaf 234 had mask 0, width 512 m, distance 493.628 m and error 12.073 px. Adjacent leaf 1109 was 256 m wide at 503.379 m distance and 5.919 px. The high-altitude camera had no dense patch forced under its horizontal projection.')
    eq=j(w/'scale/equivalent.json')['identical'];changes=sum(r['liveByteDifferences'] for r in eq.values())
    add(f'A separate adapter control compared full-cell and segmented edge enumeration before the service-slice change. All {sum(r["identicalSurfaceFrames"] for r in eq.values()):,} frames had identical published signatures, submitted triangles, occupancy and publication decisions. Cache geometry bytes differed on {changes:,} frames. [Matched enumeration control](scaling/equivalent.json)')
    m=j(w/'scale/final-S3/scaling.json')[-1];b=m['bytes']
    add(f'The 96-slot host fixture records {b["store"]:,} bytes for the store, {b["metadataCache"]:,} for bounded metadata, {b["layout"]:,} for topology, {b["outstandingState"]:,} for outstanding/cooldown tables, {b["group"]} for its group, and 3,145,728 bytes nominal geometry. Its independent grid uses {m["controlVerifierGridBytes"]:,} bytes. Those are host layout sizes. [Low 4,096 m cut](scaling/S3/8192-4096-30-0.png) · [High cut](scaling/S3/8192-4096-500-0.png)')
    add('The bounded per-node host tables have 4,096 entries and fail explicitly at exhaustion. A longer traversal that accumulates more state needs an eviction policy. The production QDV2 adapter still validates 1,365 nodes and depth five. A full regular 8192² m world would have 87,381 nodes, a 6,990,512-byte catalogue and 67,141,636 bytes of dense FP32 collision. A playable large world needs paged metadata with bounded residency, macro geometry with conservative verified masked error, local collision tiles, and a separately tested long-distance sky/depth configuration. Physical optical behavior remains unmeasured.')
    fl=j(w/'game/S3b/guest/controls/flight.json')
    add('## Playable build and next experiment')
    add(f'The ordinary s2final free-flight ISO and its embedded ELF were hash-verified. A second authoring pass produced identical ISO bytes. The pad probe verified ordinary movement, turn, climb, descent and R2 boost. Heading changed {fl["headingChangeDeg"]:.1f}°, with {fl["readCount"]} DVD reads, {fl["submits"]} submissions and {fl["CRC"]} CRC failures. The 20/40 m/s calibration uses movement per second of game time. [Playable disc and controls](game/README.md) · [Controller actions](game/flight.json)')
    add('**Conclusion.** The planner fix works, but full physical placement and prerequisite-closure analysis during candidate selection is too expensive on the EE. The next experiment is to cache and incrementally invalidate exact feasibility results across unchanged topology, lease and view-cost revisions, then repeat the same cold routes and seven-camera evidence. Reuse bounded scratch, retain the final checks at publication and measure the result at both descriptor counts with the same 3 MiB arena.')
    (w/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','stage2'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();main(a.work,a.stage2)
