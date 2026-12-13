// Conservative coverage audit. Iterate actual records of every absent page
// in the reachable disk, including the edges between the angular probes.
// Never submit these points. They do not count as pixels on the real GS.
#include <cstdint>
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <string>
#include <cstdlib>
#include <array>
#include "seed18.hpp"
using U=std::uint32_t;
using B=std::uint8_t;
using Count=unsigned long long;
struct Pose {U step,resident;float x,y,z,yaw,pitch;U inventory[51];};
struct Tile {float s,t,u,v,l,b,r,h;};
static_assert(sizeof(Pose)==232 && sizeof(Tile)==32);
static constexpr double Pi=3.141592653589793, F=224*1.7320508075688772;
static constexpr int N=16385;
static constexpr float alpha=39.5f/128;
static std::vector<float> height;
static std::vector<U> sites,groups[7];
static std::vector<B> herbs;
static std::array<Tile,107> tiles;
static void check(bool valid,const char* why){
    if(!valid){std::fprintf(stderr,"%s\n",why);std::exit(2);}
}
template<class T> void load(const char* path,std::vector<T>& data,int n){
    auto f=std::fopen(path,"rb");check(f,path);
    data.resize(n);
    check(std::fread(data.data(),sizeof(T),n,f)==U(n)&&std::fgetc(f)==EOF,path);
    std::fclose(f);
}
static void setup(char** argv){
    load(argv[1],height,N*N);
    load(argv[2],sites,4096*4096);
    load(argv[3],herbs,8192*8192);
    auto f=std::fopen(argv[4],"rb");check(f,"pages");
    for(int l=4;l<=6;l++){
        const int n=256>>l;
        groups[l].resize(n*n*4096);
        for(int p=0;p<n*n;p++){
            auto sector=seed18::sectorStart(l)+p*17;
            check(!std::fseek(f,sector*2048+8,SEEK_SET),"seek");
            U head;
            check(std::fread(&head,4,1,f)==1&&head==U((l<<24)|((p/n)<<12)|(p%n)),"key");
            check(!std::fseek(f,(sector+9)*2048,SEEK_SET),"extent");
            check(std::fread(&groups[l][p*4096],4,4096,f)==4096,"group data");
        }
    }
    std::fclose(f);
    f=std::fopen(argv[5],"rb");check(f,"uncompressed library");
    U header[16];
    check(std::fread(header,64,1,f)==1&&header[1]==512&&header[2]==34&&header[4]==tiles.size(),"library layout");
    check(!std::fseek(f,512*512+131072+2048+((34*24+63)/64)*64,SEEK_CUR),"tile offset");
    check(std::fread(tiles.data(),sizeof(Tile),tiles.size(),f)==tiles.size(),"tile data");
    for(int i=1;i<=49;i++)check(tiles[i].r>tiles[i].l&&tiles[i].h>tiles[i].b,"tile bounds");
    std::fclose(f);
}
inline float ground(float x,float z){
    float u=x*.5f,v=z*.5f;
    const int i=std::clamp(int(u),0,N-2),j=std::clamp(int(v),0,N-2);
    u-=i;v-=j;
    auto p=height.data()+j*N+i;
    return u+v<=1.f?p[0]+u*(p[1]-p[0])+v*(p[N]-p[0]):
        p[N+1]+(1-u)*(p[N]-p[N+1])+(1-v)*(p[1]-p[N+1]);
}
struct Stats{
    Count pages=0,absent=0,samples=0,within=0,possible=0,open=0;
    Count frames=0,worst=0,openFrames=0;
    double near=1e6;
};
inline float square(float x){return x*x;}
static float radius(float x,float z,int l){
    int side=2<<l;
    float base=l==4?149.f:l==5?450.f:1020.f;
    return base*(.78f+.001727f*(seed18::hash(int(x)/side,int(z)/side,l)>>24));
}
using namespace seed18;
static Pose camera;
static double cx,cz,sn,cs;
static Stats totals[7];
static U seen[7][65536];
static std::FILE* logFile;
static void probe(int l,int i,int j,int page,int cell,U key){
    auto& t=totals[l];
    U p,shape;
    float x,y,z;
    const U h=hash(i,j,l==0?19:l==2?0:l);
    float right=18,top=32,base=-8;
    if(l==0){
        p=herbs[j*8192+i];
        if(!p)return;
        shape=(p-1)%4;
        x=i*4+.5f*offset(h);z=j*4+.5f*offset(h>>5);
        y=ground(x,z);right=3;top=4;base=-3;
    }else if(l==2){
        p=sites[j*4096+i];
        shape=(p>>16)&31;
        if(!shape)return;
        x=i*8+offset(h);z=j*8+offset(h>>5);
        y=(p&65535)*(1.f/64);
    }else{
        p=groups[l][page*4096+cell];
        if(!p)return;
        const int d=side(l);
        x=(i+(((p>>12)&7)+.5f)*.125f)*d;
        z=(j+(((p>>15)&7)+.5f)*.125f)*d;
        y=(p&4095)*.25f;
        shape=(p>>21)&7;
    }
    ++t.samples;
    const float dx=x-camera.x,dz=z-camera.z,d2=dx*dx+dz*dz;
    if(!l){
        if(d2+square(y-camera.y)>square(36-((h>>16)&255)*.045f))return;
    }else{
        if(l==2&&!tall(shape)&&!outcrop(shape)&&
           d2+square(y-camera.y)>square((shape>=Granite&&shape<=Crag?75.f:52.f)+.12f*((h>>16)&255)))return;
        if(l>=4&&2.68f*d2/square(radius(x,z,l))-2.21f<alpha-.002f)return;
        if(l!=6){
            if(3.21f-2.68f*d2/square(radius(x,z,l==2?4:l+1))<alpha-.002f)return;
        }else{
            U count=((p>>24)&63)*4;
            float density=std::min(1.f,count/60.f);
            float maxDist=3420.f*(.77f+.21f*density+.00028f*((h>>8)&255));
            if(d2>square(3420.f)||1.35f*(1.f-d2/square(maxDist))<alpha-.002f)return;
            if(shape>=4&&2.4f*(1.f-d2/square(1870.f))<alpha-.002f)return;
        }
    }
    ++t.within;
    if(l>=4){
        U n=((p>>24)&63)*(l==6?4:1);
        U tile=26+4*shape+(n<2?0:n<5?1:n<10?2:3)+(l==4?0:2+24*(l-4));
        const auto& q=tiles[tile];
        float size=.78f+(p>>30)*.147f;
        float width=n<2?size:n<5?(l==4?1.f:1.28f):n<10?(l==4?1.f:1.5f):(l==4?1.04f:l==5?1.82f:3.37f);
        float patch=.86f+.00112f*(h>>24);
        size*=patch;
        if(shape>=4){
            width=size*(n<3?1.f:1.04f);
            y-=l==4?1.1f:l==5?2.3f:3.2f;
        }else if(n>1){
            width*=patch*(l==4?1.04f:l==5?.92f:.82f);
            size*=l==4?1.10f:1.02f;
            if(l==6){width*=.89f;size*=1.24f;}
        }
        right=std::max(std::abs(q.l),std::abs(q.r))*width;
        top=q.h*size;base=q.b*size;
    }
    const double forward=cx*dx+cz*dz,horiz=std::abs(cx*dz-cz*dx),dy=y-camera.y;
    const double w=forward*cs-dy*sn,up=forward*sn+dy*cs;
    // Allow two extra raster pixels and the larger of left/right extents.
    bool direct=l>=4;
    if(l==2&&d2+dy*dy>square(35.f)){
        // All near meshes end earlier than this. Keep the wide near box
        // only if a second overhead capture can project independently.
        bool overhead=shape>=1&&shape<=6&&dy<0&&dy*dy>.35*d2;
        if(overhead){
            constexpr float heightAt[]={0,9.5f,7.8f,7.2f,8.35f,8.15f,5.6f};
            double h=heightAt[shape]*seed18::size(p>>25);
            // 8 m encloses the 5.75 m largest overhead tile at 1.294 scale.
            double centre=w-h*sn;
            if(centre<1.9||F*(std::max(horiz,std::abs(up+h*cs))-8)>226*centre)overhead=false;
        }
        if(!overhead){
            direct=true;
            const auto& q=tiles[shape];
            float size=seed18::size(p>>25);
            right=std::max(std::abs(q.l),std::abs(q.r))*size;
            top=q.h*size;base=q.b*size;
        }
    }
    if(direct){
        if(w<=1.45||F*(horiz-right)>226*w)return;
        double v=F*up/w,scale=F*forward/(w*w);
        if(v+scale*top< -226||v+scale*base>226)return;
    }else{
        // Intentionally wide boxes for near, tilted and crossed assets.
        double extent=std::max(std::abs(top),right)*1.6;
        if(w+extent<0||F*(std::max(horiz,std::abs(up))-extent)>226*(w+extent))return;
    }
    ++t.possible;
    double length=std::sqrt(d2);
    t.near=std::min(t.near,length);
    double ridge=-1e9;
    for(double d=5.;d<length-8.;d+=5.){
        double u=d/length;
        ridge=std::max(ridge,ground(camera.x+u*dx,camera.z+u*dz)-(camera.y+u*(dy+top)));
    }
    if(ridge<=4)++t.open;
    if(t.possible<=4000)std::fprintf(logFile,"%u,%d,%u,%d,%d,%.5f,%.5f,%.5f,%u,%u,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n",
       camera.step,l,key,i,j,x,y,z,p,shape,length,F*horiz/std::max(.01,w),F*up/std::max(.01,w),right,top,ridge);
}
static void checkView(int l,int range,U stamp){
    const int n=256>>l,edge=128<<l,b=l?64:32,step=edge/b;
    auto& t=totals[l];
    const auto before=t.possible,clear=t.open;
    const auto x=camera.x,z=camera.z;
    for(int j=std::max(0,int(z-range)/edge);j<=std::min(n-1,int(z+range)/edge);j++)
    for(int i=std::max(0,int(x-range)/edge);i<=std::min(n-1,int(x+range)/edge);i++){
        const int px=i*edge,pz=j*edge,number=j*n+i;
        float dx=x-std::clamp(x,float(px),float(px+edge)),dz=z-std::clamp(z,float(pz),float(pz+edge));
        if(square(dx)+square(dz)>square(range))continue;
        ++t.pages;
        if(seen[l][number]==stamp)continue;
        ++t.absent;
        int firstX=std::max(0,int(x-px-range)/step);
        int lastX=std::min(b-1,int(x-px+range)/step);
        int firstZ=std::max(0,int(z-pz-range)/step);
        int lastZ=std::min(b-1,int(z-pz+range)/step);
        for(int v=firstZ;v<=lastZ;v++)for(int u=firstX;u<=lastX;u++)
            probe(l,i*b+u,j*b+v,number,v*b+u,(l<<24)|(i<<12)|j);
    }
    t.frames+=t.possible>before;t.openFrames+=t.open>clear;
    t.worst=std::max(t.worst,t.possible-before);
}
int main(int argc,char** argv){
    check(argc==6,"missing18 MASTER SITES MICRO PAGES LIBRARY");
    setup(argv);
    char request[256];U stamp=0;
    while(std::scanf("%220s",request)==1){
        std::string prefix(request);
        auto file=std::fopen((prefix+".poses").c_str(),"rb");
        logFile=std::fopen((prefix+".csv").c_str(),"wb");
        check(file&&logFile,"trace open");
        std::fprintf(logFile,"k,level,key,i,j,x,y,z,word,kind,range,absoluteU,v,halfWidth,top,ridgeAboveCentreRay\n");
        for(auto& q:totals)q={};
        int count=0;
        while(std::fread(&camera,sizeof(camera),1,file)==1){
            ++stamp;++count;
            check(camera.resident<=51,"slot count");
            for(U q=0;q<camera.resident;q++){
                U id=camera.inventory[q],l=id>>24,x=(id>>12)&4095,z=id&4095;
                check(l<=6&&x<(256u>>l)&&z<(256u>>l),"slot key");
                seen[l][z*(256>>l)+x]=stamp;
            }
            cx=std::cos(camera.yaw*Pi/180);cz=std::sin(camera.yaw*Pi/180);
            sn=std::sin(camera.pitch*Pi/180);cs=std::cos(camera.pitch*Pi/180);
            // Upper bounds include the jitter and guard against rounding.
            checkView(0,37,stamp);checkView(2,202,stamp);
            checkView(4,608,stamp);checkView(5,1378,stamp);checkView(6,3421,stamp);
        }
        check(std::feof(file)&&!std::ferror(file),"pose bytes");
        std::fclose(file);std::fclose(logFile);
        auto summary=std::fopen((prefix+".txt").c_str(),"wb");
        check(summary,"results");
        for(int l:{0,2,4,5,6}){
            const auto& t=totals[l];
            std::fprintf(summary,"%d,%d,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%.1f\n",
               l,count,t.pages,t.absent,t.samples,t.within,t.possible,t.open,t.frames,t.worst,t.openFrames,t.near);
        }
        std::fclose(summary);
        std::printf("%s %d",request,count);
        for(int l:{0,2,4,5,6})std::printf(" %llu/%llu",totals[l].possible,totals[l].open);
        std::printf("\n");std::fflush(stdout);
    }
}
