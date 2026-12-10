// Same implementation for the PC and R5900 bridges. The grid cache is never a DMA source.
#pragma once
#include "picker.hpp"
namespace study {
struct Budget {
    Surface& s;
    const Planner& p;
    I next=0;
#if H5_INDEX
#include "prefix.hpp"
    void indexed(){
        auto* x=s.extras;
        order();indexCosts();
        I lo=0,hi=s.n;
        {
        H6_SPAN(CostQuery);
        if(delta[hi]<=s.cam.cap){
            // No cut was requested. Keep the ordinary contact policy.
            x[14]=0;
            lo=s.n;
        }else{
            // Compatibility field 7 signals C1's overflow to the unchanged
            // admission gate. No vertex bank has been touched at this point.
            x[7]=s.cam.cap;x[8]=delta[s.n]-s.cam.cap;
            for(I attempt=0;attempt<7&&hi-lo>1;attempt++){
                I mid=!attempt&&x[14]>0&&x[14]<hi?I(x[14]):(lo+hi)/2;
                ++x[12];
#if H5_VALIDATE
                auto saved=s.m;std::int64_t savedX[22];std::copy_n(x,22,savedX);
                s.take=mid;s.counting=true;s.rewind();s.pack();
                assert(s.m.sent==delta[mid]);
                s.counting=false;s.m=saved;std::copy_n(savedX,22,x);
#endif
                if(delta[mid]<=s.cam.cap)lo=mid;else hi=mid;
            }
            x[15]=lo;
        }
        }
        x[13]=s.m.cellTests;s.take=lo;s.rewind();x[11]=1;
        s.pack();assert(!s.m.overflow&&s.m.sent==delta[lo]);
    }
#endif
    void visit(U id){
        I slot=s.at(level(id),ix(id),iz(id));
        if(slot<0)return;
        I k=s.remap[slot];
        if(s.rank[k]!=Max)return;
        U parents[3];I length=p.deps(id,parents);
        for(I i=0;i<length;i++)visit(parents[i]);
        s.rank[k]=next++;
    }
    void order(){
        H6_SPAN(Order);
        std::fill_n(s.rank,s.n,Max);
        for(I e=2;e<=8;e++){
            I len=4<<e;
            I x=std::min(I(s.cam.x),s.cam.u+s.cam.n-1)/len;
            I z=std::min(I(s.cam.z),s.cam.v+s.cam.n-1)/len;
            if(s.at(e,x,z)<0)continue;
            visit(code(e,x,z));
            // Include the other owner of an edge touched by the contact cell.
            I step=len/8;
            if(s.cam.x-x*len<=step)visit(code(e,x-1,z));
            if((x+1)*len-s.cam.x<=step)visit(code(e,x+1,z));
            if(s.cam.z-z*len<=step)visit(code(e,x,z-1));
            if((z+1)*len-s.cam.z<=step)visit(code(e,x,z+1));
            break;
        }
        s.extras[14]=next;
        for(I k=0;k<p.count;k++)visit(p.plan[k].k);
        for(I k=0;k<s.n;k++){
            const Node& a=s.nodes[k];visit(code(a.e,a.i,a.j));
        }
        assert(next==s.n);
    }
    void submit(bool protect){
        auto& m=s.m;auto* x=s.extras;
#if H5_INDEX
        if(protect&&s.cam.cap<7168){indexed();return;}
#endif
        s.pack();x[11]=1;
        if(!m.overflow)return;
        x[7]=m.sent;x[8]=m.overflow;x[9]=m.stored;x[10]=m.cellTests;
        I lo=0,hi=s.n;
        if(protect){
            order();
            // The empty prefix always fits. No monotonicity assumption is needed for safety.
            // If support does fit on its own, never search below it.
            s.counting=true;
            for(I attempt=0;attempt<7&&hi-lo>1;attempt++){
                I mid=!attempt&&x[14]>0&&x[14]<hi?I(x[14]):(lo+hi)/2;
                s.take=mid;s.rewind();s.pack();
                ++x[12];x[13]+=m.cellTests;x[17]+=m.tiles;
                if(m.sent<=s.cam.cap)lo=mid;else hi=mid;
            }
            s.counting=false;
            s.take=lo;x[15]=lo;
        }else s.emergency=true;
        s.rewind();++x[11];s.pack();
        assert(!m.overflow&&m.sent<=s.cam.cap);
    }
};
inline double height(const Tile& t,double x,double z){
    double u=(x-t.x)/t.s,v=(z-t.z)/t.s;
    int i=std::clamp(int(u),0,3),j=std::clamp(int(v),0,3);
    const float* p=t.grid+5*j+i;
    u-=i;v-=j;
    return u+v<=1?(1-u-v)*p[0]+u*p[1]+v*p[5]:(u+v-1)*p[6]+(1-u)*p[5]+(1-v)*p[1];
}
inline double probe(const Surface& s,double x,double z){
#if H5_FAST && defined_ee
    assert(s.captured);
    return height(s.output[0],x,z);
#else
    for(I i=0;i<s.m.tiles;i++){
        const auto& t=s.output[i];
        if(x>=t.x&&x<=t.x+t.s*4&&z>=t.z&&z<=t.z+t.s*4)return height(t,x,z);
    }
    return NAN;
#endif
}
}
