// Bounded submission experiment. Everything stays live until both parent fences.
#pragma once
#include "seed18.hpp"
extern "C" const unsigned char scenery18[],scenery18End[],peaks18[],peaks18End[];
asm(".section .rodata\n.balign 64\n.global scenery18\nscenery18:\n.incbin \"library.bin\"\n.global scenery18End\nscenery18End:\n"
    ".balign 64\n.global peaks18\npeaks18:\n.incbin \"peaks.bin\"\n.global peaks18End\npeaks18End:\n.previous");
namespace study::flora {
namespace s=seed18;
#if H18_RANGES==1
inline bool withheld(unsigned what,float d){
    constexpr float edges[]={600,1000,1500,1850,2400,3000,4097};
    if(band18<0||band18/6!=int(what))return false;
    int i=band18%6;
    return d>=edges[i]*edges[i]&&d<edges[i+1]*edges[i+1];
}
#endif
using H=std::uint16_t;
#if H18_MODE>=13
struct alignas(16) Vertex {
    std::int16_t x,y,z,light;
#else
struct Vertex {
    float x,y,z,light;
#endif
    H u,v;
    std::int8_t nx,nz;
    H pad;
};
struct Shape {H start[6];float radius,low,high;};
struct Tile18 {float s,t,u,v,l,b,r,h;};
struct Peak {float x,y,z,size,cx,sx;U id,sun;};
static_assert(sizeof(Vertex)==(H18_MODE>=13?16:24)&&sizeof(Shape)==24&&sizeof(Tile18)==32&&sizeof(Peak)==32);
struct Report {
    U project,submit,signature,blocks,examined,meshV,cardV;
    H plants[3],lod[3],stands[3],herbs,summits,bags,overflow,clusters[3];
    float farTree,farRock,farPeak;
    U tree,rock,root;
#if H7_LOG==1 || H7_LOG==2
    H leafV,stoneV,gif,held;
#endif
};
#if H5_VALIDATE
// Separate from timed qualification. Store actual submissions on the same
// witness frames as the capped triangles. Flags denote mesh, small cover,
// direct group or peak. Neither this table nor its writer ships on disc.
struct Anchor {float x,y,z,size;U word,flags;};
struct Anchors {
    FILE* file=nullptr;
    U n;
    Anchor data[3000];
    void add(float x,float y,float z,float size,U word,U flags){
        if(n>=std::size(data))abort();
        data[n++]={x,y,z,size,word,flags};
    }
    void dump(U k){
        if(!file)file=std::fopen("host:H18.sites","wb");
        U header[]={k,n};
        if(!file||std::fwrite(header,4,2,file)!=2||std::fwrite(data,sizeof(Anchor),n,file)!=n)abort();
    }
};
static Anchors anchors;
#endif
#if H7_LOG==1 || H7_LOG==2
static Report samples[H18_LONGFORM?9400:22100];
static U size18;
#endif
#if H18_PROFILE
struct Costs {
    U layer[7],peaks,form,hit,miss,sprite,spTail,vif,tail,area,reused,fade;
};
static Costs costs[1450],timing;
#endif
// Source data are permanent. Position, texture and tint streams are published once.
template<int N> struct Batch:Stream<N> {
    using Parent=Stream<N>;
    using Parent::bags;using Parent::pos;using Parent::uv;using Parent::used;
    alignas(64) Record tint[N];
    Tyra::StaPipColorBag colour[Parent::count];
#if H18_MODE>=6
    // Reuse only from the same mesh at the same offset in the immediately
    // preceding publication. All fields affect either the positions or tint.
    struct Identity {
        int start;
        U model;
        float x,y,z,scale,c,s,light,alpha;
    };
    Identity prior[128];
    int written,last;
    void reset(){last=written;written=0;used=0;}
    bool retain(Identity q){
        if(written>=128)return false;
        int i=written++;
        auto& p=prior[i];
        if(i<last&&std::memcmp(&q,&p,sizeof(q))==0)return true;
        p=q;return false;
    }
#endif
    void create(const B* p,const B* palette,const char* name,U w,U h){
        Tyra::TextureBuilderData data;
        data.name=name;data.width=w;data.height=h;
        data.data=const_cast<B*>(p);data.bpp=Tyra::bpp8;
        data.clutWidth=data.clutHeight=16;
        data.clut=const_cast<B*>(palette);
        auto* t=Parent::texture=new Tyra::Texture(&data);
        for(I i=0;i<Parent::count;i++){
            auto& bag=bags[i];bag.info=&tx::info;bag.color=colour+i;
            bag.texture=Parent::chunks+i;bag.texture->texture=t;
            bag.texture->coordinates=uv+i*tx::span;
            bag.vertices=pos+i*tx::span;
            colour[i].single=nullptr;colour[i].many=reinterpret_cast<Tyra::Color*>(tint+i*tx::span);
            bag.bboxVersion=1;bag.immutableStreams=false;bag.cacheWholeBody=false;
        }
    }
    bool fits(int n){return used+n<=N;}
    void emit(float x,float y,float z,float u,float v,float light){
        pos[used].set(x,y,z,1.f);
        uv[used].set(u,v,1.f,1.f);
        tint[used].set(light,light,light,128.f);++used;
    }
    void quad(float x,float y,float z,float a,float b,float w,float h,float dx,float dz,
              const Tile18& t,float lo,float hi){
        float x0=x+a*dx,z0=z+a*dz,x1=x+w*dx,z1=z+w*dz;
        emit(x0,y+b,z0,t.s,t.v,lo);emit(x0,y+h,z0,t.s,t.t,hi);emit(x1,y+h,z1,t.u,t.t,hi);
        emit(x0,y+b,z0,t.s,t.v,lo);emit(x1,y+h,z1,t.u,t.t,hi);emit(x1,y+b,z1,t.u,t.v,lo);
    }
    void draw(Report& r){
        if(used){
            r.bags+=(used+tx::span-1)/tx::span;
            Parent::send();
        }
    }
};
constexpr float sn[16]={0,.38268343f,.70710678f,.92387953f,1,.92387953f,.70710678f,.38268343f,
                        0,-.38268343f,-.70710678f,-.92387953f,-1,-.92387953f,-.70710678f,-.38268343f};
inline float square(float x){return x*x;}
constexpr bool crossed=H18_MODE==1;
#if H18_MODE>=3
#if H18_MODE>=4
#include "district18.inc"
#endif
#include "sprites18.inc"
#endif
struct Frame {
#if H18_MODE>=3
    Sprites sprites;
#endif
    const Shape* models;
    const Tile18* tiles;
    const Vertex* points;
    const Peak* peaks;
    U n;
    Batch<H18_LEAF> leaves;
    Batch<H18_STONE> stone;
    Report r;
    Surface::Clip clip;
    float rightX,rightZ;
#if H18_MODE>=5
    float ax,az,ay,invLine;
    float cutaway(float x,float y,float z,float radius,float height)const{
        float dx=x+16384.f-clip.x,dz=z+16384.f-clip.z;
        float u=std::clamp((dx*ax+dz*az)*invLine,0.f,1.f);
        float above=clip.y+ay*u-y-height;
        if(above>.9f)return 128.f;
        float d=square(dx-u*ax)+square(dz-u*az);
        float reach=radius*.69f+1.23f;
        float t=std::clamp(d/(reach*reach)-.12f,0.f,1.f);
        return 12.f+116.f*(t*t*(3-2*t));
    }
#endif
#if H18_MODE>=6
    struct Foreground {
        U id;
        I level;
        float x,y,z,size,cx,sx,light,d;
#if H18_MODE>=19
        float skirt;
#endif
    };
    Foreground later[48];
    int deferred;
    bool finalPass;
#endif
    void init(){
        const U* header=reinterpret_cast<const U*>(scenery18);
        assert(header[0]==0x1838424c&&header[2]==34&&header[4]>=(H18_MODE>=9?52u:50u));
        auto advance=[](const B* p,U bytes){return p+((bytes+63)&~63u);};
        const U dim=header[1];
        assert(header[5]==(H18_MODE>=13?16u:0u));
        const B* p=scenery18+64;
        leaves.create(p,p+dim*dim,"Forest18",dim,dim);
        p+=dim*dim+1024;
        stone.create(p,p+131072,"Grove18",512,256);
        p+=131072+1024;
        models=reinterpret_cast<const Shape*>(p);p=advance(p,header[2]*sizeof(Shape));
        tiles=reinterpret_cast<const Tile18*>(p);p=advance(p,header[4]*sizeof(Tile18));
#if H18_MODE>=3
#if H18_MODE>=16
        assert(header[4]==107);
        sprites.init(tiles,52);
        sprites.registerWood(tiles+100);
#elif H18_MODE>=15
        assert(header[4]==100);
        sprites.init(tiles,52);
#else
        sprites.init(tiles,header[4]);
#endif
#if H18_MODE>=7
        cutouts=tiles;
#endif
#endif
        points=reinterpret_cast<const Vertex*>(p);
        assert(advance(p,header[3]*sizeof(Vertex))==scenery18End);
        peaks=reinterpret_cast<const Peak*>(peaks18+64);
        n=Drive::le(peaks18);assert(peaks18End==peaks18+64+n*sizeof(Peak));
    }
    inline bool visible(float x,float y,float z,float pad)const{
        for(auto& p:clip.p)if(x*p.x+y*p.y+z*p.z < -pad)return false;
        return true;
    }
#if H18_MODE>=12
    float horizontalNorm[4];
    inline bool solid(U id,float x,float y,float z,float size)const{
        // Support function of the full oriented mesh's enclosing cylinder.
        // Include every LOD, the leaning trunk and the below-ground root.
        const Shape& m=models[id];
        for(I i=0;i<4;i++){
            const auto& p=clip.p[i];
            float extent=m.radius*horizontalNorm[i]+p.y*(p.y<0?m.low:m.high);
            if(x*p.x+y*p.y+z*p.z+size*extent < -.125f)return false;
        }
        return true;
    }
#endif
#if H18_MODE>=13 && H18_EXPAND
#include "timber18.inc"
#endif
    template<int K> bool object(Batch<K>& b,U id,I level,float x,float y,float z,float size,
                                float cx,float sx,float light,float skirt=0){
        auto* h=&models[id].start[2*level];I count=h[1];
#if H18_MODE>=5
        float alpha=(s::tall(id)||s::outcrop(id))?
            cutaway(x,y,z,models[id].radius*size,models[id].high*size):128.f;
#if H18_MODE>=19
        if(id<26&&alpha==128.f&&!s::tall(id)&&!s::outcrop(id)&&id!=s::Shale){
            // Short ledges and shrubs can also hide the walking actor.
            // Keep ground contact visible under low stems. Fade smoothly
            // near the line of sight, without changing collision or camera.
            float dx=x-sprites.cx,dz=z-sprites.cz;
            float u=std::clamp((dx*ax+dz*az)*invLine,0.f,1.f);
            float above=(clip.y+ay*u-y-models[id].high*size+.08f);
            if(above<1.12f){
                float across=square(dx-u*ax)+square(dz-u*az);
                float t=std::clamp(std::max(above*.89f,across/square(models[id].radius*size*.93f+1.03f)-.15f),0.f,1.f);
                alpha=8.f+120.f*t*t*(3.f-2.f*t);
            }
        }
#endif
#if H18_MODE>=10
        if(id>=26){
            // A summit is a non-colliding decoration. Remove the wall
            // gradually while the camera-to-actor segment intersects it.
            float radius=models[id].radius*size;
            float dx=x-sprites.cx,dz=z-sprites.cz;
            float u=std::clamp((dx*ax+dz*az)*invLine,0.f,1.f);
            float across=(square(dx-u*ax)+square(dz-u*az))/square(radius+3.f);
            float above=(clip.y+ay*u-y-models[id].high*size)*.18f+.3f;
            float k=std::clamp(std::max(above,(across-.64f)*.80f),0.f,1.f);
#if H18_MODE>=11
            alpha=128.f*k*k*(3.f-2.f*k);
#else
            alpha=6.f+122.f*k*k*(3.f-2.f*k);
#endif
        }
#endif
#endif
#if H18_MODE>=6
        if(!finalPass&&alpha<127.99f&&deferred<48){
            auto& o=later[deferred++];
            o={id,level,x,y,z,size,cx,sx,light,square(x-sprites.cx)+square(z-sprites.cz)
#if H18_MODE>=19
                ,skirt
#endif
            };
            return true;
        }
#endif
        if(!b.fits(count))return false;
#if H18_MODE>=6
        if(b.retain({b.used,U(id*4+level),x,y,z,size,cx,sx,light,alpha})){
            b.used+=count;
#if H18_PROFILE
            timing.reused+=count;
#endif
            ++r.lod[level];r.meshV+=count;
            return true;
        }
#endif
        const auto* src=points+h[0];
        cx*=size;sx*=size;
#if H18_MODE>=13 && H18_EXPAND
        if(&b.texture==&leaves.texture){
            timber(b,src,count,x,y,z,cx,size,sx,light,alpha);
            ++r.lod[level];r.meshV+=count;
            return true;
        }
#endif
        float arg=light*(1.f/127.f)/size;
        for(I i=0;i<count;i++){
            const auto& p=src[i];
#if H18_MODE>=13
            float px=p.x*(1.f/512),py=p.y*(1.f/512),pz=p.z*(1.f/512);
            float bright=p.light*(1.f/8192)*light;
#else
            float px=p.x,py=p.y,pz=p.z;
            float bright=p.light*light;
#endif
            if(&b.texture==&stone.texture)bright+=arg*(p.nx*sx+p.nz*cx);
            float anchored=y+size*py;
#if H18_MODE>=11
            if(id>=26&&py<=models[id].low+.01f)anchored-=skirt;
#endif
            b.emit(x+cx*px-sx*pz,anchored,z+sx*px+cx*pz,
                   p.u*(1.f/32768.f),p.v*(1.f/32768.f),bright);
#if H18_MODE>=5
            b.tint[b.used-1].w=alpha;
#endif
        }
        ++r.lod[level];r.meshV+=count;
        return true;
    }
    bool card(U id,float x,float y,float z,float sx,float sy,float light,U h,bool fixed){
        const auto& t=tiles[id];
#if H18_MODE>=3
        if(!fixed){
            if(!sprites.quad(t,id,x,y,z,sx,sy,light,h))return false;
            r.cardV+=2;return true;
        }
#endif
        if(!stone.fits(fixed?12:6))return false;
        float l=t.l*sx,b=t.b*sy,a=t.r*sx,c=t.h*sy;
        float dx=rightX,dz=rightZ;
        if(fixed){
            dx=sn[((h>>11)+4)&15];dz=sn[(h>>11)&15];
        }else if(h&16384){dx=-dx;dz=-dz;}
        float lo=light*(id>=26?.83f:.92f);
        stone.quad(x,y,z,l,b,a,c,dx,dz,t,lo,light);
        if(fixed)stone.quad(x,y,z,l,b,a,c,-dz,dx,t,lo,light);
        r.cardV+=fixed?12:6;
        return true;
    }
    void landmarks(){
        for(U j=0;j<n;j++){
            const auto& q=peaks[j];float x=q.x-clip.x,z=q.z-clip.z;
            float d=x*x+z*z;
            if(d>square(H18_PEAK_R)||!visible(x,q.y+15.f-clip.y,z,75.f))continue;
#if H18_RANGES==1
            if(withheld(2,d))continue;
#endif
            I lod=d<square(187.f)?0:d<square(542.f)?1:2;
            if(!object(stone,q.id,lod,q.x-16384.f,q.y,q.z-16384.f,q.size,q.cx,q.sx,
#if H18_MODE>=11
                       56.f+(q.sun&15u)*4.85f,lod==2?float(q.sun>>8):lod==1?4.f:0.f)){
#else
                       56.f+q.sun*4.85f)){
#endif
                ++r.overflow;continue;
            }
#if H5_VALIDATE
            anchors.add(q.x,q.y,q.z,q.size,j,64|U(lod));
#endif
            ++r.summits;r.farPeak=std::max(r.farPeak,d);r.signature^=j;
        }
    }
    void plant(U p,I a,I b,float ox,float oz){
        U id=(p>>16)&31u;
        if(!id)return;
        bool tree=s::tall(id),rock=s::outcrop(id);
        U h=s::hash(a,b);
        float x=ox+s::offset(h),z=oz+s::offset(h>>5);
        float y=float(p&65535u)*(1.f/64);
        float dx=x-clip.x,dz=z-clip.z,dy=y-clip.y;
        float d=dx*dx+dz*dz;
        float size=s::size(p>>25);
        float jitter=float((h>>16)&255u);
        if(d>square(H18_EDGE_R)||(!(tree||rock)&&
              d+dy*dy>square((id>=s::Granite&&id<=s::Crag?75.f:52.f)+.12f*jitter)))return;
        if(!visible(dx,dy+((tree||rock)?5.f:1.f),dz,(tree||rock?16.f:5.f)*size))return;
        float metric=(d+dy*dy)/square(size*(.88f+.00092f*jitter));
        x-=16384.f;z-=16384.f;
        float light=52.f+4.9f*((p>>21)&15u);
        U lane=tree?0:rock?1:2;
        bool drawn=false;
        if(metric<square((tree||rock)?(crossed?49.f:25.f):(crossed?38.f:19.f))){
            I tier=metric<square(crossed?17.f:9.f)?0:metric<square(crossed?28.f:15.f)?1:2;
            float cx=sn[((h>>11)+4)&15],sx=sn[(h>>11)&15];
            if(id>=s::Granite&&id<=s::Ledge)drawn=object(stone,id,tier,x,y,z,size,cx,sx,light);
            else drawn=object(leaves,id,tier,x,y,z,size,cx,sx,light);
            if(!drawn)++r.overflow;
        }
        if(!drawn&&!card(id,x,y,z,size,size,light,h,crossed)){++r.overflow;return;}
        ++r.plants[lane];r.signature^=p+h;
        if(tree){r.farTree=std::max(r.farTree,d);++r.tree;}
        if(rock){r.farRock=std::max(r.farRock,d);++r.rock;}
    }
    void stand(U p,I l,I a,I b,float ox,float oz,float side,float lower,float upper){
        if(!p)return;
        float x=ox+(float((p>>12)&7)+.5f)*side*.125f,z=oz+(float((p>>15)&7)+.5f)*side*.125f;
        float dx=x-clip.x,dz=z-clip.z;
        float d=dx*dx+dz*dz;
        if(d<=lower*lower||d>upper*upper)return;
        float y=float(p&4095)*.25f;
        if(!visible(dx,y+6.f-clip.y,dz,side*.88f+15.f))return;
        U kind=(p>>21)&7,count=((p>>24)&63)*(l==6?4:1);
        U family=kind*4;
        U variant=count<2?0:count<5?1:count<10?2:3;
        float scale=.78f+(p>>30)*.147f;
        float width=variant==0?scale:variant==1?(l==4?1.f:1.28f):variant==2?(l==4?1.f:1.5f):
                     (l==4?1.04f:l==5?1.82f:3.37f);
        U h=s::hash(a,b,l);
        float light=54.f+10.4f*((p>>18)&7);
        if(!card(26+family+variant,x-16384.f,y,z-16384.f,width,scale,light,h,crossed)){
            ++r.overflow;return;
        }
        ++r.stands[l-4];r.clusters[l-4]+=count;r.signature^=p+h;
        if(kind<4){r.tree+=count;r.farTree=std::max(r.farTree,d);}
        else{r.rock+=count;r.farRock=std::max(r.farRock,d);}
    }
    void herbs(const Slot& slot,Cover18& cover,int ox,int oz){
        const float u=clip.x-ox,v=clip.z-oz;
        constexpr float range=36.f;
        if(u<-range||v<-range||u>128+range||v>128+range)return;
#if H18_MODE>=10
        float bounds[2];std::memcpy(bounds,cover.sites,8);
        if(clip.y<bounds[0]-range-.01f||clip.y>bounds[1]+range+.01f)return;
#endif
        I bx=std::max(0,I((u-range)*.25f)),ex=std::min(31,I((u+range)*.25f));
        I bz=std::max(0,I((v-range)*.25f)),ez=std::min(31,I((v+range)*.25f));
        for(I j=bz;j<=ez;j++)for(I i=bx;i<=ex;i++){
            U kind=(cover.extra[j*16+i/2]>>((i&1)*4))&15;
            if(!kind)continue;
            U h;
            float x,y,z;
#if H18_MODE>=14 && H18_CACHE
            U& ready=cover.sites[j+2];
            U* cell=cover.sites+64+(j*32+i)*3;
            if(ready&(1u<<i)){
                h=cell[0];
                std::memcpy(&y,cell+1,4);
                x=float(cell[2]&65535u)*(1.f/64);
                z=float(cell[2]>>16)*(1.f/64);
            }else
#endif
            {
                h=s::hash(ox/4+i,oz/4+j,19);
                x=i*4+.5f*s::offset(h);z=j*4+.5f*s::offset(h>>5);
                I a=I(x*.5f),b=I(z*.5f);
                float f=x*.5f-a,g=z*.5f-b;
                auto p=slot.h+a+65*b;
                y=f+g<=1?p[0]+f*(p[1]-p[0])+g*(p[65]-p[0]):
                    p[66]+(1-f)*(p[65]-p[66])+(1-g)*(p[1]-p[66]);
#if H18_MODE>=14 && H18_CACHE
                ready|=1u<<i;
                cell[0]=h;std::memcpy(cell+1,&y,4);
                cell[2]=U(x*64.f)|(U(z*64.f)<<16);
#endif
            }
            float dx=x-u,dz=z-v;
            float d=dx*dx+dz*dz;
            float limit=range-((h>>16)&255)*.045f;
            if(d>limit*limit)continue;
            if(d+square(y-clip.y)>limit*limit||!visible(dx,y-clip.y,dz,3.f))continue;
            U id=((kind-1)&3)==3?U(s::Shale):s::Grass+((kind-1)&3);
            float size=s::size(h>>20)*(id==s::Shale?.46f:1.f);
            float sun=kind>4?72.f:125.f;
            float sy=size;
#if H18_MODE>=19
            if(id!=s::Shale){
                sy*=.84f+.00136f*((h>>10)&255);
                sun*=.85f+.00083f*((h>>14)&255);
            }
#endif
            if(!card(id,x+ox-16384.f,y,z+oz-16384.f,size,sy,sun,h,crossed||d<81)){
                ++r.overflow;continue;
            }
#if H5_VALIDATE
            anchors.add(x+ox,y,z+oz,size,kind,16|(crossed||d<81?1:0));
#endif
            ++r.herbs;r.root^=h+kind;
        }
    }
    template<bool individual> void layer(const Cover18& cover,I l,I ox,I oz,float lower,float upper){
        float u=clip.x-ox,v=clip.z-oz;
        const I side=s::side(l),step=l==6?8:4,m=64/step,block=step*side;
        if(u<-upper||v<-upper||u>side*64+upper||v>side*64+upper)return;
        float inv=1.f/block;
        I bx=std::max(0,I((u-upper)*inv)),ex=std::min(m-1,I((u+upper)*inv));
        I bz=std::max(0,I((v-upper)*inv)),ez=std::min(m-1,I((v+upper)*inv));
        float rmin=square(std::max(0.f,lower-.71f*block));
        float rmax=square(upper+.71f*block);
        for(I j=bz;j<=ez;j++)for(I i=bx;i<=ex;i++){
            I at=2*(m*j+i);I lo=cover.extra[at],hi=cover.extra[at+1];
            if(lo>hi)continue;
            float x=i*block+block*.5f-u,z=j*block+block*.5f-v;
            float d=x*x+z*z;
            if(d<rmin||d>rmax||!visible(x,(lo+hi)*2+6.f-clip.y,z,
                    block*.83f+(hi-lo)*2.4f+side*.8f+16.f))continue;
            ++r.blocks;
            for(I b=j*step;b<(j+1)*step;b++)for(I a=i*step;a<(i+1)*step;a++){
                U p=cover.sites[b*64+a];
                ++r.examined;
                if constexpr(individual)plant(p,ox/8+a,oz/8+b,ox+a*8,oz+b*8);
                else stand(p,l,ox/side+a,oz/side+b,ox+a*side,oz+b*side,float(side),lower,upper);
            }
        }
    }
#if H18_MODE>=4
#include "walk18.inc"
#endif
    void draw(const Surface& surf,const Cache& media
#if H18_MODE>=5
        ,const Shot& shot
#endif
    ){
        U t=tx::stamp();
#if H18_MODE>=6
        leaves.reset();stone.reset();deferred=0;finalPass=false;
#else
        leaves.used=stone.used=0;
#endif
        r={};
#if H5_VALIDATE
        anchors.n=0;
#endif
#if H18_PROFILE
        timing={};
#endif
        clip=surf.clip;rightX=-float(surf.dz);rightZ=float(surf.dx);
#if H18_MODE>=3
        sprites.begin(clip);
#if H18_MODE>=5
        ax=float(shot.px)-clip.x;az=float(shot.pz)-clip.z;ay=shot.actorY+1.f-clip.y;
        invLine=1.f/(ax*ax+az*az+.01f);
        const float* p=tx::view.core.renderer3D.getProjection().data;
        float adjust=(-p[5]/p[0]-1.f)*.57735027f;
        for(int i:{0,1}){
            clip.p[i].x+=adjust*sprites.wx;
            clip.p[i].y+=adjust*sprites.wy;
            clip.p[i].z+=adjust*sprites.wz;
        }
#endif
#endif
#if H18_MODE>=12
        for(I k=0;k<4;k++){
            const auto& p=clip.p[k];
            horizontalNorm[k]=std::sqrt(p.x*p.x+p.z*p.z);
        }
#endif
        landmarks();
#if H18_PROFILE
        timing.peaks=tx::stamp()-t;
#endif
#if H18_MODE>=10 && H18_ORDER
        // Far groups provide the background to partially covered pixels.
        // Ties depend on world keys rather than which slot was evicted.
        U order[51];I listed=0;
        for(int i=0;i<51;i++){
            U key=media.slots[i].key;
            if(key==none||level(key)==1||level(key)==3)continue;
            // Keep the full slot index. Keys only use 3 + 8 + 8 bits.
            U ref=(U(level(key))<<23)|(U(iz(key))<<14)|(U(ix(key))<<6)|U(i);
            I q=listed++;
            while(q&&order[q-1]<ref){order[q]=order[q-1];--q;}
            order[q]=ref;
        }
        for(int visit=0;visit<listed;visit++){
            I i=order[visit]&63;
#else
        for(int i=0;i<51;i++){
#endif
            const auto& slot=media.slots[i];U key=slot.key;
            if(key==none)continue;
            I l=level(key),x=ix(key)*(128<<l),z=iz(key)*(128<<l);
#if H18_PROFILE
            U startLayer=tx::stamp();
#endif
            auto& v=covers18[i];
            if(!l)herbs(slot,v,x,z);
#if H18_MODE>=4
            else if(l==2)walk<true>(v,key,i,l,x,z,0,H18_EDGE_R);
#else
            else if(l==2)layer<true>(v,l,x,z,0,H18_EDGE_R);
#endif
            else if(l>=4){
                float lower=l==4?H18_EDGE_R:l==5?H18_MED_R:H18_HIGH_R;
                float upper=l==4?H18_MED_R:l==5?H18_HIGH_R:H18_FAR_R;
                upper=std::min(upper,float(H18_FAR_R));
#if H18_MODE>=4
                if(lower<upper)walk<false>(v,key,i,l,x,z,lower,upper);
#else
                if(lower<upper)layer<false>(v,l,x,z,lower,upper);
#endif
            }
#if H18_PROFILE
            timing.layer[l]+=tx::stamp()-startLayer;
#endif
        }
#if H18_PROFILE
        U beforeHeld=tx::stamp();
        timing.fade=deferred;
#endif
#if H18_MODE>=6
        // First the whole opaque grove. A foreground cutaway can only
        // blend over already-drawn vegetation, never punch a hole in it.
        finalPass=true;
        for(int i=1;i<deferred;i++){
            Foreground v=later[i];int j=i;
            while(j&&later[j-1].d<v.d){later[j]=later[j-1];--j;}
            later[j]=v;
        }
        for(I i=0;i<deferred;++i){
            auto& v=later[i];
            auto submit=[&](auto& b){
                if(!object(b,v.id,v.level,v.x,v.y,v.z,v.size,v.cx,v.sx,v.light
#if H18_MODE>=19
                           ,v.skirt
#endif
                ))++r.overflow;
            };
            if(s::tall(v.id))submit(leaves);
            else submit(stone);
        }
#endif
        U prepared=tx::stamp();
        r.project=prepared-t;
#if H18_PROFILE
        timing.form=prepared-beforeHeld;
#endif
#if H18_MODE<6
        leaves.draw(r);stone.draw(r);
        tx::pipe.core.flushDeferred();
        r.submit=tx::stamp()-prepared;
#endif
    }
    void release(){
#if H18_MODE>=3
        sprites.send(stone.texture,r);
#endif
#if H18_MODE>=6
        if(leaves.used||stone.used){
            U t=tx::stamp();
            stone.draw(r);leaves.draw(r);
            tx::pipe.core.flushDeferred();
            Tyra::Vif1Queue::drain();
#if H18_PROFILE
            U ready=tx::stamp();timing.vif=ready-t;
#endif
            tx::view.core.sync.align3D();
#if H18_PROFILE
            timing.tail=tx::stamp()-ready;
#endif
            r.submit+=tx::stamp()-t;
        }
#endif
        leaves.release();stone.release();
    }
    void record(U k,bool active,bool witness){
#if H7_LOG==1 || H7_LOG==2
        if(k>=std::size(samples))abort();
        r.leafV=H(leaves.used);r.stoneV=H(stone.used);
#if H18_MODE>=3
        r.gif=H(sprites.count);
#endif
#if H18_MODE>=6
        r.held=H(deferred);
#endif
#if H5_VALIDATE
        if(active&&witness)anchors.dump(k);
#endif
        samples[k]=active?r:Report{};size18=k+1;
#if H18_PROFILE
        if(k<std::size(costs))costs[k]=timing;
#endif
#endif
    }
    void save(){
#if H7_LOG==1 || H7_LOG==2
#if H5_VALIDATE
        if(anchors.file)std::fclose(anchors.file);
#endif
        auto* f=std::fopen("host:H18.bin","wb");
        if(!f||std::fwrite(samples,sizeof(Report),size18,f)!=size18)abort();
        std::fclose(f);
#if H18_PROFILE
        f=std::fopen("host:H18.cost","wb");
        U ncost=std::min<U>(size18,std::size(costs));
        if(!f||std::fwrite(costs,sizeof(Costs),ncost,f)!=ncost)abort();
        std::fclose(f);
#endif
        printf("H18 frames=%u frame=%u resident=%u peaks=%u\n",size18,U(sizeof(Frame)),U(sizeof(covers18)),n);
#endif
    }
};
static Frame forest;
}
