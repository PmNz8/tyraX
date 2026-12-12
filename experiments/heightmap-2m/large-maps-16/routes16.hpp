#pragma once
namespace study {
// These diagnostic inputs use the real admission, drive and camera path.
struct SettlementTour {
    I t=0,warm=0;
    void start(Pilot& p,U route){
        p.fast=true;p.fly=true;
        p.x=20608.;p.z=13324.25;p.yaw=0.;p.pitch=12.;p.h=18.;
        if(route==60){p.x=19500.;p.z=13251.;p.h=96.;p.pitch=11.;}
        if(route==61){p.x=20386.;p.h=16.;p.pitch=9.;}
        if(route==62){p.x=20613.;p.h=30.;p.pitch=20.;}
        if(route==63){p.x=21371.5;p.z=17252.25;p.h=8.;p.yaw=90.;p.pitch=6.;}
        if(route==64){p.x=19702.;p.z=13449.;p.yaw=-86.;p.pitch=27.;p.h=40.;}
        if(route>=65&&route<=75){
            constexpr I metres[]={1750,1500,1300,1100,950,800,600,400,250,150,80};
            p.x=20730.-metres[route-65];p.z=13324.25-(route<=72?.36:.18)*metres[route-65];
            p.h=route<=72?96.:route==73?50.:20.;
            p.pitch=route<=72?9.:route==73?20.:19.;
        }
        if(route==76){p.x=19449.5;p.z=13324.25;p.h=10.;p.pitch=18.;}
        if(route==77){p.x=20580.;p.h=11.;p.pitch=6.;}
        if(route==78){p.x=20666.;p.h=13.;p.pitch=15.;}
        if(route==79){p.x=20200.;p.z=13324.25;p.h=96.;p.pitch=14.;}
        if(route==80){p.x=20782.;p.z=13320.;p.h=8.;p.yaw=182.8;p.pitch=-6.;}
        if(route==81){p.x=19490.;p.z=13440.;p.h=61.;p.yaw=-42.;p.pitch=24.;}
        if(route==82){p.x=19980.;p.z=13232.;p.h=76.;p.yaw=4.;p.pitch=15.;}
        if(route==83){p.x=20689.;p.z=13324.25;p.h=2.;p.yaw=0.;p.pitch=9.;p.fly=false;}
        p.heading=p.yaw;
    }
    void update(Pilot& p,U route,bool pending,double dt){
        // Fixed lead-in for frame-aligned GS comparisons. Never bypass entry.
        if(++warm<=150||pending){p.vx=p.vz=0;return;}
        const I k=t++;
        double f=0,turn=0,look=0;I rise=0;bool toggle=false;
        if(route==60){
            f=k<1970?1.:0.;look=k>=1390&&k<1570?.092:0.;
        }else if(route==61){
            f=k<555?1.:k>=620&&k<1175?-1.:0.;
            look=k>=402&&k<505?.085:k>=680&&k<783?-.085:0.;
        }else if(route==62){
            f=k<159?1.:k>=410&&k<594?.72:k>=638&&k<847?.8:0.;
            turn=k>=60&&k<382?.58:k>=569&&k<694?-.43:0.;
            look=k>=230&&k<331?-.08:k>=573&&k<750?.1:0.;
            rise=k>=42&&k<132?-1:k>=608&&k<781?1:0;
            toggle=k==173||k==602;
        }else if(route==63){
            f=k<554?.82:0.;
            rise=k>=68&&k<403?1:0;
            look=k>=284&&k<480?.098:0.;
        }else if(route==64){
            turn=k<870?.439:0.;rise=k<118?-1:k>=624&&k<890?1:0;
            f=k<131?.6:0.;
        }else if(route==77||route==78){
            // Short reversals around several level boundaries followed by a hold.
            f=k<640?((k+20)/40%2?-.25:.25):0.;
        }else if(route==80){
            f=k<84?-.8:k>=109&&k<280?.82:k>=300&&k<480?-.82:0.;
            turn=k>=60&&k<160?.12:k>=221&&k<434?-.105:k>=490&&k<580?.13:0.;
            look=k>=72&&k<200?.136:k>=302&&k<470?-.106:0.;
            rise=k>=132&&k<231?1:k>=245&&k<351?-1:0;
        }else if(route==81){
            turn=k>=30&&k<444?.45:0.;
            f=k>=425&&k<780?.8:0.;
        }else if(route==82){
            f=k<1120?1.:0.;rise=k>=160&&k<400?-1:k>=532&&k<796?1:0;
            turn=k>=67&&k<251?.056:k>=337&&k<560?-.11:k>=628&&k<954?.046:0.;
            look=k>=65&&k<236?.044:k>=264&&k<430?-.055:k>=891&&k<1122?.066:0.;
        }else if(route==83){
            turn=k>=21&&k<235?.24:k>=330&&k<752?-.25:k>=886&&k<1117?.23:0.;
            f=k>=136&&k<980?1.:0.;look=k>=120&&k<220?-.06:k>=780&&k<910?.052:0.;
        }
        p.legs=k/90;p.drive(dt,f,0,turn,look,toggle,false,true,rise);
    }
};
}
