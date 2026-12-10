"""Follow actual page generations and M1 dependencies for sampled bad hits."""
from detail8 import *
from metrics7 import Counter
import quality6 as q
def target(sim,rows,k):
    r=rows[k]
    sim.media.cache={q.triple(v)for v in {x['slot']:x['done']for x in rows[:k+1] if x['done']!=NONE}.values()}
    q.rebuild(sim,r,None)
    pose=tuple(r[t] for t in 'x z eye h yaw pitch vx vz'.split())+('',)
    _,_,im=sim.obs.assess(sim.draw,pose,4096,sim.domain,sim.media.cache,48)
    data=sim.obs.last[0].copy()
    bands=np.array(q.CFG['visible']['maxStepByDistance'])
    limit=bands[np.searchsorted(bands[:,0],im['reference']),1]
    bad=im['hit']&~im['credit']
    source=bad&~im['available']
    cut=np.zeros_like(bad)
    if r['pressure']:
        full=sim.full[:sim.lib.uncut(sim.full.ctypes.data)]
        _,_,fullImage=sim.obs.assess(full,pose,4096,sim.domain,sim.media.cache,48)
        cut=bad&~source&fullImage['credit']
    lod=bad&~source&~cut&(abs(im['step'])>limit)
    phase=bad&~source&~cut&~lod&(im['step']<0)
    # The required node is the coarsest node meeting the density band.
    # For phase use the actual observed node, even when it is finer.
    for cause,mask in [('source',source),('cut',cut),('density',lod),('phase',phase)]:
        steps=abs(im['step']) if cause=='phase' else limit
        mask=mask&(steps>0)&(steps<=128)
        if not mask.any():continue
        e=np.log2(steps[mask]).astype('i8')+1
        x,z=np.clip(data[mask,4:6].astype('i8'),0,32767).T
        ids=((e<<24)|((x>>(e+2))<<12)|(z>>(e+2))).tolist()
        yield cause,Counter(ids).most_common(3)
def trace(sim,arm,name,points):
    m,_,rows=read(R/arm/name);prep=m['prepare']
    paths=loadz(R/'paths'/arm/(name+'.json.gz'))
    media=loadz(R/'events'/arm/(name+'.json.gz'))['requests']
    refusal=loadz(R/'denials'/arm/(name+'.json.gz'))
    out=[]
    for event,idx in points:
        r=rows[prep+idx];base=origin(rows[prep+event]);active=dict(r['active'].tolist())
        def link(cause,node,count):
            page=bank(node)
            candidates=[p for p in paths if p['node']==node and (p['retire'] is None or p['retire']>idx)]
            x=candidates[0] if candidates else None
            if x:
                generation=next(y for y in media if y['state']=='installed' and y['page']==page and y['installed']==x['install'])
                plan=x['plan'];end=x['built']
            else:
                generation=next((y for y in media if y['page']==page and y.get('state')=='installed'and (y.get('retired') is None or y['retired']>idx)),None)
                plan=next((s['i'] for s in rows if s['i']>=event and node in s['plan'][:,0]),None)
                end=rows[-1]['i']+1
            delays=[]
            for j in range(plan if plan is not None else end,end):
                refusalStep=refusal[str(j)].get(str(node))
                if refusalStep:delays.append([j,*refusalStep])
            timing={}
            for key in ['queueMs','submitMs','pollMs','installMs','planMs','builtMs','visibleMs','adequateMs','fullMs','creditMs']:
                src=generation if key in ['queueMs','submitMs','pollMs','installMs']else x
                t=src.get(key) if src else None
                if key=='planMs'and not x and plan is not None:
                    s=rows[plan+prep];t=origin(s)+(s['control']+s['choose'])/MS
                timing[key]=round(t-base,4) if t!=None else None
            status='outside plan'
            if node in active:
                phase=active[node]
                if r['pressure'] and cause=='cut':status='draw prefix'
                elif node not in r['plan'][:,0]:status='retiring'
                elif phase==16:status='settled node'
                elif idx==x['built']:status='new'
                else:
                    before=dict(rows[prep+idx-1]['active'].tolist()).get(node,0)
                    expected=min(16,before+(2 if node>>24<=6 else 1))
                    status='parent clamp'if phase<expected else 'transition'
            elif str(node)in refusal[str(idx)]:status=refusal[str(idx)][str(node)][0]
            return dict(event=event,step=idx,node=hex(node),page=hex(page),hits=count,cause=cause,status=status,
                generation=None if not generation else [generation['slot'],generation['generation']],
                phase=active.get(node),support=[[hex(k),active.get(k)]for k in deps(node)],
                delays=delays,counts=dict(Counter(v[1] for v in delays)),**timing)
        if name=='flight-1'and idx==375:out.append(link('pinned',0x24de345,None))
        for cause,ids in target(sim,rows,prep+idx):
            for node,n in ids:out.append(link(cause,node,n))
    return out
def main():
    sim=q.host(Path(sys.argv[1]),Path(sys.argv[2]))
    result={}
    for name,points in {'flight-1':[(40,70),(120,150),(345,375),(415,445)],'pivot':[(0,39)],
            'start':[(0,29)],'fault':[(4,34),(145,175)],'pressure':[(100,130),(215,245)],
            'holdout':[(415,616)],'speed20-1':[(0,30)],'speed40-1':[(0,30)],'speed76-1':[(0,30)],'speed120-1':[(0,30)]}.items():
        result[name]=trace(sim,'final',name,points)
    save(R/'causes.json',result)
    lines=['# Actual dependencies at representative hits','','All values are relative guest milliseconds from the external command. A negative time means the work preceded that command. The sample may be a deadline or a later local minimum. Each row follows one key and one page generation, including re-entry. Up to three high-count keys per cause are stored in [causes.json](causes.json). The pinned row follows the same key as the stage 7 turn study.']
    lines+=table('Largest sampled groups','Case Event Step Cause Hits Node Status Queue Issue Poll Install Plan Bake Seen Geom Full Credit Blocks')
    for name,paths in result.items():
        seen=set()
        for p in paths:
            ident=p['step'],p['cause']
            if ident in seen:continue
            seen.add(ident)
            row(lines,name,p['event'],p['step'],p['cause'],p['hits'] if p['hits']!=None else '?',p['node'],p['status'],*[p[k]if p[k]!=None else '–'for k in 'queueMs submitMs pollMs installMs planMs builtMs visibleMs adequateMs fullMs creditMs'.split()],', '.join(k+' '+str(v)for k,v in p['counts'].items())or '–')
    lines+=['','For phase rows the key is the displayed owner. For density, budget and unavailable samples it is the coarsest refinement meeting the distance band at the master hit. This identifies a concrete required patch, not a guarantee of sufficient vertical accuracy. A later finer descendant can replace a node before a hit is attributed to it. Missing milestones are censored. Full is the first phase 16 in this lifetime. Credit and geometric adequacy are first sampled hits, not whole-frame recovery.','',
    'Replaying the exact ordered plan against installed keys recovers every newly admitted key. Rejections are classified in execution order by page absence, the 192 live-node ceiling, per-update construction quota and absent dependency. JSON retains unresolved dependencies and parent phases. The draw prefix acts after admission. The page request log retains both the previous failed or stale transfer and its immediate retry. A tied retry uses the start of continuous demand and records retry eligibility at the preceding completion.']
    write('PATHS.md',lines)
if __name__=='__main__':main()
