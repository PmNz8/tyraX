#pragma once
#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

namespace field17 {
using B=std::uint8_t;
using H=std::uint16_t;
using U=std::uint32_t;
constexpr int N=16385, pixels=N*N, half=8193;
constexpr double radians=3.14159265358979323846/180.;
struct Field {B visibility,incidence,sky,slope;};
static_assert(sizeof(Field)==4);
inline float sat(float a){return std::clamp(a,0.f,1.f);}
inline float mix(float a,float b,float w){return a+(b-a)*w;}
inline float ramp(float lo,float hi,float a){
    float t=sat((a-lo)/(hi-lo));
    return t*t*(3-2*t);
}
inline B byte(float v){return B(std::clamp(v+.5f,0.f,255.f));}
inline int offset(int x,int z){return std::clamp(z,0,N-1)*N+std::clamp(x,0,N-1);}
inline void check(bool valid,const char* message){
    if(!valid){std::fprintf(stderr,"%s\n",message);std::exit(2);}
}
template<class T> void load(const std::string& path,std::vector<T>& data){
    auto f=std::fopen(path.c_str(),"rb");check(f!=nullptr,path.c_str());
    check(std::fread(data.data(),sizeof(T),data.size(),f)==data.size()&&std::fgetc(f)==EOF,path.c_str());
    std::fclose(f);
}
template<class T> void save(const std::string& path,const std::vector<T>& data){
    auto f=std::fopen(path.c_str(),"wb");check(f!=nullptr,path.c_str());
    check(std::fwrite(data.data(),sizeof(T),data.size(),f)==data.size()&&!std::fclose(f),path.c_str());
}
template<class F> void parallel(int pieces,int threads,const F& task){
    std::atomic<int> next{0};std::vector<std::thread> team;
    for(int i=0;i<threads;i++)team.emplace_back([&]{
        while(true){int job=next.fetch_add(1);if(job>=pieces)break;task(job);}
    });
    for(auto& th:team)th.join();
}
inline void elapsed(const char* label){
    using clock=std::chrono::steady_clock;
    static auto t=clock::now();
    std::printf("%s %.3f s\n",label,std::chrono::duration<double>(clock::now()-t).count());
    std::fflush(stdout);
}
}
