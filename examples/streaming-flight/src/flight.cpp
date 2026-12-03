#include "flight.hpp"
#include "flight_sweep.hpp"
#include "stream_pages.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <vector>

namespace flight {
namespace {
constexpr float Pi=3.14159265f, Clearance=1.6f, StopAccel=38.f;
constexpr float Edge=4095.f;
constexpr float FreeLookYaw=Pi, FreeLookPitch=.95f, FreeLookResponse=8.f,
                ThrottleAccel=24.f;
struct Way { float x,y,z,yaw,pitch; };
std::vector<Way> route;
float interval=.125f;
State craft;
float heightEnvelope=0, liftVelocity=0;
float freeLookYaw=0, freeLookPitch=0;
bool fixedCamera=false;
bool auditCamera=false;
unsigned pilotIndex=0;
float axis(unsigned raw) {
  const float v=(int(raw)-127.5f)/127.5f;
  return std::copysign(std::max(0.f,(std::fabs(v)-.10f)/.90f),v);
}
float triggerPressure(const Tyra::Pad& pad, bool r2) {
  const auto& buttons=pad.getPressed();
  const bool held=r2?bool(buttons.R2):bool(buttons.L2);
  if(!held) return 0;
  // A virtual/keyboard pad has no pressure byte. Treat that input as a full
  // press while retaining the DualShock's analog trigger range when present.
  const auto& raw=pad.rawButtons();
  const unsigned pressure=r2?raw.r2_p:raw.l2_p;
  return pressure?std::clamp(float(pressure)/255.f,0.f,1.f):1.f;
}
float approach(float x,float target,float step) {return x+std::clamp(target-x,-step,step);}
float smooth(float a,float b,float t) {return a+(b-a)*t*t*(3-2*t);}
float cap(float agl) {
  constexpr float h[]={10,30,100,220,350}, speed[]={15,30,60,120,200};
  for(unsigned i=1;i<5;++i) if(agl<h[i]) return smooth(speed[i-1],speed[i],std::clamp((agl-h[i-1])/(h[i]-h[i-1]),0.f,1.f));
  return 200;
}
float angleDelta(float a,float b) {return std::remainder(b-a,2*Pi);}
Way pose(float time) {
  const float frame=std::fmod(std::max(0.f,time),routeDuration())/interval;
  const auto i=std::min(unsigned(frame),unsigned(route.size()-2));
  const Way a=route[i],b=route[i+1];const float t=frame-i;
  return {a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t,
          a.yaw+t*angleDelta(a.yaw,b.yaw),a.pitch+(b.pitch-a.pitch)*t};
}
// A replay independent of DVD timing. At 1290 m even the world's highest
// source sample is outside the 288 m band. At 1990 m all roots are outside
// the 1024 m split. The same 960 m course is flown at both speeds.
Way auditPose(int trial,float t) {
  const float high=trial==5 ? 1990.f : 1290.f;
  float x=640.f,y=high,yaw=Pi*.5f;
  if (t>=16.f && t<20.f) yaw+=2.f*Pi*((t-16.f)/4.f);
  if (t>=20.f && t<44.f) {
    const float pass=std::fmod(t-20.f,12.f);
    x+=160.f*(pass<=6.f ? pass : 12.f-pass);
  } else if (t>=44.f && t<68.f) {
    x+=40.f*(t-44.f);
  } else if (t>=68.f) {
    x=1600.f;
    if (t<78.f) {
      const float pass=std::fmod(t-68.f,2.f);
      x-=12.f*(pass<=1.f ? pass : 2.f-pass);
    } else {
      // The exact baked height at (1600,-1536) is 667.234 m.
      y=high+(672.234f-high)*std::min(1.f,(t-78.f)/8.f);
    }
  }
  return Way{x,y,-1536.f,yaw,0.f};
}

float groundEstimate(float x,float z,bool& exact) {
  float h;exact=streaming::exactGround(x,z,h);
  return exact?h:streaming::coarseGround(x,z);
}
void followRoute(float time,float& turn,float& pitchInput,float& pedal,float& lift) {
  const auto& s=craft;
  if(time<3.f) {turn=pitchInput=pedal=lift=0;return;}
  const unsigned length=unsigned(route.size()-1);
  // Follow the route by position. A late DVD page or a brake manoeuvre
  // cannot advance the target through a mountain on the other side.
  auto horizontalError=[&](unsigned i) {
    const auto& p=route[i%length];const float dx=p.x-s.x,dz=p.z-s.z;
    return dx*dx+dz*dz;
  };
  float best=horizontalError(pilotIndex);
  unsigned nearest=pilotIndex;
  for(unsigned j=1;j<=48;++j) {
    const float d=horizontalError(pilotIndex+j);
    if(d<=best) {best=d;nearest=pilotIndex+j;}
  }
  pilotIndex=nearest%length;
  const auto& here=route[pilotIndex];
  unsigned ahead=pilotIndex;
  float arc=0;
  const float lookDistance=std::clamp(7.f+.75f*s.speed,9.f,155.f);
  for(unsigned j=0;j<90 && arc<lookDistance;++j) {
    const auto& a=route[ahead%length];const auto& b=route[(ahead+1)%length];
    arc+=std::hypot(b.x-a.x,b.z-a.z);++ahead;
  }
  const Way& goal=route[ahead%length];
  const float dx=goal.x-s.x,dz=goal.z-s.z,dy=goal.y-s.y;
  const float headingError=angleDelta(s.yaw,std::atan2(dx,dz));
  turn=std::clamp(headingError*2.7f,-1.f,1.f);
  const float desiredPitch=std::clamp(std::atan2(dy,std::max(3.f,std::hypot(dx,dz))),-1.f,1.f);
  pitchInput=std::clamp((desiredPitch-s.pitch)*3.f,-1.f,1.f);
  const auto& next=route[(pilotIndex+1)%length];
  const float reference=std::hypot(std::hypot(next.x-here.x,next.z-here.z),next.y-here.y)/interval;
  const float turnCap=std::max(.22f,std::cos(headingError));
  pedal=std::clamp(std::max(8.f,reference)*turnCap/std::max(15.f,cap(s.agl)),0.f,1.f);
  lift=std::clamp((here.y-s.y)*.18f,-1.f,1.f);
  if(s.contact || s.held) lift=1.f;
}
void step(const Tyra::Pad& pad,float dt,int trial,float t) {
  auto& s=craft;
  const auto& left=pad.getLeftJoyPad();const auto& right=pad.getRightJoyPad();
  const auto& buttons=pad.getPressed();
  float turn=0,elevator=0,bank=0,pedal=0,brake=0,lift=0;
  if(trial==0) {
    turn=axis(left.h);elevator=-axis(left.v);bank=turn;
    pedal=triggerPressure(pad,true);
    brake=triggerPressure(pad,false);
    lift=float(bool(buttons.Cross))-float(bool(buttons.Square));
    const float lookYaw=axis(right.h)*FreeLookYaw;
    const float lookPitch=-axis(right.v)*FreeLookPitch;
    freeLookYaw=approach(freeLookYaw,lookYaw,FreeLookResponse*dt);
    freeLookPitch=approach(freeLookPitch,lookPitch,FreeLookResponse*dt);
  } else if(trial==2) {
    followRoute(t,turn,elevator,pedal,lift);
  }
  s.roll=approach(s.roll,-.85f*std::clamp(bank+.45f*turn,-1.f,1.f),1.8f*dt);
  s.yaw+=(turn*1.35f-.48f*s.roll)*dt;
  s.pitch=std::clamp(s.pitch+elevator*1.f*dt,-1.16f,1.16f);
  if(trial==1 || auditCamera) {
    const Way point=auditCamera?auditPose(trial,t):pose(t);
    const Way future=auditCamera?auditPose(trial,t+.125f):pose(t+.125f);
    s.x=point.x;s.y=point.y;s.z=point.z;s.yaw=point.yaw;s.pitch=point.pitch;
    s.vx=(future.x-s.x)*8;s.vy=(future.y-s.y)*8;s.vz=(future.z-s.z)*8;
    s.speed=std::sqrt(s.vx*s.vx+s.vy*s.vy+s.vz*s.vz);
  }
  const float roof=streaming::ceiling(s.x-1,s.z-1,s.x+1,s.z+1);
  if(s.y<roof+55) {streaming::requestGround(s.x,s.z,0,true);++s.fineRequests;}
  const float terrain=groundEstimate(s.x,s.z,s.exact);
  s.agl=s.y-terrain;
  // A 2 m deadband suppresses throttle oscillations over small ripples.
  heightEnvelope=std::clamp(heightEnvelope,s.agl-2.f,s.agl+2.f);
  float limit=cap(heightEnvelope);
  const float nominal=pedal*limit;
  const float horizontal=std::hypot(s.vx,s.vz);
  const float ux=horizontal>1?s.vx/horizontal:std::sin(s.yaw);
  const float uz=horizontal>1?s.vz/horizontal:std::cos(s.yaw);
  const float slope=s.vy/std::max(1.f,horizontal);
  // One second for request/seek/decode plus distance to brake to low flight.
  const float v=std::max(s.speed,nominal);
  s.brakeDistance=v+std::max(0.f,v*v-15.f*15.f)/(2*StopAccel)+12.f;
  s.dataLimited=false;
  for(float near=0;near<s.brakeDistance;) {
    const float far=std::min(s.brakeDistance,near+24.f);
    const float ax=s.x+ux*near,az=s.z+uz*near,bx=s.x+ux*far,bz=s.z+uz*far;
    const float maxH=streaming::ceiling(std::min(ax,bx)-2,std::min(az,bz)-2,
                                       std::max(ax,bx)+2,std::max(az,bz)+2);
    const float low=std::min(s.y+slope*near,s.y+slope*far);
    if(low<maxH+55.f) {
      // Both endpoints and the midpoint cover a 24 m interval on the 32 m page grid.
      for(float f:{0.f,.5f,1.f}) {
        streaming::requestGround(ax+f*(bx-ax),az+f*(bz-az),near<18?0:2,near<18);
        ++s.fineRequests;
      }
      const float d=std::max(0.f,near-6.f);
      float localH;
      const bool ready=streaming::exactGround(bx,bz,localH);
      const float target=ready?cap(low-localH):15.f;
      const float allowed=std::sqrt(target*target+2*StopAccel*d);
      if(!ready && allowed<limit) s.dataLimited=true;
      limit=std::min(limit,allowed);
    }
    near=far;
  }
  s.speedLimit=limit;s.wanted=s.speed;s.throttle=pedal;s.held=false;s.contact=false;
  if(trial==1 || auditCamera) return;
  float target=std::min(s.speed,limit);
  float acceleration=StopAccel;
  if(trial==2) {
    target=pedal*limit;
    if(target>s.speed) acceleration=ThrottleAccel;
  } else if(brake>0) {
    target=0;
    if(s.speed<=limit) acceleration=StopAccel*brake;
  } else if(pedal>0) {
    target=limit;
    if(target>s.speed) acceleration=ThrottleAccel*pedal;
  }
  s.wanted=trial==2?nominal:target;
  s.speed=approach(s.speed,target,acceleration*dt);
  const float cosPitch=std::cos(s.pitch);
  liftVelocity=approach(liftVelocity,lift*28.f,45.f*dt);
  s.vx=std::sin(s.yaw)*cosPitch*s.speed;s.vz=std::cos(s.yaw)*cosPitch*s.speed;
  s.vy=std::sin(s.pitch)*s.speed+liftVelocity;
  const float nx=std::clamp(s.x+s.vx*dt,-Edge,Edge),nz=std::clamp(s.z+s.vz*dt,-Edge,Edge);
  const float ny=std::min(3000.f,s.y+s.vy*dt);
  const float upper=streaming::ceiling(std::min(s.x,nx),std::min(s.z,nz),std::max(s.x,nx),std::max(s.z,nz));
  float fraction=1;
  if(std::min(s.y,ny)<upper+Clearance) {
    streaming::requestGround(nx,nz,0,true);
    ++s.fineRequests;
    bool missing=false;float minimum=1e6f;
    fraction=firstContact(s.x,s.z,s.y,nx,nz,ny,streaming::exactGround,missing,minimum);
    s.held=missing;s.contact=!missing&&fraction<1;
    if(missing) streaming::worldCache()->noteLate();
    if(fraction<1) {
      s.speed=0;liftVelocity=std::max(0.f,liftVelocity);
      s.vx=s.vz=0;s.vy=std::max(0.f,s.vy);
    }
  }
  s.x+=(nx-s.x)*fraction;s.z+=(nz-s.z)*fraction;
  s.y+=(ny-s.y)*(s.held&&ny>s.y?1.f:fraction);
  float floor;
  if(streaming::exactGround(s.x,s.z,floor)) {
    s.y=std::max(s.y,floor+Clearance);
    s.minimumClearance=std::min(s.minimumClearance,s.y-floor);
  }
}
}
bool initialise() {
  FILE* f=std::fopen(Tyra::FileUtils::fromCwd("flight/route.bin").c_str(),"rb");
  if(!f) return false;
  unsigned hdr[3]={};bool ok=std::fread(hdr,sizeof(hdr),1,f)==1&&hdr[0]==0x31545246&&hdr[1]>=2&&hdr[1]<65536&&hdr[2]==8;
  if(ok) {route.resize(hdr[1]);ok=std::fread(route.data(),sizeof(Way),route.size(),f)==route.size();}
  std::fclose(f);if(ok) restart();return ok;
}
void restart() {
  craft=State{};const Way p=route.front();craft.x=p.x;craft.y=p.y;craft.z=p.z;craft.yaw=p.yaw;craft.pitch=p.pitch;
  heightEnvelope=0;liftVelocity=0;freeLookYaw=freeLookPitch=0;pilotIndex=0;
}
float routeDuration() {return (route.size()-1)*interval;}
const State& state() {return craft;}
void update(Tyra::Pad& pad,float seconds,int trial,float t) {
  auditCamera=trial==4 || trial==5;
  fixedCamera=trial==1 || auditCamera;
  craft.fineRequests=0;
  // Substeps bound angular change and collision work even on an unusually long frame.
  if(fixedCamera || seconds<=0) {step(pad,seconds,trial,t);return;}
  while(seconds>0.f) {const float dt=std::min(1.f/60,seconds);step(pad,dt,trial,t);seconds-=dt;}
}
void camera(Tyra::Vec4& eye,Tyra::Vec4& at) {
  const auto& s=craft;
  if(auditCamera) {
    // Rotation changes the view direction without moving the optical centre.
    // Shallow the pitch for the final 5 m AGL view of the slope.
    const float pitch=-.07f-.72f*std::clamp((s.y-675.f)/180.f,0.f,1.f);
    eye.set(s.x-8.f,s.y+3.f,s.z,1);
    at.set(eye.x+32.f*std::sin(s.yaw)*std::cos(pitch),
           eye.y+32.f*std::sin(pitch),
           eye.z+32.f*std::cos(s.yaw)*std::cos(pitch),1);
    return;
  }
  const float yaw=fixedCamera?s.yaw:s.yaw+freeLookYaw;
  const float pitch=fixedCamera?s.pitch:std::clamp(s.pitch+freeLookPitch,-1.25f,1.25f);
  const float fx=std::sin(yaw)*std::cos(pitch),fy=std::sin(pitch),fz=std::cos(yaw)*std::cos(pitch);
  eye.set(s.x-9*fx,s.y+3.3f-9*fy,s.z-9*fz,1);
  float h;if(!fixedCamera && streaming::exactGround(eye.x,eye.z,h)) eye.y=std::max(eye.y,h+1.5f);
  at.set(s.x+8*fx,s.y+.65f+8*fy,s.z+8*fz,1);
}
}
