#include "surface.hpp"
#include <random>
#include <cstdio>
using namespace study;
int main(){
    std::mt19937 rng(41953);
    int ties=0;
    for(int i=0;i<1000000;i++){
        U u=rng();u=(u&0x807fffffu)|((rng()%143u)<<23);
        float f;std::memcpy(&f,&u,4);
        assert(Surface::toQ(f)==std::int64_t(f*0x1p24f));
        float a=float(int(rng()%800000)-400000)*0x1p-8f;
        float b=float(int(rng()%800000)-400000)*0x1p-8f;
        b=std::ldexp(b,-int(rng()%34));
        assert(Surface::addRN(a,b)==a+b&&Surface::addRN(b,a)==b+a);
        assert(Surface::addRN(a,.0005f)==a+.0005f&&Surface::addRN(a,-.0005f)==a-.0005f);
        assert(Surface::addRN(a,-a)==0);
        std::int64_t v=(std::int64_t(rng())<<12)|(rng()&4095);
        if(i&1)v=-v;
        assert(Surface::fromQ(v)==float(v)*0x1p-29f);
    }
    for(int bit=24;bit<=44;bit++)for(int odd=0;odd<2;odd++){
        auto v=(1LL<<bit)+(2*odd+1)*(1LL<<(bit-24));
        for(auto x:{v,-v})for(int d=-1;d<=1;d++){
            assert(Surface::fromQ(x+d)==float(x+d)*0x1p-29f);++ties;
        }
    }
    for(int i=-65536;i<=65536;i++)assert(Surface::fromQ(i)==float(i)*0x1p-29f);
    std::printf("Q24 verified on 1000000 signed input pairs, %d midpoint neighbours and all small numerators.\n",ties);
}
