#pragma once
#include "dvd.hpp"
namespace study {
inline U foot(double x,double z){return code(0,std::clamp(I(x)/128,0,255),std::clamp(I(z)/128,0,255));}
struct alignas(64) Slot {
    float h[4225];
    U key=none,last=0,until=0,generation=0;
};
static_assert(sizeof(Slot)==16960);
struct Events {
    U queued=0,missing=0,busy=none,start=none,done=none,slot=none,evicted=none,
      generation=0,hash=0,invalid=0,cancel=0,late=0,blocked=0,bytes=0,pins=0;
    U observed=0,installed=0,submitted=0;
};
struct Cache {
    Drive dvd;
    Slot slots[51];
    Mark ready[51],want[Max+6+((H7_VARIANT&4)?12:0)];
    Bucket resident,demand;
    I count=0,n=0;
    U pending=none,skip=0,issued=0;
    bool cancelled=false,inject=false;
    void index(){
        n=0;resident.clear();
        for(I i=0;i<51;i++)if(slots[i].key!=none){
            ready[n]={slots[i].key,i+1};resident.add(n++,ready);
        }
    }
    I find(U k)const{return resident.get(k,ready)-1;}
    double sample(double x,double z)const{
        U k=foot(x,z);I i=find(k);
        if(i<0)return NAN;
        double u=(x-128*ix(k))*.5,v=(z-128*iz(k))*.5;
        I a=std::min(63,I(u)),b=std::min(63,I(v));u-=a;v-=b;
        auto y=slots[i].h+a+b*65;
        return u+v<=1?y[0]*(1-u-v)+y[1]*u+y[65]*v:y[66]*(u+v-1)+y[65]*(1-u)+y[1]*(1-v);
    }
    void request(U k){
        if(!demand.get(k,want)){assert(count<I(std::size(want)));want[count]={k,count+1};demand.add(count++,want);}
    }
    void plan(Planner& p,U frame,double x,double z,double vx,double vz){
        count=0;demand.clear();request(foot(x,z));
        if(vx||vz)request(foot(x+.4*vx,z+.4*vz));
        else if(x!=int(x)||z!=int(z))
            for(double a:{-.125,.125})for(double b:{-.125,.125})request(foot(x+a,z+b));
        for(I i=0;i<p.count;i++)request(bank(p.plan[i].k));
#if H7_VARIANT & 4
        // Fill idle optical time only after real demand. No extra slots.
        if(vx*vx+vz*vz>=400)for(I l=0;l<=2;l++){
            I len=128<<l;
            for(I a:{-1,1})for(I b:{-1,1}){
                I X=std::clamp(I(x+.75*vx+a*(40<<l)),0,32767);
                I Z=std::clamp(I(z+.75*vz+b*(40<<l)),0,32767);
                request(code(l,X/len,Z/len));
            }
        }
#endif
        for(I i=0;i<p.n;i++){
            I s=find(bank(p.active[i].k));assert(s>=0);
            slots[s].until=frame+3;
        }
    }
    I victim(U frame,U key)const{
        I best=-1,priority=demand.get(key,want);
        for(I i=0;i<51;i++){
            auto& s=slots[i];
            if(s.key==none)return i;
            if(frame<s.until)continue;
            I rank=demand.get(s.key,want);
            if(rank&&rank<=priority)continue;
            if(best<0||s.last<slots[best].last)best=i;
        }
        return best;
    }
    // A transfer never owns a slot. Only the completed, current request may
    // replace a resident, after a fresh pin/priority check. Cancel means discard.
    bool install(U frame,Events& e){
        auto src=dvd.staging+skip;
        if(Drive::le(src+8)!=code(level(pending),iz(pending),ix(pending))||Drive::le(src+12)!=1)return false;
        float bounds[2];std::memcpy(bounds,src,8);
        if(!(0<=bounds[0]&&bounds[0]<=bounds[1]&&bounds[1]<=841.5f))return false;
        U hash=2166136261u;
        for(I j=0;j<4225;j++){
            U bits=Drive::le(src+16+4*j);float f;
            std::memcpy(&f,&bits,4);
            if(!(bounds[0]<=f&&f<=bounds[1]))return false;
            hash=(hash^bits)*16777619u;
        }
        I i=victim(frame,pending);
        if(i<0){++e.blocked;return true;}
        auto& dst=slots[i];
        e.evicted=dst.key;e.done=pending;e.slot=i;e.hash=hash;e.generation=++dst.generation;
        std::memcpy(dst.h,src+16,sizeof(dst.h));
        dst.key=pending;dst.last=frame;dst.until=frame;
        index();return true;
    }
    void service(U frame,Events& e,bool jump,bool fault,U hold){
        if(pending!=none){
            if(!cancelled&&(jump||!demand.get(pending,want))){++e.cancel;cancelled=true;}
            if(frame-issued>=hold){
                I status=dvd.poll();
                if(status){
                    e.observed=tx::stamp();
                    if(cancelled)++e.late;
                    else if(status<0||inject||!install(frame,e))++e.invalid;
                    e.installed=tx::stamp();pending=none;
                }
            }
        }
        e.queued=count;
        for(auto& s:slots)if(s.key!=none){
            if(s.until>frame)++e.pins;
            if(demand.get(s.key,want))s.last=frame;
        }
        for(I i=0;i<count;i++){
            U key=want[i].k;
            if(find(key)>=0)continue;
            ++e.missing;
            if(pending!=none)continue;
            if(victim(frame,key)<0){++e.blocked;continue;}
            constexpr U offset[]={0,1111490560,1389363200,1458831360,1476198400,1480540160,1481625600};
            I l=level(key);assert(l>=0&&l<=6);
            U addr=offset[l]+(iz(key)*(256>>l)+ix(key))*16960u;
            skip=addr&2047;
            U sectors=(skip+16960+2047)/2048;
            if(!dvd.issue(dvd.lba+addr/2048,sectors)){++e.invalid;break;}
            e.submitted=tx::stamp();pending=e.start=key;issued=frame;cancelled=false;inject=fault;e.bytes=sectors*2048;
        }
        e.busy=pending;
    }
};
}
