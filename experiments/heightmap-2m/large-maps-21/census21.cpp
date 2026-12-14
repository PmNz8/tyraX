// Host-only probe. Use both actual selectors, reading the contiguous survey
// records from Kestrel. No models, spawning or new data in the playable build.
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "src/seed18.hpp"
using U=unsigned;
using I=int;
struct Cover { U sites[4096]; } covers18[1];
struct Cache {
    struct Slot { float h[4225]; } slots[1];
    I find(U) const { return 0; } // the survey page currently under test
};
U code(I,I,I){return 0;}
namespace before {
#include "birds19.inc"
}
namespace after {
#include "src/birds19.inc"
}

struct Counts { U total=0,low=0,mid=0,high=0,top=0; };
Counts totals[2][2][2];

void tally(Counts& c,float y) {
    ++c.total;
    if(y<64)++c.low;
    else if(y<128)++c.mid;
    else if(y<180)++c.high;
    else ++c.top;
}

// Tick the real cooldown both with a resident den and with its slot reused.
void cooldown(const Cache& cache,I x,I z) {
    for(bool evict:{false,true}){
        after::Wild population;
        U now=9817;
        auto d=population.get(cache,x,z,2,now);
        assert(d);
        U key=d->id;
        float y=d->y;
        population.consume(key,now);
        if(evict)population.near[2][z&7][x&7]={};
        assert(!population.get(cache,x,z,2,now+1));
        assert(!population.get(cache,x,z,2,now+after::Rest-1));
        d=population.get(cache,x,z,2,now+after::Rest);
        assert(d&&d->id==key&&d->y==y);
    }
}

int main(int argc,char** argv){
    if(argc!=2)return 1;
    auto f=std::fopen(argv[1],"rb");
    if(!f)return 2;
    std::fseek(f,(2491+81920*9)*2048,SEEK_SET);
    Cache cache{};
    auto field=cache.slots[0].h;
    auto cells=covers18[0].sites;
    U same=0,empty=0;
    for(I row=0;row<64;++row)for(I col=0;col<64;++col){
        U page[17*512];
        if(std::fread(page,1,sizeof page,f)!=sizeof page)return 3;
        assert(page[2]==U((2<<24)|(row<<12)|col));
        auto table=reinterpret_cast<unsigned char*>(page)+16916+256;
        I offset=0;
        for(U j=0;j<(page[3]&65535);j++){
            for(I n=0;n<table[2*j];n++){
                assert(offset<4225);
                U value=(page[4+offset]&0xffffff)|(U(table[2*j+1])<<24);
                std::memcpy(&field[offset++],&value,4);
            }
        }
        assert(offset==4225);
        std::memcpy(cells,page+4608,sizeof covers18[0].sites);
        for(I layer:{1,2}){
            I side=16>>layer;
            for(I j=0;j<side;++j)for(I i=0;i<side;++i){
                I x=col*side+i,z=row*side+j;
                before::Den a{};
                after::Den b{};
                before::Wild::choose(a,x,z,layer,cells,field);
                after::Wild::choose(b,x,z,layer,cells,field);
                assert(a.kind==b.kind&&a.biome==b.biome&&a.seed==b.seed);
                if(a.kind<0){++empty;continue;}
                assert(a.x==b.x&&a.z==b.z&&a.radius==b.radius&&a.scale==b.scale);
                assert(before::Wild::identity(x,z,layer)==after::Wild::identity(x,z,layer));
                if(layer==1)assert(a.y==b.y);
                ++same;
                // 8 m survey surface, interpolated at the orbit centre.
                I u=I(b.x)%512/8,v=I(b.z)%512/8;
                auto p=field+v*65+u;
                float base=layer==2?p[0]:.5f*(p[1]+p[65]);
                tally(totals[0][layer-1][a.kind-2],a.y-base);
                tally(totals[1][layer-1][b.kind-2],b.y-base);
                if(layer==2&&x==151&&z==104)cooldown(cache,x,z);
            }
        }
    }
    std::fclose(f);
    std::fprintf(stderr,"%u same homes, %u same vacancies, cooldown passed\n",same,empty);
    std::puts("version,cell_m,species,homes,under64,64_to_128,128_to_180,180_plus");
    for(I k:{0,1})for(I l:{0,1})for(I s:{0,1}){
        auto t=totals[k][l][s];
        std::printf("%s,%d,%s,%u,%u,%u,%u,%u\n",k?"Cirrus":"Kestrel",64<<l,s?"raven":"gull",
                    t.total,t.low,t.mid,t.high,t.top);
    }
}
