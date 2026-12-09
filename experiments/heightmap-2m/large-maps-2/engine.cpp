#include "surface.hpp"
#include <chrono>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace study;
using Clock=std::chrono::steady_clock;
static Surface core;
API I geometry(Camera* in,Node* keys,I n,const float* const* native,const float* base,Tile* tiles,Record* bank,
               Metrics* metrics,std::int64_t* times){
    auto a=Clock::now();
    core.start(*in,keys,n,base,tiles,bank);
    core.bake(native);
    auto b=Clock::now();
    core.pack();
    auto c=Clock::now();
    *metrics=core.m;
    times[0]=std::chrono::duration_cast<std::chrono::nanoseconds>(b-a).count();
    times[1]=std::chrono::duration_cast<std::chrono::nanoseconds>(c-b).count();
    return sizeof(Metrics);
}
API const float* getGrid(I k){return core.grids[core.positions[k]].h.data();}
API I fixedObject(){return sizeof(Surface);}
