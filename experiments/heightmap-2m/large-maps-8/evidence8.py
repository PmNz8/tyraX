"""Reconcile per-attempt movement, source exposures, rare stalls and coverage."""
from timing8 import *
from metrics7 import origin
from itertools import groupby
def evidence():
    tabledata={};delays={};verifications={}
    for arm in ['pin/final','pin/control','reference','final','check']:
        for f in sorted((R/'audit'/arm).glob('*.json')):
            name=f.stem;key=arm+'/'+name;data=load(f)
            tabledata[key]=data
            path=R/'coverage'/arm/f.name
            if path.exists():verifications[key]=load(path)
            if arm=='check':continue
            m,t,rows=read(R/arm/name);g=rows[m['prepare']:]
            severe=[r for r in g if r['finish']/MS>2 or r['interval']/MS>25.025]
            groups=[r for r in g if r['service']/MS>10]
            def sample(r):
                return dict(step=r['i'],tri=r['tri'],new=r['new'],install=r['done']!=NONE,
                    **{k:r[k]/MS for k in metrics.PHASE[:12]+['service','interval']})
            delays[key]=dict(over=len(groups),gsOver2=len(severe),gsOver2AndMiss=sum(r['service']/MS>10 for r in severe),
                noStrongGS=sum(r['finish']/MS<=2 and r['service']/MS>10 for r in g),
                lost=sum(max(0,round(r['interval']/MS/(1001/60))-1)for r in g),
                serviceWithoutFinishMisses=sum((r['service']-r['finish'])/MS>10 for r in g),
                gs=[sample(r)for r in severe],peaks=[sample(r) for r in sorted(g,key=lambda r:-r['service'])[:5]])
    save(R/'traffic.json',tabledata);save(R/'outliers.json',delays);save(R/'coverage.json',verifications)
    lines=['# DVD, contact and spatial exposure','','The totals include preparation. Per kilometre uses accepted horizontal chord length. Each speed follows an identical analytical path of 640 + 48π metres. The sub-centimetre to centimetre differences between arc and chord integrals depend on speed. Only a successful contact advances the route. An attempted command denied by the safety check remains in the total. The first and last position, all visited 128 m regions, prepared and moving counts, outcome categories, hold flags and per-km statistics are recorded in [traffic.json](traffic.json).']
    lines+=table('One row per attempt','Case N Limit Complete Requested-m Moved-m Holds Cells Unique Reads Bytes Installs Evicts Cancels PeakSlots')
    for key,r in tabledata.items():
        if 'speed'not in r:continue
        a=r['inclusive']['counts']
        row(lines,key,r['frames'],r['limit'],r['reached'],r['asked'],r['accepted'],len(r['holds']),len(r['cells']),a['uniqueInstalled'],a['commands'],a['bytes'],a['installs'],a['evictions'],a['cancellations'],r['peakSlots'])
    lines+=table('Inclusive per kilometre','Run Unique Commands Bytes Installs Evictions Cancellations')
    for key,r in tabledata.items():
        if 'speed' in r:row(lines,key,*[r['inclusive']['perKm'][k] for k in ['uniqueInstalled','commands','bytes','installs','evictions','cancellations']])
    lines+=table('Ownership and collision','Run Cuts Phases SlotPeak Installs Evicts Cancel Late Invalid Pending Max-gap-m Min-clear-m')
    for key,r in tabledata.items():
        a=r['inclusive']['counts']
        row(lines,key,r['checkedCuts'],r['phases'],r['peakSlots'],*[a[k]for k in ['installs','evictions','cancellations','stale','invalid']],r['pending'],f"{r['maxGap']:.8f}",f"{r['minClear']:.8f}")
    lines+=table('Untimed independent reconstruction','Run Frames Recorded-cuts Reconstructed-cuts Triangles Tested Clipped Survivors Unmatched Contact-m')
    for key,r in verifications.items():
        row(lines,key,r['frames'],r['explicit'],r['reconstructed'],r['triangles'],r['tests'],r['clipped'],r['survivors'],r['unmatched'],f"{r['maxContact']:.9f}")
    lines+=['','Every supplied cut is rebuilt from the canonical pages with stage 6 D2 mode 8 and checked for conservative rejection, contact, triangle count and prefix. For long unsampled intervals a host replay of the actual east/west commands, page outcomes and planner reconstructs the omitted keys. All explicitly logged plans and phases must agree at the sampled windows. The remaining inferred cuts have count, entry, triangle and contact checks. They are weaker evidence than direct native witnesses. No reconstructed row replaces native timings. The diagnostic witness and the full historical 2,120-step immutable replay are independent controls.','',
    'The admission audit follows actual planner order. It checks all required parents, occupied slots and new-node limits. A retained node may be fading and continue to occupy one of 192 positions. A blocked request or intentional safety hold differs from an accepted contact exceeding tolerance. The map cache has 51 slots. The 10-sector staging transfer never provides a resident source. Each installed page must match its canonical hash and the generation and prior slot key.']
    lines+=table('Stalls in controlled timing runs','Run Over10 Finish-above2 Over10-and-slow-finish Over10-other Lost Peak-ms Peak-finish-ms')
    for key,r in delays.items():
        peak=r['peaks'][0]
        row(lines,key,r['over'],r['gsOver2'],r['gsOver2AndMiss'],r['noStrongGS'],r['lost'],peak['service'],peak['finish'])
    lines+=['','The slow group is defined by finish above 2 ms or a presentation over one and a half refresh periods. Finish includes GS completion and releasing all borrowed streams. It does not isolate physical GS throughput. All outliers remain in reported service. See [retained samples](outliers.json).']
    write('AUDIT.md',lines)
if __name__=='__main__':evidence()
