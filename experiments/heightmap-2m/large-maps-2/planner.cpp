#include <functional>
#include "picker.hpp"
#include <chrono>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace study;
using Clock=std::chrono::steady_clock;
static Planner picker;
API std::int64_t decide(const Footprint* spec,const double* pose,Mark* pages,I np,Mark* wanted,Mark* state,I* counters){
    if(spec)picker.reset(*spec);
    auto a=Clock::now();
    picker.choose(pose[0],pose[1],pose[3],pose[4]);
    picker.advance(pages,np);
    auto b=Clock::now();
    counters[0]=picker.count;counters[1]=picker.n;counters[2]=picker.tests;
    counters[3]=picker.support;counters[4]=picker.probes;counters[5]=picker.prepared;
    counters[6]=sizeof(Planner);
    std::copy(picker.plan,picker.plan+picker.count,wanted);
    std::copy(picker.active,picker.active+picker.n,state);
    return std::chrono::duration_cast<std::chrono::nanoseconds>(b-a).count();
}
