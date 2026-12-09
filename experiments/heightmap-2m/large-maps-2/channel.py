"""The Stage 1 channel with a bounded optional physical pair, never more outstanding records."""
from drive import Media,STEP
from pages import stride
class Paired(Media):
    def service(self,frame,keys,pins,stats,reset=False):
        if self.ideal:return super().service(frame,keys,pins,stats,reset)
        start=self.cursor;head=self.head;now=frame*STEP
        old=set(k for k,q in self.jobs.items() if q[0]>now)
        # Promote a physical neighbour only when there are two free staging slots.
        avail=self.cfg['slots']-len(old)
        keys=list(dict.fromkeys(keys))
        if avail>=2:
            pending=[k for k in keys if k not in old and k not in self.cache and k not in self.jobs]
            if len(pending)>1:
                k=pending[0];l,i,j=k
                for a in ((l,i+1,j),(l,i-1,j)):
                    if a in pending:
                        keys.remove(a);keys.insert(keys.index(k)+1,a);break
        cache=super().service(frame,keys,pins,stats,reset)
        launched=[k for k in self.jobs if k not in old]
        if len(launched)<2:return cache
        a,b=launched[:2]
        if a[0]!=b[0] or a[2]!=b[2] or abs(a[1]-b[1])!=1:return cache
        # Both arrived in the same simulated update and were actually accepted by back pressure.
        # Replace just their physical commands. Tokens and page-level eviction rules are unchanged.
        self.cursor=start;self.head=head
        stats['reads']-=1;stats['pairs']+=1
        stats['scatter']=stats['seeks']=stats['bytes']=stats['padding']=0
        size=stride(64)
        for group in [sorted((a,b)),*[[x]for x in launched[2:]]]:
            first=self.where(group[0])//2048
            last=(self.where(group[-1])+size+2047)//2048
            count=(last-first)*2048;scatter=abs(first-self.head);seek=scatter>16
            stats['scatter']+=scatter;stats['seeks']+=int(seek)
            stats['bytes']+=count;stats['padding']+=count-size*len(group)
            self.cursor=max(now,self.cursor)+self.latency(count,seek)
            at=self.cursor+3000*self.cfg['finishMs']
            self.head=last
            remaining=count
            for idx,k in enumerate(group):
                q=self.jobs[k];charge=count//2 if len(group)==2 and not idx else remaining;remaining-=charge
                assert charge>=size
                self.jobs[k]=(at,q[1],q[2],charge,q[4])
            assert not remaining
        return cache
