// Exhaustive comparisons against the master and the original optical pages.
// Independent decoder. No author-side pack or terrain selection code here.
#include "field17.hpp"
#include "seed18.hpp"
using namespace field17;
namespace s=seed18;
namespace {
constexpr int grid=4096;
using Q=std::uint64_t;
std::vector<U> sites;
std::vector<float> height;
std::vector<B> colours;
std::vector<B> herbs;
struct Level {
    Q pages=0,samples=0,painted=0,roots=0,nonzero=0,boxes=0;
};
Level totals[7];
double maxError,meanError;
Q habitats[8],shapes[32],biota[8][32],clumps[16];
float at(float x,float z){
    float a=x*.5f,b=z*.5f;
    int i=int(a),j=int(b);
    double u=a-i,v=b-j;
    auto* p=&height[j*N+i];
    return float(u+v<=1?(1-u-v)*p[0]+u*p[1]+v*p[N]:
        (u+v-1)*p[N+1]+(1-u)*p[N]+(1-v)*p[1]);
}
struct alignas(64) Page {
    B data[18432];U slots[4096];
    U word(int i)const{U f;std::memcpy(&f,data+i,4);return f;}
};
void read(const Page& old,const Page& q,int l,int i,int j){
    auto& t=totals[l];++t.pages;
    int side=l<=2?8<<l:0,types=side*side/4,n=q.word(12)&65535;
    check(q.word(8)==U((l<<24)+(j<<12)+i),"Key");
    check(!std::memcmp(q.data,old.data,16),"Header");
    check(!std::memcmp(q.data+16916,old.data+16916,types+n*2),"Detail changed");
    int limit=l==6?18296:l==1||l==3?18428:17912;
    check(16916+types+2*n<=limit,"Layout");
    U sum=2166136261u,full=sum;int k=0;
    for(int r=0;r<n;r++){
        auto* p=q.data+16916+types+2*r;
        check(*p>0,"Run");
        for(int s=0;s<*p;s++){
            check(k<4225,"Range");
            U packed=q.word(16+k*4),before=old.word(16+k*4);
            check(!((packed^before)&0xffffff),"Mantissa");
            int x=(i*64+k%65)<<l,z=(j*64+k/65)<<l;
            int idx=z*N+x;
            U bits=(U(p[1])<<24)|(packed&0xffffff);
            U target;std::memcpy(&target,height.data()+idx,4);
            check(bits==target,"Wrong height");
            bool changed=packed!=before;
            t.painted+=changed;
            if(!((x|z)&127)){
                ++t.roots;check(!changed,"Root colour changed");
            }
            if(l||(! (k%65) && i)||(!(k/65)&&j))
                check(colours[idx]==(packed>>24),"Colour seam");
            colours[idx]=B(packed>>24);
            full=(full^bits)*16777619u;sum=(sum^packed)*16777619u;
            ++k;
        }
    }
    t.samples+=k;
    for(int a=0;a<types;a++)sum=(sum^q.data[16916+a])*16777619u;
    check(k==4225&&q.word(18428)==((sum*16777619u)^full),"Height hash");
    if(l==1||l==3)return;
    U signature=2166136261u;
    for(int a=limit;a<18424;a+=4)signature=(signature^q.word(a))*16777619u;
    if(l){
        for(U v:q.slots)signature=(signature^v)*16777619u;
        int bs=l==6?8:4,m=64/bs;
        for(int z=0;z<m;z++)for(int x=0;x<m;x++){
            int lower=255,upper=0;
            for(int b=z*bs;b<(z+1)*bs;b++)for(int a=x*bs;a<(x+1)*bs;a++){
                U v=q.slots[b*64+a];
                if(l==2){
                    check(v==sites[(j*64+b)*4096+i*64+a],"Stem mismatch");
                    if(!((v>>16)&31))continue;
                }else if(!v)continue;
                else{
                    check(((v>>21)&7)<6&&((v>>24)&63),"Stand");
                    float X=(i*64+a+(((v>>12)&7)+.5f)*.125f)*s::side(l);
                    float Z=(j*64+b+(((v>>15)&7)+.5f)*.125f)*s::side(l);
                    check(std::abs(at(X,Z)-(v&4095)*.25f)<.1252f,"Stand base");
                }
                ++t.nonzero;
                int y=l==2?int((v>>8)&255):int((v>>4)&255);
                lower=std::min(lower,y);upper=std::max(upper,y);
            }
            const B* p=q.data+limit+2*(z*m+x);
            check(p[0]==lower&&p[1]==upper,"Envelope");
            ++t.boxes;
        }
    }else{
        for(int b=0;b<32;b++)for(int a=0;a<32;a++){
            B v=(q.data[limit+16*b+a/2]>>((a%2)*4))&15;
            check(v<=8,"Herb ID");
            herbs[(j*32+b)*8192+i*32+a]=v;
            ++clumps[v];t.nonzero+=v!=0;
        }
    }
    check(signature==q.word(18424),"Extension hash");
}
template<typename T>void array(const T& a){
    std::printf("[");bool first=true;
    for(auto x:a){std::printf("%s%llu",first?"":",",static_cast<unsigned long long>(x));first=false;}
    std::printf("]");
}
}
int main(int argc,char** argv){
    check(argc==5,"audit18 MASTER ORIGINAL WORLD SAMPLES");
    height.resize(pixels);sites.resize(4096*4096);
    colours.resize(pixels);herbs.resize(8192*8192);
    std::string src=std::string(argv[3])+"/";
    load(argv[1],height);load(src+"sites.bin",sites);
    for(int j=0;j<grid;j++)for(int i=0;i<grid;i++){
        U p=sites[j*grid+i],r=s::hash(i,j);
        float x=8*i+s::offset(r),z=8*j+s::offset(r>>5);
        double e=std::abs(at(x,z)-double(p&65535u)/64);
        maxError=std::max(e,maxError);meanError+=e;
        U id=(p>>16)&31,kind=(p>>28)&7;
        check(id<=22&&e<=.00795,"Site root");
        ++shapes[id];++habitats[kind];++biota[kind][id];
    }
    auto f=std::fopen(argv[2],"rb"),g=std::fopen((src+"pages64.bin").c_str(),"rb");
    check(f&&g,"Input files");
    std::vector<Page> old(128),pages(128);
    for(int l=0;l<=6;l++){
        int n=256>>l;
        for(int j=0;j<n;j++)for(int i=0;i<n;i++){
            Page& a=old[i&127];Page& b=pages[i&127];
            check(std::fread(a.data,18432,1,f)==1,"Parent");
            check(std::fread(&b,2048,s::sectors(l),g)==s::sectors(l),"Data");
            read(a,b,l,i,j);
        }
    }
    check(std::fgetc(f)==EOF&&std::fgetc(g)==EOF,"Length");
    std::fclose(f);std::fclose(g);
    save(argv[4],herbs);
    save(std::string(argv[4])+".index",colours);
    std::printf("{\"worst\":%.10f,\"mean\":%.10f,\"levels\":[",maxError,meanError/sites.size());
    for(int i=0;i<7;i++){
        auto& t=totals[i];
        std::printf("%s{\"pages\":%llu,\"samples\":%llu,\"changed\":%llu,\"anchors\":%llu,\"occupied\":%llu,\"boxes\":%llu}",
            i?",":"",t.pages,t.samples,t.painted,t.roots,t.nonzero,t.boxes);
    }
    std::printf("],\"sites\":");array(shapes);std::printf(",\"habitats\":");array(habitats);
    std::printf(",\"herbs\":");array(clumps);
    std::printf(",\"biota\":[");
    for(int i=0;i<8;i++){if(i)std::printf(",");array(biota[i]);}
    std::printf("]}\n");
}
