// One mutable terrain stream per fixed bank offset. No second stale count
// variant or second VU layout needs to survive the previous frame's fence.
// Keep the library implementation for all other pointers and for the actual
// bounds calculations. The measured library and headers are pinned by SHA.
#pragma once
namespace study {
struct Bounds17 {
    Tyra::StaPipBagPackagesBBox* boxes=nullptr;
    U id=0,stamp=0,width=0;
    ~Bounds17(){delete boxes;}
};
static Bounds17 bounds17[tx::bagCount];
static U updates17=0;

#define BOUNDS17_FN(PREFIX) PREFIX##_ZN4Tyra21StapipBagBBoxesCacher9getBBoxesEPKNS_4Vec4ERKjS5_S5_S5_
#define BOUNDS17_ARGS Tyra::StapipBagBBoxesCacher* cache,const Tyra::Vec4* p,const U& n,const U& id,const U& stamp,const U& width
extern "C" Tyra::StaPipBagPackagesBBox* BOUNDS17_FN(__real_)(BOUNDS17_ARGS);
extern "C" Tyra::StaPipBagPackagesBBox* BOUNDS17_FN(__wrap_)(BOUNDS17_ARGS){
    const U first=U(tx::bags[0].vertices),step=sizeof(Tyra::Vec4)*tx::span;
    U delta=U(p)-first;
    if(delta>=sizeof(Tyra::Vec4)*7168*3||delta%step||tx::bags[delta/step].vertices!=p)
        return BOUNDS17_FN(__real_)(cache,p,n,id,stamp,width);
    U i=delta/step;
    auto& t=bounds17[i];
    auto*& b=t.boxes;
    if(!n||n>tx::span||id!=U(p)||width<3||n%3)abort();
    if(b&&t.id==id&&stamp==t.stamp&&t.width==width&&n==b->vertexCount)return b;
    const U stride=width/3;
    const U parts=(n+stride-1)/stride;
    if(!b){
        // Initialise with a single real triangle. Reserve space once for
        // either terrain program, including a partial last bag. No read
        // beyond the submitted count, even when the first draw is tiny.
        const U cap=std::min<U>(tx::span,7168*3-i*tx::span);
        U limit=std::min(tx::pipe.core.getMaxVertCountByParams(false,false,true),
                         tx::pipe.core.getMaxVertCountByParams(false,false,false))/3;
        const U maxParts=(cap+limit-1)/limit;
        b=new Tyra::StaPipBagPackagesBBox(p,3u,width);
        b->bboxParts->reserve(maxParts);
        b->partBounds.reserve(2*maxParts);
        b->coarseBounds.reserve(2*((maxParts+23)/24));
    }
    if(parts>b->bboxParts->capacity())abort();
    b->bboxParts->resize(parts);
    b->vertexCount=n;b->partsCount=parts;b->maxVertCount=width;
    b->recalculate(p,width);
    t.id=id;t.stamp=stamp;t.width=width;
    ++updates17;
    return b;
}
#undef BOUNDS17_FN
#undef BOUNDS17_ARGS
}
