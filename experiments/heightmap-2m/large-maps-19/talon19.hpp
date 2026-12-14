#pragma once
extern "C" const unsigned char wild19[];
asm(".section .rodata\n.balign 64\n.global wild19\nwild19:\n.incbin \"wild.bin\"\n.previous");
namespace hunt19 {
using namespace study;
#include "birds19.inc"
#include "wildlife19.inc"
struct Focus {
    U id=0;
    I kind=-1,biome=-1;
    float range=999,dx=0,dz=0,dy=0;
    bool ready=false,onScreen=false;
    I u=0,v=0;
};
#include "panel19.inc"

struct Animal {
    Den* home;
    Pose pose;
    float depth,slopeX,slopeZ;
};
struct Game {
    Wild population;
    Mesh mesh;
    Panel panel;
    Focus focus;
    U now=0,caught=0,hit=0,drawn=0,active=0,sky=0,mask=0;
    U cpu=0,draw=0,unknown=0;
    bool resting=false,signal=false;
    float energy=72.f,fraction=0;
    I cooldown=0,queue=0,feedback=0,miss=0,gain=0,trophy=-1;
    Animal visible[32];
    I count=0;
    void clockStep(const Pilot& a,float dt,bool action){
        // Keep fractional ticks across refreshes. Do not charge loading panels.
        dt=std::clamp(dt,0.f,.25f);
        fraction+=dt*Tick;
        I ticks=I(fraction);fraction-=ticks;now+=ticks;
        cooldown=std::max(0,cooldown-ticks);
        feedback=std::max(0,feedback-ticks);
        miss=std::max(0,miss-ticks);
        if(queue){
            queue=std::max(0,queue-ticks);
            if(!queue)miss=550;
        }
        if(action&&!cooldown)queue=320;
        if(a.fly){
            float rate=(a.vx*a.vx+a.vz*a.vz<1.)?.135f:(a.fast&&!tired19)?.61f:.345f;
            energy=std::max(0.f,energy-dt*rate);
            if(energy<=0)tired19=true;
        }else if(a.h<2.1&&energy<22.f){
            energy=std::min(22.f,energy+dt*2.6f);
        }
        if(energy>=10.f)tired19=false;
    }
    static void ground(Surface& surf,Pose& p,float& sx,float& sz){
        // The same collapsed edge triangles used for dragon support. Never
        // read a missing L0 cache slot or interpolate between two LOD states.
        Tile t;patchAt(surf,p.x,p.z,t);
        float step=1.f/t.s;
        float u=(p.x-t.x)*step,v=(p.z-t.z)*step;
        I i=std::min(3,I(u)),j=std::min(3,I(v));u-=i;v-=j;
        const float* h=t.grid+5*j+i;
        if(u+v<=1.f){
            sx=h[1]-h[0];sz=h[5]-h[0];p.y=h[0]+u*sx+v*sz;
        }else{
            sx=h[6]-h[5];sz=h[6]-h[1];p.y=h[6]+(u-1)*sx+(v-1)*sz;
        }
        sx=std::clamp(sx*step,-.5f,.5f);sz=std::clamp(sz*step,-.5f,.5f);
    }
    void visit(Den& home,Surface& surf,float px,float py,float pz,U prior,float& best){
        bool air=home.kind>=Gull;
        float hx=home.x-px,hz=home.z-pz;
        float radius=home.radius>20?148.f:air?121.f:66.f;
        if(hx*hx+hz*hz>radius*radius)return;
        float dy=home.y-py;
        if(!air&&std::abs(dy)>64.f)return;
        // Most neighbours are not visible. Avoid trigonometry and terrain
        // sampling on the far side of the camera, retaining every close catch.
        if(hx*hx+hz*hz>=(home.radius+10.f)*(home.radius+10.f)){
            float x=home.x-mesh.x,y=home.y-mesh.y,z=home.z-mesh.z;
            float margin=home.radius*1.22f+(air?4.f:8.f);
            for(const auto& plane:surf.clip.p)
                if(plane.x*x+plane.y*y+plane.z*z<-margin)return;
        }
        Pose m;m.move(home,now);
        float dx=m.x-px,dz=m.z-pz;
        float extent=home.radius>20?116.f:air?102.f:home.kind==Boar?59.f:49.f;
        float hor=dx*dx+dz*dz;
        if(hor+dy*dy>(extent+4.f)*(extent+4.f))return;
        ++active;
        float sx=0,sz=0;
        if(!air)ground(surf,m,sx,sz);
        dy=m.y-py+(air?0.f:home.kind==Boar?.56f:.38f);
        float dist=hor+dy*dy;
        if(dist>extent*extent)return;
        const float reach=air?9.8f:8.6f;
        bool inRange=dist<=reach*reach;
        Screen pt=mesh.project(m.x-mesh.x,m.y-mesh.y+(air?0.f:1.f),m.z-mesh.z);
        bool inView=pt.w>.8f&&std::abs(pt.x)<3584.f*pt.w&&std::abs(pt.y)<3584.f*pt.w;
        bool discover=inView&&dist<(air?64.f*64.f:43.f*43.f);
        if(inRange||discover){
            float weight=dist+(!inRange?500.f:0.f)+(inView?0.f:10.f);
            if(home.id==prior)weight*=.73f;
            if(weight<best){
                best=weight;
                focus={home.id,home.kind,home.biome,sqrtf(dist),dx,dz,dy,inRange&&!cooldown,inView};
                float w=16.f*std::max(.65f,pt.w);
                focus.u=std::clamp(224+I(pt.x/w),16,432);
                focus.v=pt.w<=.65f?428:std::clamp(224+I(pt.y/w),12,430);
            }
        }
        if(pt.w<.5f||std::abs(pt.x)>3584.f*pt.w+17400.f||std::abs(pt.y)>3584.f*pt.w+17400.f)return;
        // Stabilize priority by actual depth. Only distant animals may lose
        // their mesh if the finite triangle stream fills up.
        if(count==I(std::size(visible)))return;
        I at=count++;
        while(at>0&&visible[at-1].depth>pt.w){visible[at]=visible[at-1];--at;}
        visible[at]={&home,m,pt.w,sx,sz};
    }
    void prepare(const Pilot& a,const Shot& shot,Surface& surf,const Cache& media,float dt,bool action){
        U begin=tx::stamp();
        clockStep(a,dt,action);
        resting=!a.fly&&a.h<=2.1&&energy<22;
        bool previous=focus.ready;
        U prior=focus.id;
        focus={};hit=drawn=active=sky=mask=0;count=0;
        population.missing=0;
        mesh.begin(surf);
        float px=float(shot.px),pz=float(shot.pz),py=shot.actorY;
        float best=1.e9f;
        for(I air=0;air<=2;air++){
            I cell=Wild::G<<air,reach=air==2?1:2;
            I x=std::min(I(px)/cell,32768/cell-1),z=std::min(I(pz)/cell,32768/cell-1);
            for(I j=std::max(0,z-reach);j<=std::min(32768/cell-1,z+reach);j++)
                for(I i=std::max(0,x-reach);i<=std::min(32768/cell-1,x+reach);i++){
                    auto* den=population.get(media,i,j,air,now);
                    if(den)visit(*den,surf,px,py,pz,prior,best);
                }
        }
        unknown=population.missing;
        if(queue&&focus.ready){
            panel.impact(focus);
            trophy=focus.kind;
            float priorEnergy=energy;
            constexpr float meal[]={24,42,26,32};
            energy=std::min(100.f,energy+meal[trophy]);
            gain=I(energy+.5f)-I(priorEnergy+.5f);
            tired19=false;
            population.consume(focus.id,now);
            ++caught;hit=focus.id;feedback=1390;cooldown=Tick;queue=miss=0;
            focus.ready=false;
        }
        for(I j=0;j<count;j++){
            const auto& v=visible[j];
            if(v.home->id==hit)continue;
            if(mesh.animal(*v.home,v.pose,v.depth,v.slopeX,v.slopeZ)){
                ++drawn;sky+=v.home->kind>=Gull;mask|=1u<<v.home->kind;
            }
        }
        signal=focus.ready&&!previous;
        cpu=tx::stamp()-begin;
    }
    void bodies(){
        U stamp=tx::stamp();
        mesh.submit();
        draw=tx::stamp()-stamp;
    }
    void instrument(){
        U stamp=tx::stamp();
        panel.paint(energy,tired19,resting,hit?Focus{}:focus,now,caught,gain,trophy,feedback,miss>0);
        draw+=tx::stamp()-stamp;
    }
};
static Game game;
#if H19_TRACE
#include "test19.inc"
#endif
}
