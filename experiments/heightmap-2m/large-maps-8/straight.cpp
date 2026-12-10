// Untimed reconstruction only for route 5. All motion is due east/west,
// with instantaneous 180-degree reversals and no partial steering input.
#include "picker.hpp"
using namespace study;
static Planner p;
extern "C" __declspec(dllexport) void straight(const double* pose, const U* pages,
    I np,I* counts,Mark* plan,Mark* active){
    if(counts[0])p.reset({0,0,32768,4096,7168,192,972,16,3,1});
    if(counts[1]!=p.model){
        p.x=p.z=p.h=p.dir=p.tilt=-1;p.count=0;p.model=counts[1];
    }
    I bias=counts[2]?1:3;
    if(p.f.bias!=bias){p.f.bias=bias;p.x=-1;}
    double lead=counts[2]?.20:.30;
    p.choose(pose[0]+lead*pose[5],pose[1],pose[2],pose[3],pose[4]);
    p.f.work=pose[5]?324:972;
    Mark ready[51];
    for(I i=0;i<np;i++)ready[i]={pages[i],i+1};
    p.advance(ready,np,counts[3]);
    std::copy_n(p.plan,p.count,plan);std::copy_n(p.active,p.n,active);
    counts[0]=p.count;counts[1]=p.n;counts[2]=p.prepared;
}
