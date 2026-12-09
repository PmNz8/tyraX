// g++ -std=c++17 -O3 -ffp-contract=off smoke.cpp -o smoke
#include <functional>
#include <cstdio>
#include "picker.hpp"
using namespace study;
int main(){
    static Planner p;
    static Surface s;
    static float base[129*129],page[65*65];
    static Tile scratch[81+192*3];
    static Record bank[2][7168*3];
    static Node nodes[192];
    static const float* heights[192];
    for(I belt=0;belt<2;belt++){
        p.reset({0,0,32768,4096,7168,192,972,16,3,belt});
        for(I i=0;i<80;i++){
            double yaw=i<40?0:180;
            p.choose(19460,13318,12,yaw);
            Mark ready[192];I np=0;
            for(I j=0;j<p.count;j++){
                U id=study::bank(p.plan[j].k);
                I b=0;
                for(;b<np&&ready[b].k!=id;b++){}
                if(b==np)ready[np++]={id,1};
            }
            p.advance(ready,np);
            for(I j=0;j<p.n;j++){
                auto [k,q]=p.active[j];
                nodes[j]={level(k),ix(k),iz(k),2,q};heights[j]=page;
            }
            Camera cam{19460,13318,yaw*.017453292519943295,.35,12,4096,0,0,32768,16,7168,2,i==0};
            s.start(cam,nodes,p.n,base,scratch,bank[i%2]);
            s.bake(heights);s.pack();
            assert(s.m.sent>0&&s.m.overflow==0&&s.m.motion==0.);
            for(I k=0;k<3*s.m.sent;k++)assert(bank[i%2][k].y==0&&bank[i%2][k].w==1);
            if(i%40==39){
                assert(p.n==192);
                std::printf("belt=%d frame=%d active=%d sent=%d\n",belt,i,p.n,s.m.sent);
            }
        }
    }
}
