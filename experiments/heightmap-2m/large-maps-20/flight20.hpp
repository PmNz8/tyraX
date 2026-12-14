#pragma once
#include <algorithm>
#include <cmath>

// Motion is expressed in metres, degrees and seconds. Positive bank is a
// right turn. Nose pitch is positive up, camera pitch is positive down.
namespace flight20 {
constexpr float Rad=.017453292519943295f;
constexpr float Tau=6.28318530718f;
constexpr float Floor=5.f,Ceiling=96.f;
inline float unit(float x){return std::clamp(x,0.f,1.f);}
inline float ease(float x){x=unit(x);return x*x*(3.f-2.f*x);}
inline float range(float x,float low,float high){return ease((x-low)/(high-low));}
inline float lerp(float a,float b,float w){return a+(b-a)*w;}
inline float approach(float x,float target,float step){return x+std::clamp(target-x,-step,step);}
inline float lag(float x,float target,float dt,float time){
    return lerp(x,target,dt/(time+dt));
}
inline float axis(int raw,bool linear=false){
    int d=raw-128;
    float t=unit((float(std::abs(d))-22.f)/(d>=0?105.f:106.f));
    return (d<0?-1.f:1.f)*t*(linear?1.f:.68f+.32f*t);
}
struct Stick {
    float roll=0,pull=0,look=0,tilt=0,trim=0;
    bool power=false,brake=false,toggle=false;
};
enum Mode { Walk, Launch, Hover, Drive, Glide, Dive, Climb, Brake, Land };
struct Tune {
    float thrust=10.25f,drag=.00106f,coast=.91f,turn=1.f,inertia=.92f;
    float sink=34.f,lift=19.f,spread=4.f,zoom=.45f;
};
struct Ride {
    Tune tune;
    bool active=false,landing=false,launch=false;
    float speed=0,rise=0,bank=0,nose=0,track=0,course=0,heading=0;
    float wheel=0,braking=0,motor=0,pulse=0,phase=.06f,airMix=1,cruise=0,flap=1;
    float liftoff=0,clock=0,rate=.135f,stepS=0,side=0,terrain=0,relief=0;
    float orbit=0,tilt=0,pan=0,tiltRate=0,trail=0,viewPitch=18;
    float fov=60,boom=9.6f,bob=0,height=10,lensSpeed=0;
    double tangent=.5773502691896258;
    Mode mode=Hover;
    void start(float yaw,float height,float initial=0){
        active=true;heading=course=yaw;speed=initial;this->height=height;
        mode=height<=2.f?Walk:initial>5.f?Glide:Hover;
        airMix=mode==Walk?0.f:1.f;cruise=range(initial,2,10);flap=1.f-cruise;
    }
    void look(const Stick& u,float dt,float height){
        // Stick displacement selects a fixed offset from the chase view.
        // Bound travel on large changes and stop exactly at the target.
        auto follow=[dt](float& angle,float& velocity,float target,float limit){
            float delta=target-angle;
            float rate=std::clamp(delta*7.5f,-limit,limit);
            velocity=lag(velocity,rate,dt,.04f);
            float step=velocity*dt;
            if(delta==0 || (delta*step>=0 && std::abs(step)>=std::abs(delta)) ||
               (std::abs(delta)<.03f && std::abs(velocity)<.4f)){
                angle=target;velocity=0;
            }else if(delta*step>0)angle+=step;
        };
        follow(orbit,pan,178.f*u.look,174.f);
        follow(tilt,tiltRate,u.tilt*(u.tilt<0?36.f:49.f),105.f);
        // A little horizontal lag conveys the turn without banking the horizon.
        trail=lag(trail,-.105f*wheel,dt,.13f);
        float high=range(height,5,14);
        float tiltBase=lerp(16.f,18.f,airMix)-4.f*range(speed,10,40);
        float chase=tiltBase-std::clamp(nose*(.45f+.24f*high),-31.f,18.f);
        viewPitch=lag(viewPitch,lerp(chase,17.f,range(std::abs(orbit),15,92)),dt,.17f);
        lensSpeed=lag(lensSpeed,speed,dt,.30f);
        if(std::abs(lensSpeed-speed)<.015f)lensSpeed=speed;
        float wind=range(lensSpeed,0,40);
        fov=60.f+tune.spread*wind;
        tangent=fov==60.f?.5773502691896258:double(tanf(.5f*fov*Rad));
        boom=9.6f*lerp(1.f,.57735027f/float(tangent),tune.zoom);
        bob=lag(bob,.064f*(pulse-.32f)*flap*airMix,dt,.095f);
    }
    float cameraPitch(double x,double z)const{
        float base=std::clamp(viewPitch+tilt,-10.f,65.f);
        // Keep the entire arm inside the finite world. Clamping only the
        // eye makes the dragon fill the screen when turning back inland.
        float edge=float(std::min({x,z,32768.-x,32768.-z}));
        return lerp(base,89.8f,ease(1.f-edge/21.f));
    }
    void ground(const Stick& u,float dt,float& h){
        wheel=lag(wheel,u.brake?0.f:u.roll*100.f,dt,.095f);
        course=heading+=wheel*dt;
        stepS=approach(stepS,-u.pull*4.f,dt*15.f);
        side=approach(side,u.brake?4.f*u.roll:0.f,dt*15.f);
        float len=sqrtf(stepS*stepS+side*side);
        if(len>4){stepS*=4/len;side*=4/len;len=4;}
        speed=len;rise=0;
        bank=lag(bank,0,dt,.13f);nose=lag(nose,0,dt,.13f);
        h=2;airMix=approach(airMix,0,dt*3.2f);
        rate=0;
    }
    void advance(const Stick& u,float dt,float& h,bool tired){
        clock+=dt;if(clock>=120.f)clock-=120.f;
        if(u.toggle){
            if(mode==Walk){
                launch=true;liftoff=0;landing=false;
                phase=.015f;motor=0;speed=std::max(0.f,stepS);stepS=side=0;
            }else if(landing){
                landing=false;
                if(h<Floor){launch=true;liftoff=.32f;}
            }else{launch=false;landing=true;}
        }
        if(mode==Walk&&!launch){ground(u,dt,h);return;}
        const float mass=tune.inertia;
        if(launch)liftoff+=dt;
        float lifting=launch?range(liftoff,.22f,.48f):1.f;
        bool brakingNow=landing||u.brake;
        braking=lag(braking,brakingNow?1.f:0.f,dt,.105f);
        float active=u.power&&!brakingNow?lifting:0;
        motor=lag(motor,active,dt,active>.5f?.105f:.14f);
        // Kinematics and the skinned wing pose use this very same phase.
        float hz=lerp(1.20f,1.04f,cruise)+.18f*motor;
        // A new stroke from a long glide begins on the recovery arc.
        if(active>.5f&&flap<.15f&&motor<.20f)phase=.94f;
        phase+=dt*hz;if(phase>=1)phase-=1;
        float t=unit((phase-.21f)/.50f);
        pulse=16*t*t*(1-t)*(1-t);
        float downbeat=pulse*3.75f; // Integral of the pulse over a cycle is 4/15.
        float oldSpeed=speed;
        float headroom=range(h,Floor,Floor+16);
        float push=landing||launch?0.f:u.pull;
        float demand=push*(push<0?lerp(11.f,tune.sink,range(speed,0,30)):
                          lerp(6.f,tune.lift,range(speed,2,32)));
        demand+=u.trim*14.f;
        demand=std::clamp(demand,-tune.sink,tired?5.f:tune.lift);
        if(landing)demand=-std::min(16.f,(h-2.f)*2.5f+.36f);
        if(launch)demand=6.7f*lifting;
        // Brake before the floor. Leave enough distance for the complete
        // downstroke while the dive smoothly rounds out into level flight.
        float low=landing?std::min(h,2.f+3.f*range(speed,1,7)):launch?2.f:Floor;
        float room=std::max(0.f,h-low);
        float fall=std::min(room*(landing?5.f:2.85f),sqrtf(2*26.f*room));
        float top=std::max(0.f,Ceiling-h);
        float up=std::min(top*2.8f,sqrtf(2*22.f*top));
        rise=lag(rise,std::clamp(demand,-fall,up),dt,.235f*mass);
        rise=std::clamp(rise,-fall,up);
        float dive=std::max(0.f,-rise),climb=std::max(0.f,rise);
        float thrust=tune.thrust*(1.f-.69f*range(speed,5,43));
        float drive=motor*thrust*(.25f+.75f*downbeat);
        float drag=tune.coast+tune.drag*speed*speed+.34f*std::abs(bank)/50;
        float trade=landing||launch?0.f:dive*.25f-climb*.36f*range(speed,2,13);
        float brake=braking*(9.f+.37f*speed);
        if(tired){
            drive*=.64f*(1.f-range(speed,8,11));
            brake+=std::min(6.f,std::max(0.f,speed-10.5f)*2.f);
        }
        speed+=dt*(drive+trade-drag-brake);
        speed=std::clamp(speed,0.f,39.99995f);
        if(tired&&oldSpeed<=11.f)speed=std::min(11.f,speed);
        if(tired&&oldSpeed>11.f)speed=std::min(std::max(11.f,oldSpeed-dt*4.f),speed);
        float moving=range(speed,1,12);
        float lean=lerp(14.f,48.f,moving);
        float turnStick=u.roll*(landing?.44f:1.f)*lifting;
        float targetBank=turnStick*lean;
        bool level=std::abs(targetBank)<std::abs(bank)||bank*targetBank<0;
        bank=lag(bank,targetBank,dt,(level?.105f+.052f*moving:.18f+.105f*moving)*mass);
        float turnRate=lerp(88.f,34.f,range(speed,0,40))*tune.turn;
        wheel=lag(wheel,turnRate*std::clamp(bank/lean,-1.f,1.f),dt,.077f*mass);
        heading+=wheel*dt;
        course=lag(course,heading,dt,(.04f+.16f*moving)*mass);
        if(std::abs(heading)>720){float wrap=heading>0?720.f:-720.f;heading-=wrap;course-=wrap;}
        track=atan2f(rise,std::max(11.f,speed))/Rad;
        float pose=std::clamp(track,-49.f,34.f)+braking*10.f*moving;
        if(launch)pose=13.f*lifting;
        if(landing)pose=lerp(std::max(-14.f,pose),8.f*airMix,1.f-headroom);
        nose=lag(nose,pose,dt,.155f*mass);
        h=std::clamp(h+dt*rise,low,Ceiling);
        if(launch&&h>=Floor){launch=false;h=std::max(h,Floor);}
        cruise=lag(cruise,range(speed,2,11),dt,.22f);
        float striking=std::max({motor,1.f-range(speed,2,9),braking,unit(climb*.042f)});
        flap=lag(flap,striking,dt,striking>flap?.105f:.24f);
        float prepared=launch?range(liftoff,0,.33f):landing?range(h,2.08f,4.65f):1.f;
        airMix=approach(airMix,prepared,dt*3.4f);
        if(landing&&h<=2.075f&&speed<.1f){
            h=2;mode=Walk;stepS=0;landing=false;
            speed=rise=wheel=bank=nose=motor=braking=airMix=0;
        }else mode=landing?Land:launch?Launch:u.brake&&speed>.25f?Brake:
                   rise<-3?Dive:rise>3?Climb:u.power?Drive:speed>2?Glide:Hover;
        rate=mode==Walk?0.f:lerp(.14f,.042f,cruise)+.40f*motor*(.58f+.42f*downbeat)
              +.019f*climb+.065f*braking*moving+(launch?.20f:0.f);
    }
    // Regression-only tours prescribe the actual pose and view. Route 29
    // and ordinary controller play always integrate the complete dynamics.
#if H19_TRACE
    template<class P> void reference(const P& p,float dt){
        if(active)return;
        speed=sqrtf(float(p.vx*p.vx+p.vz*p.vz));stepS=speed;
        height=float(p.h);heading=float(p.heading);
        phase+=dt*1.16f;if(phase>=1)phase-=1;
        clock+=dt;cruise=range(speed,2,11);
        airMix=range(height,2.f,5.f);
        mode=!p.fly?Walk:speed<2?Hover:Drive;
        pulse=16*phase*phase*(1-phase)*(1-phase);
    }
#endif
    template<class P> void step(P& p,const Stick& input,double seconds,bool tired){
        float h=float(p.h);
        // Above treetop level carry altitude through terrain undulations.
        // At low altitude regain the original ground-following envelope.
        float hold=range(h,6,24);
        if(!landing&&!launch&&mode!=Walk)h=std::clamp(h-terrain*hold,Floor,Ceiling);
        terrain=0;
        float dt=std::clamp(float(seconds),.0001f,.10f);
        bool edge=input.toggle;
        for(float left=dt;left>.00001f;){
            float d=std::min(.020f,left);left-=d;
            Stick u=input;u.toggle=edge;edge=false;
            advance(u,d,h,tired);
        }
        look(input,dt,h);height=h;
        p.heading=heading;p.yaw=heading+trail+orbit;
        p.pitch=std::clamp(viewPitch+tilt,-10.f,65.f);
        p.h=h;p.fly=mode!=Walk;p.fast=speed>=30.f;
        float v=p.fly?speed:stepS;
        float c=cosf(course*Rad),s=sinf(course*Rad);
        p.vx=v*c-side*s;p.vz=v*s+side*c;
    }
};
static Ride ride;
}
