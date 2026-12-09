"""Human-readable work, cadence, motion and stability ledgers from delivered data."""
from reduce3 import *
def build(out):
    z=read(out/'metrics.json.gz');cases=z['cases'];main=z['roll']
    def fetch(arm,rt,**kw):return cases[spool(arm,variant(arm,rt,**kw))]
    def metric(m,k,i=1):return m[k][i] if k in m and m[k] else 0
    def sums(m,keys):return [int(metric(m,k))for k in keys.split()]
    def peaks(m,keys):return [int(metric(m,k,6))for k in keys.split()]
    facts=[];work=[];proc=[];io=[];numeric=[];motion=[];gates=[];emergency=[];stall=[];scale=[]
    for arm in ARMS:
        data=main[arm]['history'];m=data['metrics']
        facts.append([arm,pct(data['quality']),*sums(m,'scheduled worked exception consecutive first end0 end1 cancelEnd addedOff retiredOff flip')])
        proc.append([arm,*sums(m,'newGrid surfaces edgeOnly inherited newWrites oldWrites edgeWrites parentWrites boundBytes surfaceBytes packBytes')])
        for k in ('blendVertices','surfaceBytes','packBytes','triangles'):
            for tag in ('','On','Off','Actual','Idle','Pairs'):
                x=m[k+tag]
                if x:work.append([arm,k,tag or 'All',x[0],*[f'{v:.2f}' for v in x[2:7]]])
        numeric.append([arm,*sums(m,'sourceReads phaseReads origin residual boundSamples cellTests planeTests records'),
            int(metric(m,'residual')*(5 if arm[0]=='F' else 0))])
        for scope in ('history','core'):
            m=main[arm][scope]['metrics']
            io.append([arm,scope,*sums(m,'requests reads bytes completed evicted reloaded cancelled refused waste pairs'),
                *peaks(m,'queued pins held oldestTicks maxWaitTicks')])
            for k in ('close','middle','far','hidden'):
                motion.append([arm,scope,k,int(m[k+'N'][1]),f"{m[k+'Sum'][1]/max(1,m[k+'N'][1]):.6f}",
                   f"{m[k+'Max'][4]:.5f}",f"{m[k+'Max'][6]:.5f}",int(m[k+'Over'][1])])
        for rt in P['suite']+P['extra']:
            item=fetch(arm,rt);s=item['summary'];m=item['metrics']
            gates.append([arm,rt,number(s['gate']),*sums(m,'unsafe relapse collisionWait'),s['relapse']['n'],
                 str(s['relapse']['longest'] or '–'),f"{m['gap'][6]:.5f}",f"{s['globalClear']:.5f}",*peaks(m,'pendingSurface'),
                 str(s['pending']['longest'] or '–'),*sums(m,'changedDecision flip reused')])
        for rt in ('turn','arc'):
            item=fetch(arm,rt,delay=True);m=item['metrics']
            stall.append([arm,rt,int(m['stall'][0]),*sums(m,'stall'),*peaks(m,'stall bankLag reservedStreamUsed'),pct(item['summary']['quality'])])
        for rt in ('turn','walk','edge','arc','descent'):
            item=fetch(arm,rt,cap=3000);m=item['metrics'];s=item['summary']
            emergency.append([arm,rt,int(m['discarded'][1]/3000),int(96*m['discarded'][1]),*peaks(m,'triangles overflowExtra'),
                pct(s['quality']),number(s['gate']),*sums(m,'unsafe relapse')])
        for rt,kw in matrix3():
            if rt!='scale' and not(rt=='turn' and 'r' in kw):continue
            item=fetch(arm,rt,**kw);m=item['metrics']
            scale.append([arm,rt,kw['r'],kw['size'],pct(item['summary']['quality']),item['memory']['full'],
                *peaks(m,'nodeTests triangles patches'),*sums(m,'reads bytes changedDecision')])
    lines=['# Observed work and safety','',
        'History comprises the six exact historical runs, 10,328 ticks per arm. Core adds all 13 other trajectories at the primary radius, 27,371 ticks per arm, with slow stress. Each sum uses a single arm. The [machine-readable ledger](metrics.json.gz) also contains per-case distributions and peak indices. All bytes refer to logical work.','',
        *tables('## Publication in historical runs','Arm Credit% Scheduled Worked OffWork Consecutive First End0 End1 CancelledEnd NewOff RetiredOff Reversals'.split(),facts),
        *tables('## Historical writes and overlaps','Arm New Updated EdgeOnly Inherited NewY OldY EdgeY ParentY BoundsB HeightB StreamB'.split(),proc),
        *tables('## Historical distribution of actual work','Arm Measure Ticks N Mean Median P95 P99 Max'.split(),work),
        'On and off use the nominal schedule. Actual and idle use height writes. Pairs are overlapping two-tick sums within a route. Edge and parent counts overlap other updates. Surface refresh totals include new grids.','',
        *tables('## Logical accesses and arithmetic','Arm Source Parent OriginOnly Residual BoundSites CellTests PlaneTests Records ToInt64'.split(),numeric),
        *tables('## I/O sums and peaks','Arm Scope Requests Reads Bytes Installed Evicted Reloaded Cancelled Refused WasteB Pairs Qmax PinsMax HeldMax AgeMax WaitMax'.split(),io),
        'Queue age and completed wait maxima use ticks of 1/3000000 s. The separate base is read once before admission. The command ledger still bills late or obsolete reads.','',
        *tables('## Surface displacement in metres','Arm Scope Band Samples Mean P95FrameMax Max Over0.25'.split(),motion),
        *tables('## Admission, clearance and stability','Arm Track Gate Locked Relapse Missing Episodes Longest MaxGap MinClear PendingMax LongestPending Changes Reversals Reused'.split(),gates),
        'Longest entries give [start, duration] in display ticks. Changes count the symmetric difference in requested IDs. A reversal requires a change in sign of the retained logical phase. Missing counts collision page failures. Gate is the first safe tick, even when a relapse follows.','',
        *tables('## Two-bank delayed completion','Arm Track Frames WaitSum WaitMax TotalLag BothBanksMax Credit%'.split(),stall),
        *tables('## Reduced-cap fault injection only','Arm Track Replacements AbandonedB SentMax ExcessMax Credit% Gate Locked Relapse'.split(),emergency),
        *tables('## Radius sweeps and world slices','Arm Track R World Credit% Reserved TestsMax SentMax PatchesMax Reads Bytes Changes'.split(),scale)]
    save(out/'WORK.md',lines)
    clip=[];adaptive=[]
    for rt in P['visual']:
        rec=read(out/'film'/(rt+'.json.gz'))
        for a,b in rec['cases'].items():
            t=b['trace'];n=len(t['hits'])
            assert n==rec['end']-rec['start']==int(rec['probe']['nb_read_frames'])
            clip.append([a,rt,rec['start'],n,pct(sum(t['credit'])/sum(t['hits'])),
                *[f'{max(t[k]):.4f}' for k in ('verticalMax','depthMax','closeMax','middleMax','farMax','hiddenMax')],
                max(t['skyMax']),max(t['skyStep']),max(t['skyResidual']),sum(t['worked'])])
    for p in sorted((out/'adaptive').glob('*.json.gz')):
        a,rt=p.name.split('.')[0].split('-');t=read(p)['trace'];n=len(t['hits'])
        base=pull(out,'B1',rt)['trace'];held=pull(out,a,rt)['trace']
        sel=[base,held,t]
        adaptive.append([a,rt,n,sum(t['override']),sum(t['distanceTests']),*[sum(b['blendVertices'][:n])for b in sel],
              *[f"{max(b['closeMax'][:n]):.4f}" for b in sel]])
    save(out/'MOTION.md',['# Full temporal probes','','For each 144 × 144 clip the first frame has no previous comparison. Vertical and depth maxima compare to the master. Close, middle, far and hidden are matched height displacements in metres. Sky is the maximum absolute silhouette error in rows. Step is the change in the first covered row. Residual removes the master step. See [the field definitions](../MODEL.md).','',
        *tables('## All displayed frames','Arm Route Start N Credit% Vertical Depth Close Mid Far Hidden Sky Step Residual Worked'.split(),clip),
        *tables('## Global adaptive refresh on near activity at 48 × 48','Arm Route N Extra Tests M1writes M2writes AdaptiveWrites M1close M2close AdaptiveClose'.split(),adaptive)])
if __name__=='__main__':build(Path(sys.argv[1]))
