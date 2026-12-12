// Cheap counters for the actual optical PLAY path. Intervals include the
// previous post-flip work. Never issue an extra read or wait for the queue.
namespace post17 {
    static unsigned seen, lateCount, missed, atPeak, peakInterval, peakCost;
    static unsigned maxDepth, reads, installs, invalid, cancels, stale;
    static unsigned maxPost, postAt;
    static void report(unsigned k, bool preparing, unsigned cost, unsigned interval,
                       unsigned start, unsigned done, unsigned bad, unsigned cancel,
                       unsigned late, unsigned heap, unsigned pending, unsigned flip) {
        constexpr unsigned period=4920115u;
        if(!preparing){
            ++seen;
            lateCount+=cost>period;
            if(interval>=period+period/2)missed+=(interval-period/2)/period;
            if(interval>peakInterval){peakInterval=interval;atPeak=k;}
            if(cost>peakCost)peakCost=cost;
            reads+=start!=~0u;
            installs+=done!=~0u;
            invalid+=bad;
            cancels+=cancel;
            stale+=late;
            if(k%100==0){
                add("H17 pulse k=%u n=%u peak=%u at=%u service=%u late=%u lost=%u post=%u where=%u read=%u install=%u invalid=%u cancel=%u stale=%u heap=%u depth=%u\n",
                    k,seen,peakInterval,atPeak,peakCost,lateCount,missed,maxPost,postAt,
                    reads,installs,invalid,cancels,stale,heap,maxDepth);
                seen=lateCount=missed=atPeak=peakInterval=peakCost=0;
                reads=installs=invalid=cancels=stale=maxPost=postAt=0;
            }
        }
        if(used>maxDepth)maxDepth=used;
        send(pending);
        if(!preparing){
            const unsigned spent=tx::stamp()-flip;
            if(spent>maxPost){maxPost=spent;postAt=k;}
        }
    }
}
