#pragma once
#include <loadfile.h>
namespace study {
constexpr double rad=.017453292519943295;
static Tyra::Pad pad;
struct Pilot {
    double x=19449.5,z=13324.25,yaw=0,pitch=16,h=2,vx=0,vz=0,previous=NAN;
    bool fly=false,back=false,admitted=false,climb=false;
    bool chase=false,fast=false,loop=false;
    double heading=0,turnTime=0;
    static constexpr double straight=3072.,total=straight*2+320.;
    double finishDistance()const{return loop?total:length();}
    void circuit(double dt){
        // The leg counter is a driver event only. No turn schedule goes to LOD.
        if(legs<2&&distance>=(legs+1)*straight){
            turnTime+=dt;yaw=180*legs+std::min(180.,120*turnTime);
            heading=yaw;nextDistance=distance;targetX=x;targetZ=z;
            if(turnTime>=1.5){turnTime=0;++legs;}
            return;
        }
        double v=fast?40.:20.;
        heading=yaw=180*legs;vx=legs==1?-v:v;
        nextDistance=std::min(distance+v*dt,legs<2?(legs+1)*straight:total);
        targetX=19449.5+(legs==1?2*straight-nextDistance:nextDistance-legs*straight);
        targetZ=13324.25;
        double ramp=std::clamp(std::min(x-19600.,22350.-x)/240.,0.,1.);
        h=10+16*ramp;pitch=18+7*ramp;
    }
    U legs=0;
    // The test driver owns the distance parameter. Only the current pose and
    // velocity cross into the planner. A rejected chord consumes no distance.
    bool course=false;
    double distance=0,nextDistance=0,targetX=0,targetZ=0;
    static constexpr double arc=48*180*rad;
    static constexpr double length(){return 640+arc;}
    static double angle(double s){return std::clamp((s-320)/48,0.,180*rad);}
    void path(U route,double dt){
        const double speed=route==11?20:route==12?40:route==14?120:76;
        const bool reverse=route==16;
        const double t=angle(distance);
        yaw=reverse?90-t/rad:t/rad;
        double rise=std::clamp(std::min(distance-160,length()-distance-160)/80,0.,1.);
        h=10+24*rise;pitch=18+14*rise;
        // Tangent is the command. Keep 20 m/s on the high side of the
        // inclusive threshold even when sin^2+cos^2 rounds just below one.
        const double v=speed==20?20.000000000001:speed;
        vx=v*std::cos(yaw*rad);vz=v*std::sin(yaw*rad);
        nextDistance=std::min(length(),distance+speed*dt);
        double a=angle(nextDistance);
        double f=std::min(320.,nextDistance)+48*std::sin(a)-std::max(0.,nextDistance-320-arc);
        double lateral=48*(1-std::cos(a));
        targetX=reverse?21371.5+lateral:19449.5+f;
        targetZ=reverse?17252.25+f:13324.25+lateral;
    }
    void start(U route){
        loop=route==17||route==18;
        course=(route>=11&&route<=14)||route==16||loop;
        fast=route==12||route==18;
        if(route>=11||!route){h=10;pitch=18;fly=true;}
        if(route==16){x=21371.5;z=17252.25;yaw=90;}
        targetX=x;targetZ=z;
        if(!route){
            SifLoadModule("rom0:SIO2MAN",0,nullptr);
            SifLoadModule("rom0:PADMAN",0,nullptr);
            pad.initOptional(0);
        }
        if(route==5){x=18172;z=15136.25;}
        if(route==6){x=18939;z=23228.25;yaw=25;}
        if(route==20){x=15377;z=16471.75;yaw=-37;h=2;pitch=16;fly=false;}
        if(route==3){x=32620;z=96;}
    }
    void drive(double dt,double f,double side,double turn,double vertical,bool toggle,bool profile,bool orbit,int rise){
        if(toggle)fly=!fly;
        if(profile)fast=!fast;
        yaw+=115*dt*turn;
        pitch=std::clamp(pitch+75*dt*vertical,-10.,65.);
        if(!orbit)heading=yaw;
        double v=(fly?(fast?40.:20.):4.)/std::max(1.,std::sqrt(f*f+side*side));
        vx=v*(f*std::cos(heading*rad)-side*std::sin(heading*rad));
        vz=v*(f*std::sin(heading*rad)+side*std::cos(heading*rad));
        if(!fly)h=std::max(2.,h-16*dt);
        else if(h<5)h=std::min(5.,h+12*dt);
        else h=std::clamp(h+dt*16*rise,5.,96.);
    }
    // Consecutive post-reveal commands through the same handler as the pad.
    // Negative steps represent held input consumed by the entry panel.
    void qualification(I step,double dt){
        if(step<0){vx=vz=0;return;}
        double forward=step<100?1.:step<155?0.:step<325?1.:step<405?0.:
            step<475?.65:step<550?0.:step<790?-1.:0.;
        double turn=step<56?1.:step>=168&&step<250?-1.:step>=605&&step<695?1.:0.;
        double look=step<24?.6:step>=220&&step<257?-.55:0.;
        int rise=step<22?-1:step>=266&&step<311?1:step>=310&&step<325?-1:0;
        drive(dt,forward,step>=198&&step<250?.35:0.,turn,look,
              step==326||step==475,step==155||step==735,true,rise);
    }
    void manual(double dt){
        pad.update();vx=vz=0;
        if(!pad.isConnected())return;
        auto& b=pad.getPressed();auto& click=pad.getClicked();
        auto axis=[](int u){return std::abs(u-128)>24?(u-128)/128.:0.;};
        auto l=pad.getLeftJoyPad(),r=pad.getRightJoyPad();
        double f=std::clamp(-axis(l.v)+!!b.DpadUp-!!b.DpadDown,-1.,1.);
        drive(dt,f,axis(l.h),axis(r.h)+!!b.DpadRight-!!b.DpadLeft,axis(r.v),
              click.Triangle,click.Square,b.L2,!!b.R1-!!b.L1);
    }
    bool control(U route,I i,double dt){
        vx=vz=0;
        if(i<0)return false;
        if(route==21){
            // External relocation inputs. The last request supersedes an
            // outstanding read. Only the current request reaches the planner.
            if(i==0||i==240||i==244){
                if(i==0){x=15377;z=16471.75;yaw=-37;}
                else if(i==240){x=32620;z=96;yaw=0;}
                else{x=21371.5;z=17252.25;yaw=90;}
                heading=yaw;previous=NAN;admitted=false;
                return true;
            }
            drive(dt,1,0,0,0,false,false,false,0);
            return false;
        }
        if(route==22){
            // Same decoded axes and edges as manual(). Approach, look off
            // heading, stop, land, walk, take off and revisit at both speeds.
            int turn=i>=120&&i<213?1:i>=213&&i<306?-1:0;
            bool move=i<340||(i>=395&&i<457)||(i>=540&&i<746);
            double f=move?(i>=540?-1.:1.):0.;
            drive(dt,f,0,turn,0,i==342||i==460,i==168||i==662,true,
                  i<24?-1:i>=470&&i<493?1:0);
            return false;
        }
        if(route==23){drive(dt,1,0,0,0,false,false,false,0);return false;}
        if(loop){circuit(dt);return false;}
        if(course){path(route,dt);heading=yaw;return false;}
        if(route==19){
            // Stop, walk while orbiting, take off, look back without turning
            // the actor, switch cruise profile, climb and return to hover.
            int sweep=(i>=60&&i<154)||(i>=240&&i<334)?1:
                      (i>=154&&i<240)||(i>=334&&i<428)?-1:0;
            drive(dt,(i>=58&&i<183)||(i>=210&&i<475),0,sweep,0,
                  i==0||i==190,i==315,true,i>=190&&i<247?1:i>=366&&i<403?-1:0);
            return false;
        }
        if(route==15){yaw=std::min(180.,yaw+120*dt);return false;}
        if(route==0){manual(dt);return false;}
        if(route==3&&i==4){
            x=19449.5;z=13324.25;previous=NAN;admitted=false;return true;
        }
        if(route==5){
            if((!back&&x>=24828)||(back&&x<=18172)){back=!back;++legs;}
            vx=back?-120:120;yaw=back?180:0;pitch=18;h=10;
        }else if(route==2||route==6||route==8||route==20){
            I t=i%800;
            h=2+std::clamp(std::min((t-40)*1.25,(700-t)*.65),0.,32.);
            pitch=14+std::min(18.,(h-2)*.7);
            double turn=std::clamp((t-345)/70.,0.,1.);
            yaw=(route==6?25.:route==20?-37.:0.)+180*turn;
            double v=t>=700?4.:76.;
            vx=v*std::cos(yaw*rad);vz=v*std::sin(yaw*rad);
        }else if(route==4){
            yaw=i<235?0:std::min(360.,(i-235)*4.);
            pitch=i<330?16:std::clamp(16.+std::min(i-330,420-i)*1.7,-28.,89.);
            vx=i<205?4:0;
        }else{
            vx=4;
            if(route==7){yaw=std::min(180.,std::max(0.,(i-120)*1.5));pitch=22;}
        }
        return false;
    }
    I policy(double oldH){
        if(h-oldH>=1)climb=true;
        else if(h-oldH<=.25)climb=false;
        return std::min({x,z,32768-x,32768-z})<384||(climb&&pitch<40)?0:9;
    }
};
// Resolve another point in the actual emitted cut, including collapsed odd
// boundary vertices. No new tile bank, publication or off-screen mesh pass.
inline void patchAt(Surface& s,double x,double z,Tile& t){
    I e=8,i,j;
    for(;;){
        i=std::min(32767,I(x))/(4<<e);j=std::min(32767,I(z))/(4<<e);
        if(s.nodeAt(e,i,j)<0)break;
        --e;
    }
    I row;bool dirty;
    auto h=s.parent(e,i,j,row,dirty);
    t.x=i*(4<<e);t.z=j*(4<<e);t.s=1<<e;
    for(I b=0;b<5;b++)for(I a=0;a<5;a++){
        auto ptr=h+b*row+a;
        float value=*ptr;
        if(e<8&&s.take<s.n){
            I px=4*(i%2)+a,pz=4*(j%2)+b;
            if((px^pz)&1){
                I u=i/2,v=j/2,r=0;
                if(px==0||px==8){u+=px?1:-1;r=row;}
                else if(pz==0||pz==8){v+=pz?1:-1;r=1;}
                if(r&&s.at(e+1,u,v)>=0&&s.nodeAt(e+1,u,v)<0)value=.5f*(ptr[-r]+ptr[r]);
            }
        }
        t.grid[5*b+a]=value;
    }
}
inline double ahead(Surface& s,double x,double z){
    Tile t;patchAt(s,x,z,t);return height(t,x,z);
}
inline double inside(double x){return std::clamp(x,0.,32768.);}
struct Contact {
    double ground,visible,nx,nz,nextGround,nextVisible,asked,moved;
    U reason;
    bool safe=false;
    void apply(Pilot& a,Surface& s,Cache& m,Planner& p,double eye,double dt,bool boost,bool staging){
        ground=m.sample(a.x,a.z);visible=a.chase?ahead(s,a.x,a.z):probe(s,a.x,a.z);
        nx=inside(a.x+dt*a.vx);nz=inside(a.z+dt*a.vz);
        if(a.course){nx=a.targetX;nz=a.targetZ;}
        asked=std::sqrt((nx-a.x)*(nx-a.x)+(nz-a.z)*(nz-a.z));moved=0;
        nextGround=m.sample(nx,nz);nextVisible=ahead(s,nx,nz);
        double err=visible-ground;
        reason=0;
        if(!std::isfinite(ground))reason|=1;
        if(std::abs(err)>.25||eye-visible<.1)reason|=2;
        if(s.extras[7]&&s.extras[15]<s.extras[14])reason|=4;
        if(!std::isfinite(nextGround)||std::abs(nextGround-nextVisible)>.25||nextGround+a.h-nextVisible<.1)reason|=8;
        if(boost){
            if(!p.updated.get(code(5,std::min(I(a.x),32767)/128,std::min(I(a.z),32767)/128),p.active)
                ||!std::isfinite(a.previous)||std::abs(err+2*(err-a.previous))>.25)reason|=16;
            for(double f:{.1,.2}){
                double x=inside(a.x+f*a.vx),z=inside(a.z+f*a.vz),y=m.sample(x,z);
                if(!std::isfinite(y)||std::abs(ahead(s,x,z)-y)>.25)reason|=32;
            }
        }
        a.previous=err;
        // Bit 16 remains the admission gate. Keep the physical outcome
        // separately so the first safe contact is observable before reveal.
        safe=!reason;
        if(staging&&safe&&asked)reason=16;
        if(!reason){a.x=nx;a.z=nz;moved=asked;a.admitted=true;}
        if(!reason&&a.course)a.distance=a.nextDistance;
    }
};
}
