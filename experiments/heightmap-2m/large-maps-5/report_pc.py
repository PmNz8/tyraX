"""Per-tick paired comparisons and per-window quality decisions."""
from pc5 import P, S4, HERE5, source, FROZEN, equal, read, WORK
from report_ee import row,table,write
from itertools import groupby
from collections import Counter
import sys
PC=HERE5/'results/pc'
C1=S4/'results'
def pct(f):return '—' if f is None else f'{100*f:.4f}'
def ratio(t,band=''):
    c,h=(band+'Credit',band+'Hits') if band else ('credit','hits')
    return sum(t[c])/sum(t[h]) if sum(t[h]) else None
def length(seq):
    return max((sum(1 for _ in g) for k,g in groupby(seq) if k),default=0)
def waits(s):
    first=next((i for i,x in enumerate(s)if not x),len(s))
    stable=next((i+1 for i in reversed(range(len(s)))if s[i]),0)
    return [first if first<len(s)else '—',stable if stable<len(s)else '—',sum(s),f'{sum(s)*1001/60:.2f}',
            sum(a==0 and b!=0 for a,b in zip(s,s[1:])),sum(s[first:]),length(s)]
def gap(seq):
    mask=[v is not None and v<.95 for v in seq]
    return [sum(mask),length(mask)]
