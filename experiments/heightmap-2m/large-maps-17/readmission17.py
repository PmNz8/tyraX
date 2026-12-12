"""Follow the optical return chains through eviction, issue, install and reuse.

The original long flight logger only writes some plans. Report whether a
demand and a post-limit node were actually recorded while the generation
was live. Do not extrapolate those observations into the intervening updates.
"""
from bisect import bisect_left
from collections import defaultdict
from matrix17 import RESULTS, plan, read_json, save, medium
from visual17 import q, replay
from stability17 import selected
from lab16 import read, NONE
from metrics7 import bank
from rollup16 import series


def first(values, start, end):
    i=bisect_left(values,start)
    return values[i] if i<len(values) and values[i]<end else None


def inspect(arm,label):
    root=RESULTS/arm/label
    meta,_,log=read(root)
    optical=read_json(RESULTS/'stream13'/arm/(label+'.json'))
    turn=next(r['k'] for r in log[meta['prepare']:] if r['legs']==1)
    slots=defaultdict(list)
    wanted=defaultdict(list)
    active=defaultdict(list)
    selected_bank=defaultdict(list)
    relevant={s[0] for s in optical['reread']}
    for r in log:
        k=r['k']
        if r['done']!=NONE:
            slots[r['slot']].append(k)
        for key in r.get('want',()):
            if int(key) in relevant:
                wanted[int(key)].append(k)
        if 'active' not in r:
            continue
        keys=[bank(int(key)) for key in r['active'][:,0]]
        candidates=set(keys) & relevant
        if not candidates:
            continue
        if r['pressure']:
            sim=replay()
            q.rebuild(sim,r,None)
            mask=selected(sim.draw,r)
            kept={key for i,key in enumerate(keys) if mask & (1<<i)} & relevant
        else:
            kept=candidates
        for key in candidates:
            active[key].append(k)
        for key in kept:
            selected_bank[key].append(k)
    output=[]
    for page,eviction,issue,done,slot,generation in optical['reread']:
        assert eviction<issue<=done and log[eviction]['evicted']==page and log[issue]['start']==page
        here=log[done]
        assert [here[k] for k in ('done','slot','generation')]==[page,slot,generation]
        stop=first(slots[slot],done+1,len(log)) or len(log)
        output.append(dict(arm=arm,label=label,page=page,evicted=eviction,turn=turn,
            acrossTurn=int(eviction<turn<issue),observedDemand=first(wanted[page],eviction+1,issue+1),
            issued=issue,bytes=log[issue]['bytes'],installed=done,slot=slot,generation=generation,
            active=first(active[page],done,stop),postLimit=first(selected_bank[page],done,stop),
            endExclusive=stop,x=here['px'],z=here['pz']))
    across=[r for r in output if r['acrossTurn']]
    assert across
    stats=dict(edition='C16b' if medium(arm)=='base' else 'C17',
               allReturns=len(output),acrossTurn=len(across),
               active=sum(r['active'] is not None for r in across),
               postLimit=sum(r['postLimit'] is not None for r in across),
               demandAndPostLimit=sum(r['observedDemand'] is not None and r['postLimit'] is not None for r in across),
               bytes=sum(r['bytes'] for r in across),end=optical['terminal'])
    return output,stats


def main():
    report={}
    chains=[]
    for _,a,l in plan(('travel',)):
        entries,summary=inspect(a,l)
        report[a+'/'+l]=summary
        chains.extend(entries)
        print(a,l,summary,flush=True)
    save(RESULTS/'tables/readmission17.json',report)
    series(RESULTS/'tables/readmission17.csv',chains)


if __name__=='__main__':
    main()
