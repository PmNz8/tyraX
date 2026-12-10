// Included in the guest after all shared resources have been declared.
// H7_LOG 0 is the DVD build. 1 times playback, 2 validates and 3 audits ownership.
struct Resources {
    U live,free,arena,entries,boxes,spare,items,packets;
};
[[maybe_unused]] static Resources inventory(){
    auto h=mallinfo();
    Resources r{U(h.uordblks),U(h.fordblks),U(h.arena)};
#if H7_LOG==3
    auto bytes=[](auto* ptr){return ptr?U(malloc_usable_size(ptr)):0u;};
    auto& list=tx::pipe.core.cacher.storage;
    auto vector=[&](auto& v){
        r.boxes+=bytes(v.data());
        r.spare+=(v.capacity()-v.size())*sizeof(v[0]);
    };
    vector(list);r.entries=list.size();
    for(auto& slot:list){
        auto* b=slot.bboxes.get();
        r.boxes+=bytes(b)+bytes(b->mainBBox)+bytes(b->bboxParts);
        vector(*b->bboxParts);vector(b->partBounds);vector(b->coarseBounds);
        r.items+=b->bboxParts->size();
    }
    auto& q=tx::pipe.core.qbufferRenderer;
    if(q.isAllocated()&&q.packets){
        r.packets=bytes(q.packets);
        for(U j=0;j<q.kPacketCount;j++)r.packets+=bytes(q.packets[j])+bytes(q.packets[j]->base);
    }
#endif
    return r;
}
struct Summary {
    U magic=0x37534d52,variant=H7_VARIANT,logger=H7_LOG,capacity=0;
    U work=2166136261u,installs=0,evicts=0,denied=0,over=0,maxService=0;
    U joined=0,joinedPeak=0,livePeak=0,heapPeak=0,highStep=0;
    U reads=0,bad=0,refused=0,late=0,concurrent=0,concurrentPeak=0;
    unsigned long long recordCycles=0,service=0,interval=0;
    double asked=0,moved=0;
    Resources phases[8]{};
};
static Summary summary;
static void measure(U phase){
#if H7_LOG==3
    summary.phases[phase]=inventory();
#else
    (void)phase;
#endif
}
static void countStep(I i,U cost,U interval,const Events& event,const Contact& foot,U k){
    auto& s=summary;
    auto& p=pool.picker;
    s.work=(s.work^U(pool.mesh.m.sent)^U(p.n<<16)^event.done^foot.reason)*16777619u;
    s.installs+=event.done!=none;s.evicts+=event.evicted!=none;
    s.reads+=event.start!=none;s.late+=event.late;s.bad+=event.invalid;
    s.refused+=event.blocked;
    if(i>=0){
        s.asked+=foot.asked;s.moved+=foot.moved;
        s.denied+=foot.asked>0&&foot.reason;
        s.service+=cost;s.interval+=interval;
        s.over+=cost>2949120;s.maxService=std::max(s.maxService,cost);
    }
    if(event.busy!=none&&p.prepared&&pool.mesh.m.sent){
        ++s.joined;s.joinedPeak=std::max(s.joinedPeak,__malloc_max_total_mem);
        if(event.done!=none){++s.concurrent;s.concurrentPeak=std::max(s.concurrentPeak,__malloc_max_total_mem);}
    }
    if(s.heapPeak<__malloc_max_total_mem){
        s.heapPeak=__malloc_max_total_mem;s.highStep=k;measure(6);
    }
#if H7_LOG==3
    auto h=mallinfo();
    if(s.livePeak<U(h.uordblks)){s.livePeak=h.uordblks;measure(7);}
#endif
}
