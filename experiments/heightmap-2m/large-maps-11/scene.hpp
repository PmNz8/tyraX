// Separate EE streams, shared renderer and final fence. No model-specific pose code.
#pragma once
namespace study {
struct Shot {
    U actorTicks=0,objectTicks=0,modelSend=0,actors=0,decor=0,nearby=0,visible=0,submitted=0;
    U clip=0,sample=0,pose=0,materials=1,kindMask=0,bytesGS=0,animTicks=0,valid=0;
    float phase=0,minDepth=1e6f,clearance=1e6f,baseError=0,radius=0,cameraRaise=0;
    float heading=0,actorY=0,nearest=1e6f,farthest=0,wing=0,drift=0;
    double px=0,pz=0,contact=0,trip=0;
};
static_assert(sizeof(Shot)==144);
#if H9_RENDER
struct Corner {U index;float u,v;};
struct StaticVertex {float x,y,z,u,v;};
struct Site {float x,z,c,s,scale;U kind;};
#if H10_OBJECTS > 16
#include "additions.hpp"
#endif
struct Library {
    U magic,version,count,offsets[6],pad[7];
    B atlas[2][256*256*4];
    Point pose[90][287];
    Corner triangles[1704];
    StaticVertex object[720];
    Site sites[]; // GCC flexible tail, count checked at load
};
static_assert(offsetof(Library,sites)==869160);
constexpr I limitObjects=H10_OBJECTS;
template<I Size> struct Stream {
    static constexpr I count=(Size+tx::span-1)/tx::span;
    Tyra::StaPipBag bags[count];
    Tyra::StaPipTextureBag chunks[count];
    alignas(64) Record pos[Size],uv[Size];
    Tyra::Texture* texture=nullptr;
    I used=0;
    ~Stream(){
        // TextureData normally owns its array. The executable owns the embedded
        // spans, so detach them before destroying our wrapper.
#if (H10_FLAGS & 4) && !H9_IDS
        if(texture)texture->core->data=nullptr;
#endif
        delete texture;
    }
    void init(const B* pixels,const char* label){
        Tyra::TextureBuilderData data;
        data.width=data.height=256;data.name=label;
#if (H10_FLAGS & 4) && !H9_IDS
        assert(!(U(pixels)&63));
        data.data=const_cast<B*>(pixels); // read-only GIF source, valid for the entire program
#else
        data.data=new B[262144];std::memcpy(data.data,pixels,262144);
#endif
#if H9_IDS
        // Diagnostic colour key per submission. Preserve alpha, depth, bag
        // count, triangle order and the actual player texture.
        if constexpr(Size==limitObjects*180)for(I i=0;i<65536;i++){
            auto p=data.data+4*i;
            p[0]=0;p[1]=8+7*((i%256)/8);p[2]=255;p[3]=128;
        }
#endif
        texture=new Tyra::Texture(&data);
        for(I i=0;i<count;i++){
            auto& bag=bags[i];bag.info=&tx::info;bag.color=&tx::paint;
            bag.texture=chunks+i;chunks[i].texture=texture;
            bag.vertices=pos+i*tx::span;chunks[i].coordinates=uv+i*tx::span;
            bag.bboxVersion=1;bag.immutableStreams=false;bag.cacheWholeBody=false;
        }
    }
    void send(){
        assert(used<=Size);
        for(I i=0;i*tx::span<used;i++){
            auto& bag=bags[i];bag.count=std::min<I>(used-i*tx::span,tx::span);
            ++bag.bboxVersion;assert(!bag.immutableRegistered);
            bag.registerImmutableStreams();
            tx::pipe.core.render(&bag);
        }
    }
    void release(){
        for(I i=0;i*tx::span<used;i++){
            assert(bags[i].immutableRegistered);
            bags[i].releaseImmutableStreams();
        }
    }
};
struct Scene {
    U reused=0,rebuilt=0,signature=0;
    const Library* data=nullptr;
#if H11_ENTRY
    const float* supportY=nullptr;
#endif
#if H10_OBJECTS > 16
    Site extended[256];
#endif
    Stream<1704> actor;
    Stream<limitObjects*180> village;
    alignas(64) Record temp[287];
    Point old[287],local[287];
    double time=0,blend=0;
    I previous=-1;
    U active=0,permanent=0;
#if H10_FLAGS & 2
    // Each entry describes a disjoint range of the last completed submission.
    struct Last {const Site* site;I offset;float y;};
    Last last[limitObjects]{};
    I previousCount=0;
#endif
#if H9_IDS || H5_VALIDATE
    U step=0,lastSeen[256]{};
    float previousBase[256]{};
#endif
    void init(const B* start,U bytes,U parts){
        active=parts;data=reinterpret_cast<const Library*>(start);
#if H11_ENTRY
        constexpr U size=(H10_OBJECTS>16?250:170)*sizeof(float);
        assert(bytes>=size);
        bytes-=size;
        supportY=reinterpret_cast<const float*>(start+bytes);
#endif
        assert(data->magic==0x39483254&&data->version==1&&data->count<=256&&
            bytes==offsetof(Library,sites)+data->count*sizeof(Site)&&data->offsets[5]==720);
#if H10_OBJECTS > 16
        assert(data->count==170&&data->count*sizeof(Site)+sizeof(additions)<=sizeof(extended));
        std::memcpy(extended,data->sites,data->count*sizeof(Site));
        std::memcpy(extended+data->count,additions,sizeof(additions));
#endif
        permanent=4*tx::view.core.gs.vram.permanentEnd;
        if(active&1){
            actor.init(data->atlas[0],"Rider");
            for(I i=0;i<1704;i++){
                auto c=data->triangles[i];assert(c.index<287);
                actor.uv[i].set(c.u,c.v,1,1);
            }
            actor.used=1704;
        }
        if(active&2)village.init(data->atlas[1],"Village");
    }
    void animate(Shot& q,const Pilot& a,Surface& s,double dt){
        constexpr I first[]={0,30,55,70},len[]={30,25,15,20};
        bool air=a.fly||a.h>3.9;
        I state=(air?2:0)+(a.vx*a.vx+a.vz*a.vz>0.01);
        if(state!=previous){
            if(previous>=0){std::memcpy(old,local,sizeof(old));blend=.18;}
            previous=state;time=0;
        }
        time+=dt;while(time>=.05*len[state])time-=.05*len[state];
        I k=std::min(len[state]-1,I(time*20));
        float w=float(time*20-k),mix=float(blend/.18);
        blend=std::max(0.,blend-dt);
        q.clip=state;q.sample=k;q.phase=w;q.actors=568;q.materials++;q.animTicks=1;
        const Point* x=data->pose[first[state]+k];
        const Point* y=data->pose[first[state]+(k+1)%len[state]];
        float cs=std::cos(a.heading*rad),sn=std::sin(a.heading*rad);
        float px=float(q.px-16384.),pz=float(q.pz-16384.);
        for(I i=0;i<287;i++){
            Point p{x[i].x+w*(y[i].x-x[i].x),x[i].y+w*(y[i].y-x[i].y),x[i].z+w*(y[i].z-x[i].z)};
            if(mix>0){p.x+=mix*(old[i].x-p.x);p.y+=mix*(old[i].y-p.y);p.z+=mix*(old[i].z-p.z);}
            local[i]=p;
            float dx=-sn*p.x-cs*p.z,dz=cs*p.x-sn*p.z;
            temp[i].set(px+dx,p.y,pz+dz,1);
            q.wing=std::max(q.wing,std::abs(p.x));
        }
        float y0=float(q.contact)+float(a.h);
        if(a.h<5.){
            // Rigid shortest rotation from local up to the sampled slope normal.
            // Reuse tiny cut tiles only within this pose, never across publications.
            Tile tiles[6];I count=0;
            auto ground=[&](float x,float z){
                // Match the position stream's local origin. Only tile misses need
                // a world coordinate. Interpolate height deltas, avoiding a sum
                // of large weighted elevations and software double operations.
                x=std::clamp(x,-16384.f,16384.f);z=std::clamp(z,-16384.f,16384.f);
                auto sample=[&](const Tile& t){
                    float u=(x-t.x)/t.s,v=(z-t.z)/t.s;
                    int i=std::min(int(u),3),j=std::min(int(v),3);
                    const float* p=t.grid+5*j+i;
                    u-=i;v-=j;
                    return u+v<=1.f?p[0]+(u*(p[1]-p[0])+v*(p[5]-p[0])):
                        p[6]+((1.f-u)*(p[5]-p[6])+(1.f-v)*(p[1]-p[6]));
                };
                for(I i=0;i<count;i++){
                    auto& t=tiles[i];
                    if(x>=t.x&&x<t.x+4*t.s&&z>=t.z&&z<t.z+4*t.s)return sample(t);
                }
                auto& t=tiles[count<6?count++:5];patchAt(s,double(x)+16384.,double(z)+16384.,t);
                t.x-=16384.f;t.z-=16384.f;
                return sample(t);
            };
            const float lift=float((a.h-2.)/3.);
            float nx=(ground(px-1,pz)-ground(px+1,pz))*.5f*(1-lift);
            float nz=(ground(px,pz-1)-ground(px,pz+1))*.5f*(1-lift);
            float ny=1.f/std::sqrt(1+nx*nx+nz*nz);nx*=ny;nz*=ny;
            float support=-1e6f;
            for(auto& p:temp){
                float dot=nx*(p.x-px)+nz*(p.z-pz),shift=p.y-dot/(1+ny);
                p.x+=nx*shift;p.z+=nz*shift;p.y=ny*p.y-dot;
                support=std::max(support,ground(p.x,p.z)-p.y);
            }
            y0=support+lift*(float(q.contact)+5.f-support);
        }
        q.actorY=y0;
        for(I i=0;i<287;i++){
            auto& p=temp[i];p.y+=y0;
            if constexpr(Stats){
                float x=p.x-float(s.cam.x-16384),z=p.z-float(s.cam.z-16384),y=p.y-float(s.cam.eye);
                q.minDepth=std::min(q.minDepth,float((x*s.dx+z*s.dz)*s.cs-y*s.sn));
                q.clearance=std::min(q.clearance,p.y-float(ahead(s,double(p.x)+16384,double(p.z)+16384)));
                q.radius=std::max(q.radius,std::sqrt((p.x-px)*(p.x-px)+(p.y-y0)*(p.y-y0)+(p.z-pz)*(p.z-pz)));
            }
        }
        for(I i=0;i<1704;i++)actor.pos[i]=temp[data->triangles[i].index];
        if constexpr(Stats)q.pose=crc32(0,reinterpret_cast<const Bytef*>(local),sizeof(local));
    }
    float anchor(Surface& s,const Site& a){
#if H10_FLAGS & 256
        // Full publication has no collapsed prefix edges. Sample only the
        // one containing cell, keeping the diagonal and double operation order.
        if(s.take>=s.n){
            I e=8,i,j;
            for(;;){
                i=I(a.x)>>(e+2);j=I(a.z)>>(e+2);
                if(s.nodeAt(e,i,j)<0)break;
                --e;
            }
            I row;bool dirty;auto h=s.parent(e,i,j,row,dirty);
            float x=(a.x-I(i<<(e+2)))/(1<<e),z=(a.z-I(j<<(e+2)))/(1<<e);
            I u=I(x),v=I(z);assert(u>=0&&u<4&&v>=0&&v<4);
            double fx=x-u,fz=z-v;
            h+=row*v+u;
            float y=fx+fz<=1?(1-fx-fz)*h[0]+fx*h[1]+fz*h[row]:
                (fx+fz-1)*h[row+1]+(1-fx)*h[row]+(1-fz)*h[1];
            if constexpr(Stats)assert(y==float(ahead(s,a.x,a.z)));
            return y;
        }
#endif
        return float(ahead(s,a.x,a.z));
    }
    void buildings(Shot& q,Surface& s){
        village.used=0;reused=rebuilt=0;
#if H9_IDS || H5_VALIDATE
        ++step;
#endif
        const float cx=s.cam.x,cz=s.cam.z,dx=s.dx,dz=s.dz;
        const Site* order[limitObjects];float dist[limitObjects];I count=0;
#if H10_OBJECTS > 16
        const Site* sites=extended;
        const U nSites=data->count+sizeof(additions)/sizeof(Site);
#else
        const Site* sites=data->sites;
        const U nSites=data->count;
#endif
        for(U j=0;j<nSites;j++){
            auto& a=sites[j];float x=a.x-cx,z=a.z-cz;
            float d=x*x+z*z;if(d>170*170)continue;
            ++q.nearby;
            // Conservative horizontal cone. The precise pipeline clips the final triangles.
            float f=x*dx+z*dz;
            if(f<-14||std::abs(dx*z-dz*x)>.76f*f+23.f+float(s.cam.eye-q.contact)*.8f)continue;
            ++q.visible;
            I k=count;while(k>0&&d<dist[k-1]){
                if(k<limitObjects){order[k]=order[k-1];dist[k]=dist[k-1];}
                --k;
            }
            if(k<limitObjects){dist[k]=d;order[k]=&a;count=std::min(count+1,limitObjects);}
        }
        for(I j=0;j<count;j++){
            const auto& a=*order[j];
#if H11_ENTRY
            // The centre comes from the immutable 2 m source, even on a return
            // after eviction. The wall mesh and all selection rules are unchanged.
            float y=supportY[order[j]-sites];
#else
            float y=anchor(s,a);
#endif
#if H9_IDS || H5_VALIDATE
            U index=order[j]-sites;
            if(step>1&&lastSeen[index]==step-1)q.drift=std::max(q.drift,std::abs(y-previousBase[index]));
            previousBase[index]=y;lastSeen[index]=step;
#endif
            q.kindMask|=1u<<a.kind;
#if H10_FLAGS & 2
            auto& prev=last[j];
            bool hit=j<previousCount&&prev.site==&a&&prev.offset==village.used&&prev.y==y;
            prev={&a,village.used,y};
            if(hit){
                ++reused;
                village.used+=data->offsets[a.kind+1]-data->offsets[a.kind];
                if constexpr(!Stats)continue;
            }else ++rebuilt;
#else
            ++rebuilt;
#endif
            for(U k=data->offsets[a.kind];k<data->offsets[a.kind+1];k++){
                auto p=data->object[k];
#if H10_FLAGS & 2
                I i=hit?prev.offset+I(k-data->offsets[a.kind]):village.used++;
#else
                I i=village.used++;
#endif
                float x=a.x-16384+p.x*a.c-p.z*a.s,z=a.z-16384+p.z*a.c+p.x*a.s;
                // Continue the bottom wall below the cut, including sloping sites.
                float h=y+(p.y==0?-3.8f:p.y*a.scale+.35f);
#if H10_FLAGS & 2
                if(hit){
                    const auto& v=village.pos[i];const auto& t=village.uv[i];
                    assert(v.x==x&&v.y==h&&v.z==z&&v.w==1&&t.x==p.u&&t.y==p.v&&t.z==1&&t.w==1);
                }else
#endif
                {village.pos[i].set(x,h,z,1);village.uv[i].set(p.u,p.v,1,1);}
#if H9_IDS
                village.uv[i].set((8*j+4)/256.f,.5f,1,1);
#endif
                if constexpr(Stats)if(p.y==0)q.baseError=std::max(q.baseError,h-float(ahead(s,double(x)+16384,double(z)+16384)));
            }
        }
#if H10_FLAGS & 2
        previousCount=count;
#endif
        q.submitted=count;q.decor=village.used/3;
        if(count){++q.materials;q.nearest=std::sqrt(dist[0]);q.farthest=std::sqrt(dist[count-1]);}
    }
    void prepare(Shot& q,const Pilot& a,Surface& s,double dt){
        if(active&1){U t=tx::stamp();animate(q,a,s,dt);q.actorTicks=tx::stamp()-t;}
        if(active&2){U t=tx::stamp();buildings(q,s);q.objectTicks=tx::stamp()-t;}
    }
    U verify(U k)const{
        U crc=0;
        auto include=[&](auto& b){
            for(auto p:{b.pos,b.uv})crc=crc32(crc,reinterpret_cast<const Bytef*>(p),b.used*16);
            if(!(k%64))crc=crc32(crc,b.texture->core->data,262144);
        };
        if(active&1)include(actor);
        if(active&2)include(village);
        return crc;
    }
    void send(Shot& q){
        U t=tx::stamp();
        if(active&2)village.send();
        if(active&1)actor.send();
        if(active)tx::pipe.core.flushDeferred();
        q.modelSend=tx::stamp()-t;
    }
    void release(){
        if(active&2)village.release();
        if(active&1)actor.release();
    }
    U memory()const{
        auto& v=tx::view.core.gs.vram;
        U n=permanent;for(auto& block:v.liveList)n+=4*block.size;
        return n;
    }
};
#else
struct Scene {
    U reused=0,rebuilt=0,signature=0;
    U permanent=0;
    void init(const B*,U,U parts){assert(!parts);}
    void prepare(Shot&,const Pilot&,Surface&,double){}
    U verify(U)const{return 0;}
    void send(Shot&){}
    void release(){}
    U memory()const{return 0;}
};
#endif
}
