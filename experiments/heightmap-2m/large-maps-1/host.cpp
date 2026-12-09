// Standalone executable smoke test or ctypes adapter. Only run() is timed.
#include "cut.hpp"
#include <chrono>
#include <cstdio>
#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif
using namespace h2;
static Core engine;
EXPORT I workspace(){return I(sizeof(Core));}
EXPORT W update(const Input* in,const Ready* data,I n,I reset,Counts* out,const void** views){
    if(reset)engine.reset();
    auto begin=std::chrono::steady_clock::now();
    *out=engine.run(*in,data,n);
    auto end=std::chrono::steady_clock::now();
    views[0]=engine.desired;views[1]=engine.grids;views[2]=engine.tiles;
    return W(std::chrono::duration_cast<std::chrono::nanoseconds>(end-begin).count());
}
#ifdef SMOKE
int main(){
    Input in{19440,13312,12,0,4096,0,0,32768,40,64,0,0,0,0};
    Counts c{};const void* views[3];
    update(&in,nullptr,0,1,&c,views);
    if(c.active||c.order!=40||c.tiles!=81)return 1;
    Ready records[Max]{};
    static float flat[65*65];
    std::fill(flat,flat+65*65,13.25f);
    I n=0;
    for(I i=0;i<c.order;i++){
        U id=page(engine.desired[i],in.p);
        if(std::none_of(records,records+n,[&](auto& p){return p.id==id;}))records[n++]={id,flat};
    }
    for(I i=0;i<100;i++)update(&in,records,n,0,&c,views);
    if(c.active!=40||c.written||c.tiles!=201||c.ready!=40)return 2;
    for(I i=0;i<c.active;i++)for(auto h:engine.grids[i].grid)if(h!=13.25f)return 3;
    std::printf("workspace %d, pages %d, splits %d, tiles %d, triangles %d\n",workspace(),n,c.active,c.tiles,32*c.tiles+c.extra);
    return 0;
}
#endif
