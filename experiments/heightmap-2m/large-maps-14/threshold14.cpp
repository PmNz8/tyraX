#include "picker.hpp"
static study::Planner picker;
extern "C" __declspec(dllexport) void resetSweep(int model){
    picker=study::Planner{};picker.reset({0,0,32768,4096,7168,192,972,16,3,1});
    picker.mode=10;picker.model=model;
}
extern "C" __declspec(dllexport) int sweep(double x,double z,double h,double yaw,double pitch,
                                           unsigned* out,int* state){
    picker.direction(true,yaw*.017453292519943295);
    picker.choose(x,z,h,yaw,pitch);
    for(int i=0;i<picker.count;++i){out[2*i]=picker.plan[i].k;out[2*i+1]=16;}
    int values[]={picker.x,picker.z,picker.h,picker.tilt,picker.dir,picker.cap,picker.offsetX,picker.offsetZ};
    std::copy_n(values,8,state);return picker.count;
}