def shortest(seq):return min((q for q in seq if q is not None),default=None)
def mark(f):return '—' if f is None else 'P' if f>=.95 else 'F'
def filename(route):return 'C1-'+route+'-disc-r4096-w32768.json.gz'
def report():
    cases=['# Full paired host trials','',
        'Each row contains two hit-weighted percentages over the full trace. Near covers ≤32 m, middle (32,192], far >192 m. Paired band scores, deadlines and continuous gap lengths are identical. Bad and Long count valid observations below 95% and the longest consecutive run. Missing observations break runs. Source readiness, motion, contact, score, position and ordered record CRC match every tick. Filenames retain the C1 driver label. The arm and source digest inside raw files identify D2.']
    table(cases,'Case N C1% D2% Near Middle Far At30 Bad Long MaxTri C1LostRecords D2LostRecords D2Writes Result'.split())
    events=['# All event windows','',
        'End excluded. Original event names and logical start ticks. Score at exactly +30 with 48². Held gives the first step relative to start that survives through the last valid observation. Bad and Long count shortfalls from +30 to end. Empty observations are omitted. Startup and later lock metrics are relative to each window. C1 and D2 match.']
    table(events,'Case Start End Event C1% D2% Held Min% Bad Long First Stable Locked Wait-ms Returns After Longest'.split())
    hist=['# Original 32 decisions','',
        'Entries show +30 percentages and P or F at the unchanged 95% cutoff. Held requires the 48² pass to persist to the end of the event. Bad and Long are counts of sub-threshold 48² ticks from +30. At 144² we evaluate the actual deadline, with clips listed separately.']
    table(hist,['Track','Start','Event','C1 48²','D2 48²','C1 144²','D2 144²','C1 held','D2 held','Bad','Long'])
    safety=['# Admission and collision','',
        'Rows show both matched runs. First is the first allowed tick. Stable is the first tick of uninterrupted admission to the end. Locked includes startup. Returns counts relocks after admission, After counts affected ticks. Worst gap and minimum clearance in metres use admitted ticks only. Player rows use actual accepted stick movement including the next-position guard. Other rows include the full scripted camera path.']
    table(safety,'Case First Stable Locked Wait-ms Returns After Longest Worst-gap Min-clear Travel-m'.split())
    checks=['# Independent visibility and seam checks','',
        'Checked counts leaf cells before masking. Clipped counts triangles tested explicitly after common-plane and radial exclusion, including rounded seam endpoints. Survivors would be false removals. Mismatch compares the final cell mask with C1. Base counts static rounded sample departures tested against every signed guard, with peak displacement rounded up to nm. Grid and edge maxima are in metres.']
    table(checks,'Case Checked Rejected Clipped Survivors Mismatch Base Peak-nm Grid Edge'.split())
    totals=Counter();longruns=[];paired={};names=set()
    def safetyrow(label,t,field='unsafe'):
        valid=[i for i,x in enumerate(t[field]) if not x]
        worst=max((t['gap'][i] for i in valid),default=0)
        clear=min((t['clear'][i]for i in valid),default=1)
        if valid:assert worst<=.25 and clear>=.1,(label,worst,clear)
        row(safety,label,*waits(t[field]),f'{worst:.7f}' if valid else '—',f'{clear:.7f}' if valid else '—',
            f"{t['distance'][-1]:.3f}" if 'distance' in t else '—')
    for f in sorted((PC/'raw').glob('*.json.gz')):
        ref=read(C1/'raw'/f.name);trial=read(f)
        assert trial['control']==ref['id'] and ref['code']==FROZEN and trial['code']==source()
        assert trial['arm']=='D2'
        for k in ('events','config','reference','contract','finalIO','causes'):assert ref[k]==trial[k],(f.name,k)
        old=ref['trace'];t=trial['trace'];equal(f.name,old,t)
        name=f.name[3:-8].replace('-r4096-w32768','')
        assert name not in names
        names.add(name)
        n=len(t['crc']);totals.update(ticks=n,events=len(trial['events']))
        assert not sum(t['abandonedRecords']) and min(t['writePasses'])==max(t['writePasses'])==1
        assert all(x<=lim for x,lim in zip(t['triangles'],t['limit']))
        row(cases,name,n,pct(ratio(old)),pct(ratio(t)),*[pct(ratio(t,k)) for k in 'nmf'],pct(t['ratio'][30]),*gap(t['ratio']),
            max(t['triangles']),3*sum(old['discarded']),sum(t['abandonedRecords']),sum(t['writePasses']),'MATCH')
        safetyrow(name,t)
        if f.name==filename(trial['route']):
            paired[trial['route']]=trial
            if trial['route'] in P['suite']+P['extra'] and trial['route'] not in ['edge','stress']:longruns.append(waits(t['unsafe']))
        fields='checked rejectedByMask clipped survived visibilityMismatch baseRound'.split()
        totals.update({k:sum(t[k])for k in fields})
        row(checks,name,*[sum(t[k])for k in fields],max(t['baseNano']),max(t['gridErr']),max(t['edgeMax']))
        for control,e in zip(ref['events'],trial['events'],strict=True):
            i,j=e['start'],e['end'];seq=t['ratio'][i+30:j]
            row(events,name,i,j,e['label'],pct(control['at30']),pct(e['at30']),e['through']if e['through']is not None else '—',
                pct(shortest(seq)),*gap(seq),*waits(t['unsafe'][i:j]))
    passes=Counter()
    for r in P['suite']:
        q=paired[r];old=read(C1/'raw'/filename(r))
        hi=read(PC/'film'/('due-'+r+'.json.gz'));base=read(C1/'film'/('due-'+r+'.json.gz'))
        for e,c in zip(q['events'],old['events'],strict=True):
            i=e['start'];idx=hi['frames'].index(i+30)
            x,y=c['at30'],e['at30'];a,b=[h['cases']['C1']['ratio'][idx] for h in (base,hi)]
            hold=lambda event:event['through'] is not None and event['through']<=30 and mark(event['at30'])=='P'
            assert x==y and a==b and hold(c)==hold(e)
            passes.update(n=1,due48=mark(y)=='P',due144=mark(b)=='P',held=hold(e))
            fmt=lambda v:pct(v)+' '+mark(v)
            row(hist,r,i,e['label'],*map(fmt,(x,y,a,b)),*['P' if hold(v) else 'F'for v in (c,e)],*gap(q['trace']['ratio'][i+30:e['end']]))
    assert passes==dict(n=32,due48=20,due144=20,held=15),passes
    assert len(names)==50 and totals['events']==205 and not totals['survived'] and not totals['visibilityMismatch']
    for k in ['crc','ratio','unsafe','triangles']:
        assert paired['relief']['trace'][k][146:]==paired['turn']['trace'][k][146:]
    print(passes,totals,len(longruns),sum(x[2] for x in longruns),sum(x[4] for x in longruns))
    for label,record in read(PC/'player.json.gz')['cases'].items():
        safetyrow('player-'+label[3:],record['trace'],'blocked')
    proof=read(PC/'proof.json.gz')['cases']
    table(checks,['Unculled cut','Frames','Paired edges','Worst seam (m)','Worst area error'])
    for k,byframe in proof.items():
        vals=byframe.values()
        row(checks,k[3:],len(vals),sum(r['pairs']for r in vals),max(r['maxY']for r in vals),max(r['areaError']for r in vals))
    film=['# Observer clips','',
          'Silent 144² observer renders at logical 60000/1001 fps. These images show reconstructed geometry, without an emulator timing claim. Scores have the same valid-hit denominator as the reference. Both resolutions are recorded separately.']
    table(film,'Case First Last Frames C1-144% D2-144% Lowest144% Bad Long Still Clip'.split())
    for f in sorted((PC/'film').glob('*.json.gz')):
        label=f.name[:-8];a=read(C1/'film'/f.name);b=read(f)
        assert a['frames']==b['frames'] and a['reference']==b['reference']
        ref=a['cases']['C1'];t=b['cases']['C1'];equal(label,ref,t)
        if label.startswith('due-'):continue
        n=len(b['frames']);assert int(b['probe']['nb_read_frames'])==n
        row(film,label,b['frames'][0],b['frames'][-1],n,pct(ratio(ref)),pct(ratio(t)),pct(shortest(t['ratio'])),*gap(t['ratio']),
            f'[PNG](pc/film/{label}.png)',f'[MP4](pc/film/{label}.mp4)')
    for name,lines in [('CASES',cases),('EVENTS',hist),('WINDOWS',events),('GROUND',safety),('VISIBILITY',checks),('CLIPS',film)]:
        write(name+'.md',lines)
if __name__=='__main__':report()
