#pragma once
// Inclusive samples. Only dedicated profiling binaries read these counters.
#if H6_PROFILE
namespace study {
enum Band { Linkage, Envelope, Blend, Order, IndexBuild, Emit, Classify, Adjacency, SplitFace, SimpleFace, CostQuery, Total };
struct Span {
    struct Pair {unsigned ticks,calls;};
    static inline Pair bins[Total]{};
    static inline unsigned now(){
        unsigned v;asm volatile("mfc0 %0,$9":"=r"(v)::"memory");return v;
    }
    unsigned start;Pair& bin;
    Span(Band b):start(now()),bin(bins[b]){}
    ~Span(){bin.ticks+=now()-start;++bin.calls;}
};
}
#define H6_SPAN(id) study::Span sample##id(study::id)
#else
#define H6_SPAN(id)
#endif
