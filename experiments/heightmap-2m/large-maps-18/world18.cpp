// Production authoring at metre resolution. Never infer habitat from lit RGB.
#include "field17.hpp"
#include "seed18.hpp"
#include <numeric>
using namespace field17;
namespace s = seed18;

namespace {
struct Albedo {B r,g,b,material;};
struct Env {B habitat,shape;};
std::vector<float> height;
std::vector<Field> light;
std::vector<Albedo> albedo;
// 0 means no restriction. Bit 0 keeps the herb layer out of the street.
// Bit 1 clears bushes, 2 clears large trees, 3 clears rock formations.
std::vector<B> clearance;
std::vector<U> sites;
constexpr int grid=4096;

float randAt(int x,int z,U k){return (s::hash(x,z,k)>>8)*(1.f/16777216.f);}
float noise(float x,float z,float scale,U k){
    float u=(.8f*x+.6f*z)/scale,v=(.8f*z-.6f*x)/scale;
    int a=int(std::floor(u)),b=int(std::floor(v));
    u-=a;v-=b;u=u*u*(3-2*u);v=v*v*(3-2*v);
    return mix(mix(randAt(a,b,k),randAt(a+1,b,k),u),
               mix(randAt(a,b+1,k),randAt(a+1,b+1,k),u),v);
}
int indexOf(float x,float z){return offset(int(x*.5f+.5f),int(z*.5f+.5f));}
float surface(float x,float z){
    float u=x*.5f,v=z*.5f;
    int i=int(u),j=int(v);
    u-=i;v-=j;
    const auto* p=&height[j*N+i];
    if(u+v<=1.f)return p[0]+u*(p[1]-p[0])+v*(p[N]-p[0]);
    return p[N+1]+(1-u)*(p[N]-p[N+1])+(1-v)*(p[1]-p[N+1]);
}
void keepClear(const std::string& path){
    std::FILE* in=std::fopen(path.c_str(),"rt");
    check(in,"Missing path list");
    int kind;float x0,z0,x1,z1,w;
    clearance.resize(pixels);
    while(std::fscanf(in,"%d%f%f%f%f%f",&kind,&x0,&z0,&x1,&z1,&w)==6){
        float lane=kind?w:0.f;
        float small=lane+2.55f,medium=lane+4.95f,large=lane+10.85f;
        constexpr int pad=80;
        for(int z=std::max(0,int((std::min(z0,z1)-pad)*.5f));z<=std::min(N-1,int((std::max(z0,z1)+pad)*.5f));z++)
        for(int x=std::max(0,int((std::min(x0,x1)-pad)*.5f));x<=std::min(N-1,int((std::max(x0,x1)+pad)*.5f));x++){
            float dx=x*2.f-x0,dz=z*2.f-z0;
            if(kind){
                float a=x1-x0,b=z1-z0;
                float t=sat((dx*a+dz*b)/(a*a+b*b+.00001f));
                dx-=a*t;dz-=b*t;
            }else{
                dx-=std::clamp(dx,0.f,x1-x0);dz-=std::clamp(dz,0.f,z1-z0);
            }
            float d=dx*dx+dz*dz;
            clearance[z*N+x]|=d<small*small?15:d<medium*medium?14:d<large*large?12:d<56.f*56.f?8:0;
        }
    }
    std::fclose(in);
}
float exposure(int k){
    const auto& f=light[k];
    const float sky=std::max(.43f,1.f-1.5f*(255-f.sky)/255.f);
    return sat(.26f*sky+.74f*(f.visibility/255.f)*(.48f+.52f*f.incidence/255.f));
}
U plant(int i,int j){
    U r=s::hash(i,j);
    float x=i*8+s::offset(r),z=j*8+s::offset(r>>5);
    int k=indexOf(x,z);
    const auto c=albedo[k];
    float slope=light[k].slope/126.f,h=surface(x,z);
    float grove=noise(x,z,245.f,11),patch=noise(x,z,53.f,23),rain=noise(x,z,730.f,65);
    float local=noise(x,z,19.f,38);
    // Use unlit grass redness for the original moisture gradient. Granite,
    // snow and worn soil have their own rules even if the palette is similar.
    float dew=1-ramp(67,136,float(c.r));
    float wooded=.50f*dew+.23f*grove+.17f*patch+.10f*local;
    float forest=ramp(.43f,.68f,wooded);
    float subalpine=ramp(315,545,h+70*rain-35);
    float treeline=1-ramp(548,696,h+(patch-.45f)*84);
    float stable=1-ramp(.29f,.59f,slope);
    float cov=(.009f+.054f*patch+.86f*forest)*stable*treeline;
    if(c.material==1)cov*=.045f;
    if(c.material>=2)cov=0;
    float conifer=sat((.6f-grove)*.71f+.6f*rain+.75f*subalpine+.12f*patch);
    float rubble=ramp(.12f,.64f,slope)*(.16f+.84f*local);
    U habitat=c.material==3?s::Snow:c.material==2?s::Talus:c.material==1?s::Ochre:
        h>550?s::Highland:forest>.58f?s::Wood:forest>.12f?s::Glade:s::Meadow;
    if(clearance[k]&2)habitat=s::Town;
    float f=randAt(i,j,1),t=randAt(i,j,2),a=randAt(i,j,3);
    int model=0;
    if(!(clearance[k]&4)&&f<cov){
        if(t<.035f)model=s::Snag;
        else if(a<conifer){
            if(h>568&&t<ramp(568,672,h))model=s::Fir;
            else model=t<.43f?s::Spruce:t<.78f?s::Pine:s::Wind;
        }else model=t<.49f?s::Oak:s::Birch;
    }else if(!(clearance[k]&2)){
        float rock=(c.material==2?.27f:c.material==1?.11f:c.material==3?.068f:.009f)+.30f*rubble;
        if(randAt(i,j,6)<rock){
            float vein=noise(x,z,106.f,315);
            float spine=(.022f+.22f*rubble)*(.18f+1.50f*ramp(.28f,.86f,vein));
            if(!(clearance[k]&4)&&c.material!=0&&a<spine)
                model=c.material==1&&h<420&&t<.39f?s::Ledge:t<.43f?s::Spire:s::Cliff;
            else model=t<.22f?s::Crag:t<.40f?s::Shale:t<.62f?s::Granite:t<.81f&&h<610?s::Moss:s::Basalt;
        }else if(c.material<=1&&h<603&&randAt(i,j,7)<(.13f+.27f*patch+.13f*dew)*(c.material==1?.55f:1)*stable){
            if(a<.14f&&forest>.30f)model=t<.6f||clearance[k]&4?s::Stump:s::Log;
            else model=t<.38f?s::Hazel:t<.52f?s::Ruby:t<.63f?s::Pink:t<.84f?s::Fern:s::Leaf;
        }
    }
    if(x<8||z<8||x>32760||z>32760)model=0;
    U grade=U(exposure(k)*15+.5f);
    U vsize=(s::hash(i,j,14)>>29);
    return U(h*64+.5f)|(U(model)<<16)|(grade<<21)|(vsize<<25)|(habitat<<28)|((clearance[k]&8)?0x80000000u:0);
}
B micro(int x,int z){
    U r=s::hash(x,z,19);
    int k=indexOf(x*4+.5f*s::offset(r),z*4+.5f*s::offset(r>>5));
    auto c=albedo[k];
    if((clearance[k]&1)||height[k]>700)return 0;
    float m=noise(float(x),float(z),4.8f,216);
    float f=randAt(x,z,20);
    int id=0;
    if(!c.material&&height[k]<605.f){
        if(f>.35f+.72f*m)return 0;
        id=(r>>24)<28?2:(r>>24)<81?3:1;
    }else if(c.material==1||c.material==2){
        if(f>.045f+.38f*m)return 0;
        id=c.material==1&&((r>>24)<98)?3:4;
    }
    return B(id+((id&&light[k].visibility<128)?4:0));
}
#include "shade18.inc"
// A stand is a summary of actual stems or tall crags. It is not planted
// a second time. Sparse stands retain the individual crown's size.
// Test broad groups against the same nested XZ triangulations on which
// they can be seen. Move just the group representative within its patch.
// Never move, add or delete a source tree on behalf of the camera.
float coarse(float x,float z,int stride){
    float u=x/stride,v=z/stride;
    int a=int(u),b=int(v),step=stride/2;
    u-=a;v-=b;
    const auto* p=&height[(b*N+a)*step];
    if(u+v<=1.f)return p[0]+u*(p[step]-p[0])+v*(p[N*step]-p[0]);
    p+=step*(N+1);
    return p[0]+(1-u)*(p[-step]-p[0])+(1-v)*(p[-step*N]-p[0]);
}
U stand(int i,int j,int side){
    int n=side/8;
    struct Group {
        int n=0,id[8]{};
        float x=0,z=0,y=0,light=0,size=0;
        void add(int type,float u,float v,U p){
            ++n;++id[type];x+=u;z+=v;y+=float(p&65535u)/64;
            light+=float((p>>21)&15);size+=float((p>>25)&7);
        }
    };
    Group trees{},rocks{};
    for(int b=0;b<n;b++)for(int a=0;a<n;a++){
        int x=i*n+a,z=j*n+b;
        U p=sites[z*grid+x];U id=(p>>16)&31;
        if(s::tall(id)||id==s::Spire||id==s::Cliff){
            U r=s::hash(x,z);
            int kind=id==s::Fir?3:id==s::Oak||id==s::Birch?1:id==s::Spruce?2:id<=s::Snag?0:id==s::Spire?5:4;
            (kind>=4?rocks:trees).add(kind,a*8+s::offset(r),b*8+s::offset(r>>5),p);
        }
    }
    if(!trees.n&&!rocks.n)return 0;
    auto& p=trees.n>=rocks.n?trees:rocks;
    float inv=1.f/p.n;
    int id=int(std::max_element(p.id,p.id+6)-p.id);
    // Reserve 6 bits for the population. At 128 m each step represents 4.
    U count=n==16?(p.n+3)/4:p.n;
    // Centre in an irregular part of the footprint. A centroid alone
    // converges to a regular row as the number of stems goes up.
    auto cell=[&](float v,U k){
        float shift=p.n>1?(randAt(i,j,k)-.5f)*(p.n>=5?4.7f:2.f):0.f;
        return U(std::clamp(int(v*inv*8/side+shift),0,7));
    };
    U u=cell(p.x,7+side),v=cell(p.z,13+side);
    float base=0.f,best=1e9f;
    const int a=u,b=v;
    int search=side==128?5:side==64?3:2;
    const float tolerance=side==128?.083f:side==64?.044f:.027f;
    for(int row=std::max(0,b-search);row<=std::min(7,b+search);row++)
        for(int col=std::max(0,a-search);col<=std::min(7,a+search);col++){
            int dx=col-a,dz=row-b;
            float prior=tolerance*(dx*dx+dz*dz);
            if(prior>=best)continue;
            float x=(i+(col+.5f)*.125f)*side,z=(j+(row+.5f)*.125f)*side;
            int k=indexOf(x,z);
            if(clearance[k]&(side>=64?8:4))continue;
            float h=surface(x,z);
            auto loss=[&](int step){
                float error=h-coarse(x,z,step);
                return std::abs(error)*(error>0?1.45f:1.f);
            };
            float cost=side==32?loss(16)+loss(8)*.6f+loss(32)*.15f:
                       side==64?loss(32)+.5f*loss(64):
                       loss(64)*.7f+loss(128)+.40f*loss(256);
            float score=prior+cost;
            if(score<best){best=score;u=col;v=row;base=h;}
        }
    if(best>=1e9f)return 0;
    // The local height, not the group's mean height halfway up a cliff.
    U y=U(base*4+.5f),sun=U(p.light*inv*(7.f/15)+.5f);
    U sz=U(p.size*inv*(3.f/7)+.5f);
    return y|(u<<12)|(v<<15)|(sun<<18)|(U(id)<<21)|(std::min(63u,count)<<24)|(sz<<30);
}

struct alignas(4) Page {
    B parent[18432];U slots[4096];
    void envelope(int l){
        int n=l==6?8:16,step=64/n;
        B* boxes=parent+18424-2*n*n;
        for(int j=0;j<n;++j)for(int i=0;i<n;++i){
            U lo=255,hi=0;
            for(int z=0;z<step;z++)for(int x=0;x<step;x++){
                U c=slots[64*(j*step+z)+(i*step+x)];
                if(l==2?!((c>>16)&31):!c)continue;
                U h=l==2?((c>>8)&255):((c>>4)&255);
                lo=std::min(lo,h);hi=std::max(hi,h);
            }
            boxes[2*(j*n+i)]=B(lo);boxes[2*(j*n+i)+1]=B(hi);
        }
    }
    void seal(int offset,int count){
        U words=0x811c9dc5;
        auto consume=[&](U v){words=(words^v)*16777619u;};
        for(int i=offset;i<18424;i+=4){U v;std::memcpy(&v,parent+i,4);consume(v);}
        if(count)for(auto x:slots)consume(x);
        std::memcpy(parent+18424,&words,4);
    }
};
static_assert(sizeof(Page)==17*2048);
void bundle(const std::string& src,const std::string& out,int workers){
    auto f=std::fopen(src.c_str(),"rb");
    auto g=std::fopen((out+"pages64.bin").c_str(),"wb");
    check(f&&g,"Page files");
    std::vector<Page> batch(256);
    int written=0;
    for(int l=0;l<=6;l++){
        int cols=256>>l;
        check(written==int(s::sectorStart(l)),"Base LBA");
        std::vector<B> staging(18432*cols);
        for(int j=0;j<cols;++j){
            check(std::fread(staging.data(),18432,cols,f)==U(cols),"Parent extent");
            parallel(cols,workers,[&](int i){
                Page& p=batch[i];std::memcpy(p.parent,staging.data()+18432*i,18432);
                U head[4];std::memcpy(head,p.parent,16);
                check(head[2]==U((l<<24)+(j<<12)+i),"Page key");
                retint(p.parent,l,i,j,l<=2?16<<(2*l):0);
                if(l==1||l==3)return;
                int at=18424-(l==6?128:512);
                int tail=16916+(l<=2?16<<(2*l):0)+2*(head[3]&65535);
                check(tail<=at&&(head[3]>>16)==0x1702,"Parent stream overlap");
                for(int k=at;k<18428;k++)check(!p.parent[k],"Unexpected data in padding");
                if(!l){
                    for(int v=0;v<32;v++)for(int u=0;u<32;u+=2){
                        int x=i*32+u,z=j*32+v;
                        p.parent[at+v*16+u/2]=micro(x,z)|(micro(x+1,z)<<4);
                    }
                }else{
                    for(int v=0;v<64;v++){
                        U* dst=p.slots+v*64;
                        if(l==2)std::memcpy(dst,&sites[(j*64+v)*grid+i*64],256);
                        else for(int u=0;u<64;u++)dst[u]=stand(i*64+u,j*64+v,s::side(l));
                    }
                    p.envelope(l);
                }
                p.seal(at,l!=0);
            });
            for(int i=0;i<cols;i++){
                check(std::fwrite(&batch[i],2048,s::sectors(l),g)==s::sectors(l),"Output short");
                written+=s::sectors(l);
            }
        }
        elapsed(("Level "+std::to_string(l)).c_str());
    }
    check(2048u*U(written)==s::FileBytes&&std::fgetc(f)==EOF,"Extent");
    check(!std::fclose(f)&&!std::fclose(g),"Close");
}
}
int main(int argc,char** argv){
    check(argc==8,"world18 MASTER FIELD ALBEDO PATHS ORIGINAL DEST PALETTE");
    std::string out=std::string(argv[6])+"/";
    elapsed("Begin");height.resize(pixels);light.resize(pixels);albedo.resize(pixels);
    load(argv[1],height);load(argv[2],light);load(argv[3],albedo);keepClear(argv[4]);
    elapsed("Inputs");sites.resize(grid*grid);
    parallel(grid,8,[&](int v){for(int u=0;u<grid;++u)sites[v*grid+u]=plant(u,v);});
    save(out+"sites.bin",sites);
    elapsed("Sites");shade(argv[7]);elapsed("Dapple");
    bundle(argv[5],out,8);
    elapsed("Complete");
}
