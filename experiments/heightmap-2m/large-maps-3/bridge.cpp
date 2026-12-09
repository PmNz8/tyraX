#include "picker.hpp"
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace study;
using Clock=std::chrono::steady_clock;
static Planner picker;
static Surface core;
static int limit,mode;
API void setup(Footprint* spec,I model,I local,I math,I cap,I test){
    picker.reset(*spec);picker.model=model;picker.tilt=-1;
    core.local=local;core.arithmetic=math;limit=cap;mode=test;
    assert(cap>=32*(2*(spec->r/1024)+1)*(2*(spec->r/1024)+1)&&cap<=spec->limit);
}
API void choose(double* p,Mark* plan,I* t){
    picker.choose(p[0],p[1],p[3],p[4],p[5]);
    if(picker.tests)std::copy_n(picker.plan,picker.count,plan);
    t[0]=picker.count;t[1]=picker.tests;t[2]=picker.support;t[3]=picker.tilt;
}
static double height(const Tile& t,double x,double z){
    double u=(x-t.x)/t.s,v=(z-t.z)/t.s;
    int i=std::clamp(int(u),0,3),j=std::clamp(int(v),0,3);
    const float* p=t.grid+5*j+i;
    u-=i;v-=j;
    return u+v<=1?(1-u-v)*p[0]+u*p[1]+v*p[5]:(u+v-1)*p[6]+(1-u)*p[5]+(1-v)*p[1];
}
static double floorY;
API double under(){return floorY;}
API void counters(std::int64_t* out){std::copy_n(core.extras,22,out);}
API I geometry(Camera* in,Node* keys,I n,const float* const* native,const float* base,Tile* tiles,Record* bank,
               Metrics* metrics,std::int64_t* times){
    auto a=Clock::now();
    in->cap=limit;
    if(mode==1)in->all=1; // offline topology proof only
    core.start(*in,keys,n,base,tiles,bank);
    core.bake(native);
    auto b=Clock::now();
    core.pack();
    auto& m=core.m;auto* extras=core.extras;
    if(m.overflow){
        // No bank has been submitted. Replace the entire unpublished attempt in place.
        extras[7]=m.sent;extras[8]=m.overflow;extras[9]=m.stored;extras[10]=m.cellTests;
        m.sent=m.extra=m.overflow=m.tiles=m.stored=m.cellTests=m.rejected=m.changedTiles=m.two=m.four=0;
        std::fill_n(core.perLevel,9,0);
        core.emergency=true;
        core.pack();
        assert(!m.overflow&&m.sent<=limit);
    }
    auto c=Clock::now();
    floorY=NAN;
    for(I i=0;i<m.tiles;i++){
        const auto& t=tiles[i];
        if(in->x>=t.x&&in->x<=t.x+t.s*4&&in->z>=t.z&&in->z<=t.z+t.s*4){
            floorY=height(t,in->x,in->z);break;
        }
    }
    assert(std::isfinite(floorY));
    *metrics=m;
    times[0]=std::chrono::duration_cast<std::chrono::nanoseconds>(b-a).count();
    times[1]=std::chrono::duration_cast<std::chrono::nanoseconds>(c-b).count();
    return sizeof(Metrics);
}
API const float* getGrid(I k){return core.grids[core.positions[k]].h.data();}
API I fixedObject(){return sizeof(Surface);}
