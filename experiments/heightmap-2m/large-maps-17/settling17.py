"""Replay colour recovery after a pressure omission before changing the guest."""
import sys
import numpy as np
from stability17 import selected,evaluate,summary,describe,q,baseline,RESULTS,save,read
CANDIDATES={'brief':(1,4,0,6,2),'current':(0,0),'instant8':(2,0),'instant16':(1,0),'hold2':(2,2),'hold4':(2,4),'slow':(1,4)}

class Recovery:
    def __init__(self,rate,wait,admit=-1,margin=0,penalty=2):
        self.rate=rate
        self.wait=wait
        self.admit=admit
        self.margin=margin
        self.penalty=penalty
        self.debt={}
        self.old=set()
        self.near=0
    def step(self,r,mask):
        if not self.rate:return r
        before=self.debt
        self.debt={}
        nodes=r['active'].copy()
        frontier=set()
        if self.margin and r['pressure']:
            size=r['n']-mask.bit_count()+self.margin
            frontier={int(k[0]) for k in r['plan'][-size:]}
        for i,(tag,q0) in enumerate(nodes):
            key=int(tag)
            delay=before.get(key,0)
            if self.admit>=0 and self.near and key not in self.old:delay=16+self.admit
            if delay:nodes[i,1]=min(int(q0),max(0,16-delay))
            limit=16+self.wait*self.rate
            if not (mask>>i&1):remaining=limit
            elif key in frontier:remaining=min(limit,delay+self.penalty)
            else:remaining=delay-self.rate
            if remaining>0:self.debt[key]=remaining
        if self.admit>=0:
            self.old=set(map(int,r['active'][:,0]))
            self.near=5 if r['tri']+256>=r['cap'] or r['pressure'] else max(0,self.near-1)
        return dict(r,active=nodes)

def assess(arm,label):
    meta,_,rows=read(RESULTS/arm/label)
    sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
    clock={k:Recovery(*t) for k,t in CANDIDATES.items() if k!='brief'}
    last={};stats={k:[] for k in clock};peaks={k:[] for k in clock}
    for r in rows:
        k=r['k']
        if not r['pressure'] and not any(e.debt for e in clock.values()) and (k==len(rows)-1 or not rows[k+1]['pressure']):
            if last:
                # Close the final observed transition to native colour.
                pass
            else:continue
        q.rebuild(sim,r,None)
        tiles=sim.draw.copy()
        mask=selected(tiles,r)
        for key,d in clock.items():
            previous=last.get(key)
            a=d.step(r,mask)
            if k<meta['prepare'] or r['screen']&1:
                last.pop(key,None)
                continue
            current=(a,tiles,mask)
            if previous is not None and previous[0]['k']==k-1:
                result=evaluate(sim,previous,current)
                if result:
                    stats[key].append((result['luma'],result['near'],result['middle'],result['step']))
                    peaks[key].append(result['peak'])
            last[key]=current
        if not r['pressure'] and not any(e.debt for e in clock.values()) and (k==len(rows)-1 or not rows[k+1]['pressure']):
            last.clear()
    result={}
    for k in clock:
        all_,near,mid,step=[np.concatenate(g) for g in zip(*stats[k])]
        v=dict(all=describe(all_),near=describe(all_[near]),mid=describe(all_[mid]),step=describe(all_[step]),
              p999=float(np.percentile(all_,99.9)),worst=sorted(peaks[k],key=lambda q:-q['delta'])[:12])
        result[k]=v
        print(label,k,len(all_),round(v['p999'],2),round(v['all']['peak'],2),v['all']['over4'],v['all']['over8'],
          v['mid']['over8'],round(v['mid']['peak'],2),flush=True)
    save(RESULTS/'tables'/('settling-'+label+'.json'),result)

if __name__=='__main__':
    for l in sys.argv[1:] or ('nw-40-q1','pressure','nw-20-q1'):
        assess('C17',l+'_10_1_3')
