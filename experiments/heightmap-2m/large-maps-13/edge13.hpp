#pragma once
#include "sites13.hpp"
namespace study {
// Diagnostic input follows declared waypoints. The contact handler alone admits movement.
struct EdgeTour {
    int phase=0, ticks=0;
    double initialYaw=0;
    void point(int site,int index,double& x,double& z) const {
        const auto& a=edgeSites[site];
        const auto& p=edgePoints[a.shape][index];
        x=a.x+a.ux*p[0]+a.vx*p[1];
        z=a.z+a.uz*p[0]+a.vz*p[1];
    }
    void start(Pilot& p,int site,bool fast){
        point(site,0,p.x,p.z);
        double x,z;
        point(site,1,x,z);
        initialYaw=std::atan2(z-p.z,x-p.x)/rad;
        p.heading=p.yaw=initialYaw;
        p.h=edgeSites[site].alt;p.pitch=18;p.fast=fast;
    }
    void update(Pilot& p,int site,bool fast,bool pending,double dt){
        if(pending){p.vx=p.vz=0;return;}
        const auto& a=edgeSites[site];
        const double inward=std::atan2(double(a.uz),double(a.ux))/rad;
        double targetYaw=inward, dx=0,dz=0;
        bool toggle=false, next=false;
        int rise=0;
        if(phase==0 || phase==3 || phase==5 || phase==6){
            int index=phase==0?1:phase==3?2:phase==5?3:4;
            double x,z;point(site,index,x,z);
            const double distance=std::hypot(x-p.x,z-p.z);
            const double speed=p.fly?(fast?40.:20.):4.;
            if(distance < .002)next=true;
            else{
                const double factor=std::min(1.0,distance/(speed*dt))/distance;
                dx=(x-p.x)*factor;dz=(z-p.z)*factor;
            }
            if(phase==0)targetYaw=initialYaw;
            if(phase==3)targetYaw=inward+90.;
            if(phase==5)targetYaw=inward-92.;
            if(phase==6)targetYaw=a.shape?inward+35.:inward;
        }else if(phase==1){
            next=++ticks>=370;
        }else if(phase==2){
            targetYaw=ticks<95?inward+105.:inward-100.;
            next=++ticks>=215;
        }else if(phase==4){
            // Land, move a short distance along the side, then take off again.
            toggle=ticks==0||ticks==130;
            if(ticks>=75&&ticks<115){dx=a.vx;dz=a.vz;}
            next=++ticks>=155;
        }
        // Each route has a final fixed observation window after optical work drains.
        if(phase==7){targetYaw=inward+(a.shape?38.:0.);++ticks;}
        double turn=std::clamp(std::remainder(targetYaw-p.yaw,360.)/(115*dt),-1.,1.);
        const double heading=p.heading*rad;
        p.drive(dt,dx*std::cos(heading)+dz*std::sin(heading),
                -dx*std::sin(heading)+dz*std::cos(heading),turn,0,
                toggle,false,true,rise);
        if(next){++phase;ticks=0;}
        p.legs=phase;
    }
};
}

