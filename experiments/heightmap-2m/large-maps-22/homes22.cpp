// Compare the two real home selectors using their own optical heights.
// Only L2 pages contain the 8 m survey, so no other levels need reading.
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "layout22.hpp"
#include "Merlin/src/seed18.hpp"
using U=unsigned;
using I=int;
using B=unsigned char;
struct Cover { U sites[4096]; B steep[512]; } covers18[1];
template<class T> struct Source {
    struct Slot { T h[4225]; } slots[1];
    I find(U) const { return 0; }
};
U code(I,I,I){return 0;}
namespace before {
using Cache=Source<float>;
#include "M21/src/birds19.inc"
}
namespace after {
using Cache=Source<h22::Code>;
#include "Merlin/src/birds19.inc"
}
struct Comparison {
    int identical=0,empty=0,lost=0,added=0,moved=0;
    float shift=0;
} counts[3];
int main(int argc,char** argv){
    if(argc!=3)return 1;
    auto old=std::fopen(argv[1],"rb"),stream=std::fopen(argv[2],"rb");
    if(!old||!stream)return 2;
    std::fseek(old,(2492+81920*9)*2048,SEEK_SET);
    std::fseek(stream,81920*7*2048,SEEK_SET);
    float field[4225];
    auto cells=covers18[0].sites;
    for(I row=0;row<64;++row)for(I col=0;col<64;++col){
        U page[17*512];h22::Code packed[15*1024];
        if(std::fread(page,1,sizeof page,old)!=sizeof page||
           std::fread(packed,1,sizeof packed,stream)!=sizeof packed)return 3;
        assert(page[2]==U((2<<24)|(row<<12)|col));
        auto table=reinterpret_cast<unsigned char*>(page)+16916+256;
        I offset=0;
        for(U j=0;j<(page[3]&65535);j++)for(I n=0;n<table[2*j];n++){
            assert(offset<4225);
            U value=(page[4+offset]&0xffffff)|(U(table[2*j+1])<<24);
            std::memcpy(&field[offset++],&value,4);
        }
        assert(offset==4225);
        std::memcpy(cells,packed+h22::Bytes/2,sizeof covers18[0].sites);
        assert(!std::memcmp(cells,page+4608,sizeof covers18[0].sites));
        for(I layer:{0,1,2}){
            I side=16>>layer;
            auto& m=counts[layer];
            for(I j=0;j<side;++j)for(I i=0;i<side;++i){
                I x=col*side+i,z=row*side+j;
                before::Den a{};after::Den b{};
                before::Wild::choose(a,x,z,layer,cells,field);
                after::Wild::choose(b,x,z,layer,cells,packed+h22::Heights/2,reinterpret_cast<B*>(packed)+h22::Slopes);
                if(a.kind<0&&b.kind<0){m.empty++;continue;}
                if(a.kind<0){m.added++;continue;}
                if(b.kind<0){m.lost++;continue;}
                if(a.x!=b.x||a.z!=b.z||a.kind!=b.kind){m.moved++;continue;}
                assert(a.radius==b.radius&&a.scale==b.scale&&a.seed==b.seed);
                m.identical++;
                m.shift=std::max(m.shift,std::abs(a.y-b.y));
            }
        }
    }
    puts("cell_m,same_home,empty,lost,added,moved_or_species,peak_shift_mm");
    for(I i=0;i<3;i++){
        auto t=counts[i];
        printf("%d,%d,%d,%d,%d,%d,%.6f\n",32<<i,t.identical,t.empty,t.lost,t.added,t.moved,t.shift*1000);
    }
}
