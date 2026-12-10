// Standalone dyadic selection and bounded, overlapping publication.
// The caller owns page service. No height oracle or filesystem is used here.
#pragma once
#include "surface.hpp"
#include <functional>
#include <utility>
namespace study {
inline I level(U id){return id>>24;}
inline I ix(U id){return (id>>12)&4095;}
inline I iz(U id){return id&4095;}
inline U bank(U k){return code(level(k)-2,ix(k)/8,iz(k)/8);}
struct Footprint {I u,v,n,r,limit,units,work,duration,bias,belt;};
struct Mark {U k;I q;};
struct Bucket {
    // At most 480 occupied entries. Index and key data are kept separate.
    std::int16_t cells[1024];
    void clear(){std::fill(cells,cells+1024,-1);}
    I locate(U k,const Mark* list)const{
        I i=I((k*2654435761u)>>22);
        while(cells[i]>=0&&list[cells[i]].k!=k)i=(i+1)&1023;
        return i;
    }
    I get(U k,const Mark* list)const {
        I i=cells[locate(k,list)];
        return i<0?0:list[i].q;
    }
    void add(I i,const Mark* list){cells[locate(list[i].k,list)]=std::int16_t(i);}
};
struct Planner {
    Footprint f{};
    I model=0,tilt=-1,alt=0,mode=2;
    Mark plan[Max],active[Max],next[Max];
    Bucket chosen,updated,present;
    I count=0,n=0,x=-1,z=-1,h=-1,dir=-1,cap=0;
    I tests=0,support=0,probes=0,prepared=0;
#if H8_POLICY >= 3
    I forwardX=0,forwardZ=0;
    void direction(bool turn,double yaw){
        const I a=turn?I(std::round(64*std::cos(yaw))):0;
        const I b=turn?I(std::round(64*std::sin(yaw))):0;
        if(a!=forwardX||b!=forwardZ)x=-1;
        forwardX=a;forwardZ=b;
    }
#endif
    using Score=std::conditional_t<(H7_VARIANT&4096)!=0,U,std::int64_t>;
    using Entry=std::pair<Score,U>;
    Entry heap[81+4*Max];I size=0;
    void reset(Footprint spec){f=spec;count=n=0;x=z=h=dir=-1;assert(f.units<=Max);}
    I deps(U k,U* out)const{
        I e=level(k)+1;
        if(e>8)return 0;
        I a=ix(k)/2,b=iz(k)/2,s=4<<e;
        I i=a+(ix(k)%2?1:-1),j=b+(iz(k)%2?1:-1);
        I m=0;out[m++]=code(e,a,b);
        if(i*s>=f.u&&i*s<f.u+f.n)out[m++]=code(e,i,b);
        if(j*s>=f.v&&j*s<f.v+f.n)out[m++]=code(e,a,j);
        return m;
    }
    void push(I e,I i,I j){
        constexpr I X[]={1,1,0,-1,-1,-1,0,1},Z[]={0,1,1,1,0,-1,-1,-1};
        if constexpr(Stats)++tests;
        I s=4<<e,dx=s*i+s/2-x,dz=s*j+s/2-z;
        I a=std::max(0,std::abs(dx)-s/2),b=std::max(0,std::abs(dz)-s/2);
        if(a*a+b*b>f.r*f.r)return;
        I dot=X[dir]*dx+Z[dir]*dz,cross=std::abs(X[dir]*dz-Z[dir]*dx);
        I bias=f.belt?(std::abs(dot)>=cross?1:f.bias):
                     (dot>=cross?1:dot>0?std::max(1,f.bias/2):f.bias);
        // Only the priority changes. The observer retains all horizontal bands.
        if(model&&tilt>=6)bias=1;
        I distance=(dx*dx+dz*dz)*bias;
#if H8_POLICY >= 3
        if((forwardX||forwardZ)&&tilt<6){
            I across=(forwardX*dz-forwardZ*dx)/64;
            I back=std::min(0,(forwardX*dx+forwardZ*dz)/64);
            distance=dx*dx+dz*dz+across*across+2*back*back;
#if !(H10_FLAGS & 512)
            if(mode>=5&&h>=6){
                // Trade priority behind the eye for visible middle bands in flight.
                if(mode==5||mode==7)distance+=across*across+2*back*back;
                if(mode==6||mode==7)distance+=2*back*back;
                if(mode==8)distance+=4*back*back-across*across/2;
            }
#endif
        }
#endif
        auto numerator=(std::int64_t(distance)+alt*alt/4+1)<<12;
        std::int64_t score=(H7_VARIANT&2)?numerator>>(2*e+4):numerator/(s*s);
        if(model>=2){
            // Favour supported 2m bands along the two directions of travel.
            if(e==2)score=score*(model==2||model==5?3:2)/4;
            if(e==3&&model>=3)score=score*(model==5||model==6||model>=8?7:6)/8;
            if(model==7&&tilt<6&&std::abs(dot)<cross&&e<=3)score=score*5/4;
            if(model==4&&std::abs(dot)<cross&&tilt<6)
                score=score*3/4;
        }
#if !(H10_FLAGS & 512)
        if((mode==6||mode==7||mode==9)&&h>=12&&e==2)score=score*3/2;
#endif
        assert(size<I(std::size(heap)));
#if H7_VARIANT & 2
        // Push along one upward path. Heap key and tie order are unchanged.
        // For this 4096 m disk, 16 m minimum node and bias <=3,
        // even the finest score is below 2^31. No quantization.
        if constexpr(Stats)assert(score>=0&&score<2147483648ll);
        Entry v{Score(score),code(e,i,j)};
        I k=size++;
        while(k&&v<heap[(k-1)/2]){
            heap[k]=heap[(k-1)/2];k=(k-1)/2;
        }
        heap[k]=v;
#else
        heap[size++]={score,code(e,i,j)};
        std::push_heap(heap,heap+size,std::greater<Entry>());
#endif
    }
    bool accept(U k){
        if(chosen.get(k,plan))return true;
        if(count>=cap)return false;
        U p[3];I m=deps(k,p);
        for(I i=0;i<m;i++){if constexpr(Stats)++support;if(!accept(p[i]))return false;}
        if(count>=cap)return false;
        plan[count]={k,1};chosen.add(count++,plan);
        if(level(k)>2)for(I a=0;a<2;a++)for(I b=0;b<2;b++)push(level(k)-1,ix(k)*2+a,iz(k)*2+b);
        return true;
    }
    void choose(double X,double Z,double H,double yaw,double pitch){
        tests=support=0;
        if(x-.125<=X&&X<x)X=x;
        if(z-.125<=Z&&Z<z)Z=z;
        I a=std::clamp(I(X),f.u,f.u+f.n-1),b=std::clamp(I(Z),f.v,f.v+f.n-1);
        I d=I(std::floor((yaw+22.5)/45.))&7;
        if(dir>=0&&std::abs(std::remainder(yaw-dir*45.,360.))<=24.5)d=dir;
        I nextTilt=model?std::clamp(I((pitch+5.)/10.),0,9):0;
        if(tilt>=0&&std::abs(pitch-tilt*10.)<=6.)nextTilt=tilt;
        if(a==x&&b==z&&d==dir&&h==I(H)&&tilt==nextTilt)return;
        tilt=nextTilt;
        x=a;z=b;dir=d;h=I(H);count=size=0;
        chosen.clear();
        I margin=std::min({x-f.u,z-f.v,f.u+f.n-1-x,f.v+f.n-1-z});
        I width=2*(f.r/1024)+1,safe=(f.limit-32*width*width)/112;
        cap=std::min(f.units,safe+std::max(0,margin-96)*std::max(0,f.units-safe)/384);
        alt=h;
        if(model&&tilt>=4){
            alt=h*(13-tilt)/10;
            if(model>=5&&tilt>=6)alt=h*(10-tilt)/10;
            if(h>=80&&tilt>=5)cap=std::min(cap,192-(tilt-4)*(model==8?15:model>=5?6:12));
            if(model==9&&tilt>=6){
                alt=h*(12-tilt)/10;
                if(h>=80)cap=std::min(cap,192-(tilt-4)*12);
            }
        }
        for(I i=std::max(f.u/1024,(x-f.r)/1024);i<std::min((f.u+f.n)/1024,(x+f.r)/1024+1);i++)
            for(I j=std::max(f.v/1024,(z-f.r)/1024);j<std::min((f.v+f.n)/1024,(z+f.r)/1024+1);j++)push(8,i,j);
        while(size&&count<cap){
#if H7_VARIANT & 2
            U key=heap[0].second;
            auto last=heap[--size];I k=0;
            while(2*k+1<size){
                I child=2*k+1;
                if(child+1<size&&heap[child+1]<heap[child])++child;
                if(!(heap[child]<last))break;
                heap[k]=heap[child];k=child;
            }
            heap[k]=last;
            accept(key);
#else
            std::pop_heap(heap,heap+size,std::greater<Entry>());
            accept(heap[--size].second);
#endif
        }
    }
    void advance(const Mark* pages,I np,bool boost=false){
        present.clear();updated.clear();prepared=probes=0;
        for(I i=0;i<np;i++)present.add(i,pages);
        I left=f.work,used=0;
        auto put=[&](U k,I q){assert(used<f.units);next[used]={k,q};updated.add(used++,next);};
        for(I e=8;e>=2;e--)for(I i=0;i<n;i++){
            const auto [k,q]=active[i];
            if(level(k)!=e)continue;
            I step=(e<=6?2:1);
            I phase=chosen.get(k,plan)?std::min(f.duration,q+step):std::max(0,q-step);
            if(!phase)continue;
            U p[3];I m=deps(k,p);if constexpr(Stats)probes+=m;
            for(I j=0;j<m;j++)phase=std::min(phase,updated.get(p[j],next));
            if(phase)put(k,phase);
        }
        for(I i=0;i<count;i++){
            U k=plan[i].k;
            if(updated.get(k,next)||!present.get(bank(k),pages)||used>=f.units||left<81)continue;
            U p[3];I m=deps(k,p);if constexpr(Stats)probes+=m;
            bool ok=true;
            for(I j=0;j<m;j++)if(!updated.get(p[j],next))ok=false;
            if(!ok)continue;
            put(k,1);++prepared;left-=81;
        }
        // The recorded startup gate supplies one bit. Recompute the actual
        // increments against the previous phases and the updated support set.
        if(boost){
            Bucket& old=present;
            old.clear();for(I i=0;i<n;i++)old.add(i,active);
            for(I i=0;i<used;i++){
                auto& a=next[i];I prior=old.get(a.k,active);
                if(!prior||level(a.k)>6||a.q<=prior||a.q>=16)continue;
                U parents[3];I len=deps(a.k,parents);
                ++a.q;
                for(I j=0;j<len;j++)a.q=std::min(a.q,updated.get(parents[j],next));
            }
            present.clear();for(I i=0;i<np;i++)present.add(i,pages);
        }
        n=used;std::copy(next,next+used,active);
    }
};
}
