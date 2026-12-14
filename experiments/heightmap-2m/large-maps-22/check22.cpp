// Host property checks sharing the production arithmetic and edge replay.
#include "morph22.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstring>

// Host harness for the exact pre-commit validation. Use the scalar branch
// of the unchanged environment checksum (the EE unrolls the same loop).
struct Drive {
    static unsigned le(const unsigned char* p) { unsigned v;std::memcpy(&v,p,4);return v; }
};
namespace study {
using B=unsigned char;
using U=unsigned;
using I=int;
template<int N> void copy18(void* dst,const void* src){std::memcpy(dst,src,N);}
}
#define H18_MODE 0
#define H22_SLOTS 1
#include "Merlin/src/pages18.hpp"
namespace study {
static U code(I l,I z,I x) { return U((l<<24)|(z<<12)|x); }
static I level(U p){return p>>24;}
static I ix(U p){return p&4095;}
static I iz(U p){return (p>>12)&4095;}
static bool valid(const B* src,U pending) {
#include "page22.inc"
    return true;
}
static void checkPages(const char* path) {
    auto f=std::fopen(path,"rb");assert(f);
    int corrupt=0;
    for(I l=0;l<=6;l++){
        U key=code(l,1,2),n=seed18::sectors(l);
        U sector=seed18::sectorStart(l)+((256>>l)+2)*n;
        B data[30720];
        assert(!std::fseek(f,sector*2048,SEEK_SET));
        assert(std::fread(data,2048,n,f)==n);
        assert(valid(data,key)&&!valid(data,key+1));
        auto flip=[&](I byte){
            data[byte]^=1;assert(!valid(data,key));data[byte]^=1;corrupt++;
        };
        for(I loc:{0,8,12,h22::Heights,h22::Heights+2*4224,h22::Colors,h22::Sum})flip(loc);
        if(l<3)flip(h22::Kinds);
        if(l==2)flip(h22::Slopes);
        if(l!=1&&l!=3)flip(h22::Cover-1);
        if(n==15)flip(h22::Bytes+4);
    }
    std::fclose(f);
    std::printf("All levels accepted, 7 wrong keys and %d corrupt pages rejected\n",corrupt);
}
}

int main(int argc,char** argv) {
    if(argc==2)study::checkPages(argv[1]);
    using namespace h22;
    constexpr int peak=65535*One;
    int tests=0;
    for (int d=1;d<=7;d++) {
        // Extremal signs need not be physically reachable. Include them
        // to test the signed bound without relying on correlated inputs.
        for (int a:{-d*peak,d*peak}) for (int b:{-d*peak,d*peak})
        for (int v:{0,65535}) for(int u:{0,65535}) for (int t:{0,65535})
        for (int w=0;w<=16;w++) {
            long long expected=(1LL*a+b)/2+(2LL*v-u-t)*w*64;
            assert(expected>=-(d+1LL)*peak && expected<=(d+1LL)*peak);
            assert(residual(a,b,v,u,t,w)==expected);
            tests++;
        }
    }

    // Opposite edges of two different cache pages, with matching
    // endpoints. Walk both sides of each 1/16 phase, including 0 and 16.
    Code page[2][Count]{};
    int fixed[2][81]{};
    float out[2][81]{},root[2][129*5]{};
    for (int i=0;i<2;i++) for (int z=0;z<9;z++) for (int x=0;x<9;x++) {
        Code value=((x+z*9+i*8)%3==0)?65535:Code(((x+8*i)*1597+z*977)&65535);
        page[i][65*z+x]=value;
        if(!((x|z)&1))root[i][z/2*129+x/2]=metres(value);
    }
    unsigned char last[2][5]{};
    int seam=0;
    for (int t=0;t<=32;t++) {
        int phase=t<=16?t:32-t;
        for (int i=0;i<2;i++) {
            unsigned mask=0;
            unsigned char ph[5]={16,16,16,16,16};
            ph[i?1:2]=static_cast<unsigned char>(phase);
            Patch p{fixed[i],out[i],page[i],nullptr,root[i],129,ph,t==0,mask};
            p.run(last[i],false);
            std::copy_n(ph,5,last[i]);
            int all[81];float check[81];
            Patch fresh{all,check,page[i],nullptr,root[i],129,ph,true,mask};
            fresh.run(last[i],false);
            assert(!std::memcmp(check,out[i],sizeof(check)) && !std::memcmp(all,fixed[i],sizeof(all)));
        }
        for (int z=0;z<9;z++) {
            assert(fixed[0][9*z+8]==fixed[1][9*z]);
            assert(out[0][9*z+8]==out[1][9*z]);
            if(!phase && (z&1))assert(out[1][9*z]==middle(out[1][9*z-9],out[1][9*z+9]));
            seam++;
        }
    }
    // A chain that consumes all eleven fractional bits must never shift
    // away a set bit, even on a negative correction.
    int carried=0;
    for(int depth=1;depth<=7;depth++){
        assert(carried%2==0);
        carried=residual(carried,0,0,1,0,depth==1?1:0);
        assert(carried==-(1<<(7-depth)));
    }
    printf("%d extrema, %d seam pairs, depth 7 = %d/2048, OK\n",tests,seam,carried);
}
