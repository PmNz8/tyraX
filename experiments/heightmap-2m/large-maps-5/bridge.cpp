#include "budget.hpp"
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
API void ceiling(I value){limit=value;}
API double ahead(double x,double z){return probe(core,x,z);}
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
    Budget{core,picker}.submit(true);
    auto& m=core.m;
    auto c=Clock::now();
    floorY=probe(core,in->x,in->z);
    assert(std::isfinite(floorY));
    *metrics=m;
    times[0]=std::chrono::duration_cast<std::chrono::nanoseconds>(b-a).count();
    times[1]=std::chrono::duration_cast<std::chrono::nanoseconds>(c-b).count();
    return sizeof(Metrics);
}
API const float* getGrid(I k){return core.grids[core.positions[k]].h.data();}
API I fixedObject(){return sizeof(Surface);}
