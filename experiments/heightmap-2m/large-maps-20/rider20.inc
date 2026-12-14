    // The four source clips share 287 indexed vertices. Sample the spread
    // wings at the middle of the downstroke, without interrupting phase.
    struct Pose20 {
        const Point* x;
        const Point* y;
        float w;
        Point value(I i)const{
            auto a=x[i],b=y[i];
            return {a.x+w*(b.x-a.x),a.y+w*(b.y-a.y),a.z+w*(b.z-a.z)};
        }
    };
    Pose20 sample20(I start,I count,float frame)const{
        int k=std::min(count-1,int(frame));
        return {data->pose[start+k],data->pose[start+(k+1)%count],frame-k};
    }
    static void mix20(Point& a,Point b,float f){
        a.x+=f*(b.x-a.x);a.y+=f*(b.y-a.y);a.z+=f*(b.z-a.z);
    }
    void pose20(Shot& q,const Pilot& a,float px,float pz,double dt){
        using namespace flight20;
        const auto& r=ride;
        bool walking=!a.fly&&a.vx*a.vx+a.vz*a.vz>.01;
        int feet=walking?1:0;
        if(feet!=previous){
            if(previous>=0&&r.airMix<.01f){std::memcpy(old,local,sizeof(old));blend=.16;}
            previous=feet;time=0;
        }
        int count=walking?25:30;
        time+=dt*(walking?std::clamp(r.speed*.25f,.40f,1.f):1.f);
        while(time>=.05*count)time-=.05*count;
        if(r.airMix>0)blend=0;
        const float carry=blend/.16;
        blend=std::max(0.,blend-dt);
        Pose20 foot=sample20(walking?30:0,count,float(time*20));
        Pose20 hover=sample20(55,15,15*r.phase);
        Pose20 stroke=sample20(70,20,20*r.phase);
        Pose20 glide=sample20(70,20,8.35f+.16f*sinf(r.clock*2.35f));
        float w=r.airMix,bank=r.bank*Rad*w;
        float nod=(r.nose+1.25f*r.flap*(r.pulse-.27f))*Rad*w;
        float cr=cosf(bank),sr=sinf(bank),cn=cosf(nod),sn=sinf(nod);
        float cs=cosf(float(a.heading)*Rad),sz=sinf(float(a.heading)*Rad);
        // Roll about the long axis, then pitch about local right. The banked
        // basis is built once, outside the per-vertex transform.
        float xx=-sz*cr+cs*sr*sn,xy=-sz*sr-cs*cr*sn,xz=-cs*cn;
        float zx= cs*cr+sz*sr*sn,zy= cs*sr-sz*cr*sn,zz=-sz*cn;
        float yx=-sr*cn,yy=cr*cn,yz=-sn;
        float heave=w*r.flap*.055f*(r.pulse-.27f);
        float sweep=std::clamp(r.wheel*.0015f,-.12f,.12f)*r.cruise*w;
        // The hovering tail hangs almost four metres below the hips. At
        // take-off unfold from the horizontal pose, then let the tail drop
        // only as clearance opens. Reverse that movement before touchdown.
        float free=range(float(a.h),2.18f,5.f);
        float tuck=(1.f-r.cruise)*free;
        Pose20 raised=sample20(70,20,3.55f+(r.launch?6.0f*range(r.liftoff,.20f,.57f):0.f));
        q.clip=w>.5f?(r.cruise>.5f?3:2):feet;
        q.sample=I(r.phase*20);q.phase=r.phase;q.actors=568;q.materials++;q.animTicks=1;
        for(I i=0;i<287;i++){
            Point p;
            if(w>0){
                p=stroke.value(i);
                if(r.flap<.999f)mix20(p,glide.value(i),1-r.flap);
                if(tuck>.001f)mix20(p,hover.value(i),tuck);
                if(free<1)mix20(p,raised.value(i),1-free);
                if(w<1)mix20(p,foot.value(i),1-w);
            }else{
                p=foot.value(i);
                if(carry>0)mix20(p,old[i],carry);
            }
            // Let the tail trail the turn without opening seams at its root.
            float length=std::max(0.f,p.z-1.10f);
            p.x+=sweep*length*length;
            local[i]=p;
            temp[i].set(px+xx*p.x+xy*p.y+xz*p.z,
                        heave+yx*p.x+yy*p.y+yz*p.z,
                        pz+zx*p.x+zy*p.y+zz*p.z,1);
            q.wing=std::max(q.wing,std::abs(p.x));
        }
    }
