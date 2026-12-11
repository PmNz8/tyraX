#include "picker.hpp"
extern "C" __declspec(dllexport) int selectCut(double x,double z,double h,double aim,double pitch,
            int model,int bias,int direction,unsigned* output){
    study::Planner p{};
    p.reset({0,0,32768,4096,7168,192,972,16,bias,1});
    p.model=model;p.mode=10;p.direction(direction!=0,aim*.017453292519943295);
    p.choose(x,z,h,aim,pitch);
    for(int i=0;i<p.count;++i){output[2*i]=p.plan[i].k;output[2*i+1]=16;}
    return p.count;
}

