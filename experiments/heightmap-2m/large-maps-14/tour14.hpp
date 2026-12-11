#pragma once
namespace study {
// Frozen diagnostic inputs. The game still owns camera hysteresis, contact and movement.
struct SweepTour {
    int t=0;
    void start(Pilot& p, unsigned route) {
        const double x[]={1000.,998.,278.,158.}, z[]={18727.,1006.,302.,34.};
        p.x=x[route-50]; p.z=z[route-50];
        p.yaw=p.heading=route==50?0.:route==51?45.:route==52?-132.5:177.;
        p.h=route<=51?60.:5.; p.pitch=route<=51?39.:17.;
        p.fast=route!=50; p.fly=true;
    }
    void update(Pilot& p, unsigned route, bool pending, double dt) {
        if(pending){p.vx=p.vz=0;return;}
        int k=t++;
        double f=0,turn=0,look=0; int rise=0;
        if(route<=51){
            f=k<180?1.:k>=360&&k<540?-1.:0.;
            rise=k<91?1:k>=300&&k<391?-1:0;
            look=k<90?.20:k>=285&&k<440?-.15:0.;
            turn=k>=165&&k<260?.09:k>=450&&k<640?-.25:0.;
            p.legs=k/90;
        }else if(route==52){
            f=k<480?.85:k<720?0.:k<1020?-.75:0.;
            turn=k>=240&&k<315?.38:k>=500&&k<605?-.8:0.;
            look=k>=600&&k<652?.35:0.; p.legs=k/200;
        }else{
            f=k<175?1.:k>=425&&k<580?-.7:0.;
            turn=k>=110&&k<405?-.54:k>=600&&k<780?.83:0.;
            look=k>=155&&k<235?.50:k>=520&&k<680?-.40:0.;
            p.legs=k/150;
        }
        p.drive(dt,f,0,turn,look,false,false,true,rise);
    }
};
}

