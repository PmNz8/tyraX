#pragma once
namespace study {
struct Stage15Tour {
    int t=0;
    void start(Pilot& p,unsigned route){
        if(route==58){
            p.x=8379.;p.z=21371.;p.yaw=p.heading=73.;p.h=74.;p.pitch=49.;p.fast=true;p.fly=true;return;
        }
        p.x=route==55?20238.:route==56?12347.:24783.;
        p.z=route==55?15191.:route==56?23893.:10371.;
        p.yaw=p.heading=route==55?146.25:route==56?109.5:-62.;
        p.h=route==55?60.:route==56?70.:61.;
        p.pitch=route==55?39.:route==56?46.:32.;
        p.fast=route!=56;p.fly=true;
    }
    void update(Pilot& p,unsigned route,bool pending,double dt){
        if(pending){p.vx=p.vz=0;return;}
        const int k=t++;
        double f=0,strafe=0,turn=0,look=0;int rise=0;
        if(route==58){
            f=k<158?.85:k>=278&&k<524?-.75:k>=600&&k<732?.5:0.;
            strafe=k>=138&&k<274?.6:0.;rise=k<60?1:k>=355&&k<440?-1:0;
            look=k<108?.135:k>=335&&k<482?-.145:0.;
            turn=k>=62&&k<238?-.16:k>=496&&k<618?.25:0.;
        }else if(route==55){
            f=k<180?1.:k>=360&&k<540?-1.:0.;
            rise=k<91?1:k>=300&&k<391?-1:0;
            look=k<90?.20:k>=285&&k<440?-.15:0.;
            turn=k>=165&&k<260?-.09:k>=450&&k<640?.25:0.;
        }else if(route==56){
            f=k<240?.8:k>=310&&k<590?-.65:0.;
            strafe=k>=90&&k<260?.3:0.;
            rise=k<69?1:k>=380&&k<468?-1:0;
            look=k<90?.13:k>=390&&k<540?-.15:0.;
            turn=k>=110&&k<475?.14:k>=650&&k<790?-.28:0.;
        }else{
            f=k<210?.85:k>=465&&k<660?.65:0.;
            strafe=k>=65&&k<258?-.40:0.;
            rise=k<106?1:k>=450&&k<554?-1:0;
            look=k<145?.18:k>=500&&k<650?-.19:0.;
            turn=k>=96&&k<410?.34:k>=480&&k<795?-.20:0.;
        }
        p.legs=k/90;p.drive(dt,f,strafe,turn,look,false,false,true,rise);
    }
};
}
