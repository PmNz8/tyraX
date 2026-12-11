// Coherent residual morph and explicit seam triangulation. No media or master access.
#pragma once
#include "config.hpp"
#include <cstring>
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <vector>
#include <array>
#include <chrono>
namespace study {
using I=int;
using U=unsigned;
static_assert(sizeof(I)==4&&sizeof(U)==4);
using B=std::uint8_t;
constexpr I Max=192; // dyadic only
constexpr U none=0xffffffff;
constexpr U code(I e,I x,I z) {return (x<0||x>=4096||z<0||z>=4096)?none:U((e<<24)|(x<<12)|z);}
struct Node {I e,i,j,f,q;};
struct Camera {double x,z,yaw,pitch,eye;I r,u,v,n,duration,cap,all,reset;};
#if H5_DIRECT
using Record=Tyra::Vec4;
#else
struct Record {float x,y,z,w,r,g,b,a;};
#endif
struct Point {float x,y,z;};
struct Face {Point a,b,c;};
struct Tile {float x,z,s,aux,grid[25],mask[25];};
static_assert(sizeof(Node)==20&&sizeof(Tile)==216&&sizeof(Record)==(H5_DIRECT?16:32));
struct Metrics {
    I grids,retained,changed,edges,newGrid,vertices,sourceReads,phaseReads,changedY,lookup;
    I tiles,stored,sent,extra,cellTests,rejected,tri2,tri4,tri8,tri16,tri32,tri64,tri128,tri256;
    I packets,refresh,coarse,stores,changedTiles,overflow,two,four,updates;
    double motion,areaError;
};
struct Grid {
    U id=none;
    B ph[5]{};
    bool dirty=false;
    I stamp=0;unsigned touched=0;
    std::vector<float> h,lo,hi;
};
struct Index {
    I slot[1024];
    void clear(){std::fill(slot,slot+1024,-1);}
    I locate(U id,Grid* grid,I& probes)const{
        I i=I((id*2654435761u)>>22);
        if constexpr(Stats)++probes;
        while(slot[i]>=0&&grid[slot[i]].id!=id){if constexpr(Stats)++probes;i=(i+1)&1023;}
        return i;
    }
};
inline float line(float a,float b,float t){return a+(b-a)*t;}
inline double prolong(const float* h,I row,I x,I z,I f){
    I a=std::min(3,x/f),b=std::min(3,z/f);
    h+=a+row*b;
    double u=double(x-a*f)/f,v=double(z-b*f)/f;
    if(u+v<=1)return h[0]*(1-u-v)+h[1]*u+h[row]*v;
    return h[1+row]*(u+v-1)+h[row]*(1-u)+h[1]*(1-v);
}
struct Surface {
    std::uint16_t rank[Max]{};
    I take=Max;
    bool counting=false;
    bool local=false,emergency=false;
    I arithmetic=0;
    std::int64_t extras[22]{};
    Camera cam{};Metrics m{};
    Index table;
    Grid grids[Max];
    I remap[Max],frame=0,n=0;
    I desc[9]{},asc[9]{};
    const Node* nodes=nullptr;
    const float* base=nullptr;
    Tile* output=nullptr;
    Record* stream=nullptr;
#if H12_LINKS >= 2
    // Slot numbers survive order and phase changes while membership is equal.
    // A map boundary points back to its owner. An absent interior edge is -1.
    std::int16_t neighbours[Max][4];
    void linkEdges(){
        const I di[]={-1,1,0,0},dj[]={0,0,-1,1};
        for(I k=0;k<n;k++){
            const auto& t=nodes[k];
            for(I side=0;side<4;side++){
                I i=t.i+di[side],j=t.j+dj[side],span=4<<t.e;
                bool outside=i*span<cam.u||i*span>=cam.u+cam.n||j*span<cam.v||j*span>=cam.v+cam.n;
                neighbours[positions[k]][side]=outside?positions[k]:at(t.e,i,j);
            }
        }
    }
#endif
#if H10_FLAGS & 128
    // Consecutive complete cuts can share the portion of the single bank
    // which has not been overwritten yet. Prefix retries invalidate all hits.
    struct LastRange {U key,shape;I stamp,offset,count;};
    LastRange prior[81+4*Max]{};
    I complete=0,reusedTriangles=0;
#endif
    double dx=0,dz=0,a0=0,b0=0,a1=0,b1=0;
    double sn=0,cs=0;
    I perLevel[9]{};
#if H5_INDEX
    I prefixCosts[Max+2];
#endif
#if H5_FAST
#include "visibility.hpp"
#endif
    I find(U k){
        if(k==none)return -1;
        return table.slot[table.locate(k,grids,m.lookup)];
    }
    I at(I e,I i,I j){return find(code(e,i,j));}
    I nodeAt(I e,I i,I j){
        if(emergency)return -1;
        auto t=at(e,i,j);
        return t<0||rank[remap[t]]>=take?-1:remap[t];
    }
    void start(const Camera& c,const Node* data,I count,const float* b,Tile* tiles,Record* bank){
        assert(count<=Max&&c.duration>0&&c.duration<=64);
#if H12_LINKS
        const I previousCount=n;
        bool sameSet=!c.reset&&count==n&&cam.u==c.u&&cam.v==c.v&&cam.n==c.n;
#endif
        cam=c;m={};n=count;nodes=data;base=b;output=tiles;stream=bank;
        emergency=false;take=Max;counting=false;std::fill(extras,extras+22,0);
        std::fill(perLevel,perLevel+9,0);
        std::fill(asc,asc+9,0);
        std::fill(desc,desc+9,0);
        if(c.reset){
            table.clear();frame=0;
            for(auto& g:grids){g.id=none;g.stamp=0;g.h.clear();g.lo.clear();g.hi.clear();}
        }
        ++frame;
#if H10_FLAGS & 128
        reusedTriangles=0;
#endif
        I ids[Max];
        for(I k=0;k<n;k++){
            const auto& t=nodes[k];
#if H12_LINKS
            // The producer only publishes two-way grids from the pinned pyramid.
            assert(t.f==2);
            U key=code(t.e,t.i,t.j);
            ids[k]=!c.reset&&k<previousCount&&grids[positions[k]].id==key?positions[k]:find(key);
            sameSet&=ids[k]>=0;
#else
            ids[k]=at(t.e,t.i,t.j);
#endif
            if(ids[k]>=0)grids[ids[k]].stamp=frame;
            I step=t.e-(t.f==2?1:2);
            asc[step]=t.e;desc[t.e]=step;
        }
#if H12_LINKS
        if(!sameSet){
#endif
        table.clear();
        I free=0;
        for(I k=0;k<n;k++){
            const auto& t=nodes[k];
            const auto id=code(t.e,t.i,t.j);
            if(ids[k]<0){
                while(free<Max&&grids[free].stamp==frame)++free;
                assert(free<Max);
                ids[k]=free++;
                auto& g=grids[ids[k]];
                g.id=id;g.stamp=frame;g.ph[0]=0;
                g.h.resize((4*t.f+1)*(4*t.f+1));if constexpr(Stats)++m.newGrid;
                if(c.all==2){g.lo.resize(g.h.size());g.hi.resize(g.h.size());}
            }
            remap[ids[k]]=k;
            table.slot[table.locate(id,grids,m.lookup)]=ids[k];
        }
#if H12_LINKS
        }
        for(I k=0;k<n;k++){positions[k]=ids[k];remap[ids[k]]=k;}
#if H12_LINKS >= 2
        if(!sameSet)linkEdges();
#endif
#else
        for(I k=0;k<n;k++)positions[k]=ids[k];
#endif
        dx=std::cos(cam.yaw);dz=std::sin(cam.yaw);sn=std::sin(cam.pitch);cs=std::cos(cam.pitch);
        double h=1/std::sqrt(3.),near=std::cos(cam.pitch)-h*std::abs(std::sin(cam.pitch));
        if(near<=0){a0=b0=a1=b1=0;}
        else{a0=h*dx-near*dz;b0=h*dz+near*dx;a1=h*dx+near*dz;b1=h*dz-near*dx;}
#if H5_FAST
        clip.set(*this);captured=false;
#if H5_REUSE
        std::fill_n(masks,81+4*Max,0u);
#endif
#endif
    }
    I positions[Max]{};
    // Origin of the 5 x 5 parent patch at the immediately coarser authored level.
    const float* parent(I e,I i,I j,I& row,bool& dirty){
        if(e==8){row=129;dirty=false;return base+4*(j*129+i);}
        const I a=asc[e],f=1<<(a-e);
        const I k=at(a,i/f,j/f);
        assert(k>=0);
        row=f*4+1;dirty=local?(grids[k].touched&(1u<<((j%f)*f+(i%f))))!=0:grids[k].dirty;
        return grids[k].h.data()+4*((j%f)*row+i%f);
    }
    I phase(I e,I i,I j,I q){
        I x=i*(4<<e),z=j*(4<<e);
        if(x<cam.u||x>=cam.u+cam.n||z<cam.v||z>=cam.v+cam.n)return q;
        auto t=nodeAt(e,i,j);
        return t<0?0:std::min(q,nodes[t].q);
    }
    static I weight(const Grid& g,I x,I z,I len){
        if(x==0)return g.ph[1];
        if(x==len)return g.ph[2];
        if(z==0)return g.ph[3];
        if(z==len)return g.ph[4];
        return g.ph[0];
    }
#if H8_OPT & 2
    // At 2x, every even/even point is exactly a parent sample. Handle
    // the other three parities with fixed endpoint offsets. Keep the same
    // signed numerator, rounding and per-quadrant propagation as the slow path.
    template<I Ux,I Vz>
    inline void blend(Grid& g,const float* raw,const float* old,I row,bool fresh,
                      const std::int64_t* parentQ,const std::int64_t* coarseQ){
        for(I b=0;b<5-Vz;b++)for(I a=0;a<5-Ux;a++){
            I x=a*2+Ux,z=b*2+Vz,j=z*9+x;
            float y;
            if constexpr(!Ux&&!Vz)y=old[b*row+a];
            else{
                I w=weight(g,x,z,8),p=b*5+a+Ux,q=b*5+a+Vz*5;
                if(!w)y=(old[b*row+a+Ux]+old[(b+Vz)*row+a])*.5f;
                else y=fromQ(16*(parentQ[p]+parentQ[q])+w*(2*toQ(raw[z*65+x])-coarseQ[p]-coarseQ[q]));
            }
            auto& out=g.h[j];
            if(local&&(fresh||out!=y)){
                U bits=x<4?1u:x>4?2u:3u;
                g.touched|=z<4?bits:z>4?bits<<2:bits*5;
            }
            if(Stats&&!fresh){
                if constexpr(Motion)m.motion=std::max(m.motion,std::abs(double(out)-y));
                m.changedY+=out!=y;
            }
            if(Stats&&cam.all==2)assert(y>=g.lo[j]&&y<=g.hi[j]);
            out=y;
        }
    }
#endif
    void update(I k,const float* raw){
        const auto [e,i,j,f,q]=nodes[k];auto& g=grids[positions[k]];
        I row;bool inherited,edge,fresh;const float* old;
        {
        H6_SPAN(Linkage);
        if constexpr(Stats)++m.grids;
#if H12_LINKS >= 2
        B p[5]={B(q)};
        for(I side=0;side<4;side++){
            I slot=neighbours[positions[k]][side];
            p[side+1]=slot<0?0:std::min(q,nodes[remap[slot]].q);
        }
#else
        B p[]={B(q),B(phase(e,i-1,j,q)),B(phase(e,i+1,j,q)),B(phase(e,i,j-1,q)),B(phase(e,i,j+1,q))};
#endif
        old=parent(e,i,j,row,inherited);
        fresh=g.ph[0]==0;
        g.touched=0;
        edge=!std::equal(p+1,p+5,g.ph+1);
        g.dirty=fresh||inherited||g.ph[0]!=q||edge;
        if(!g.dirty){if constexpr(Stats)++m.retained;return;}
        if(Stats&&!fresh){
            m.edges+=edge&&g.ph[0]==q;
            m.refresh+=inherited;
            m.updates+=g.ph[0]!=q;
        }
        if constexpr(Stats)++m.changed;
#if H7_VARIANT & 2
        // For an already settled grid all interior values equal the immutable
        // raw samples. Only odd seam midpoints can still depend on a neighbour.
        if(f==2&&!fresh&&q==cam.duration&&g.ph[0]==q){
            const I len=8;
            for(I side=1;side<=4;side++){
                if(p[side]==g.ph[side]&&(!inherited||p[side]==cam.duration))continue;
                for(I t=1;t<len;t+=2){
                    I x=side<3?(side==1?0:8):t,z=side<3?t:(side==3?0:8);
                    I w=p[side];float y=raw[z*65+x];
                    if constexpr(Stats){
                        ++m.vertices;++m.sourceReads;
                        if(w<cam.duration){m.phaseReads+=2;++extras[w?2:1];}
                        if(w&&w<cam.duration)m.sourceReads+=2;
                    }
                    if(!w)y=mid(old,row,x,z);
                    else if(w<cam.duration){
                        const I a=(side<3?65:1),b=(side<3?row:1);
                        auto* h=old+z/2*row+x/2;
                        auto* r=raw+65*z+x;
                        y=fromQ(16*(toQ(*h)+toQ(h[b]))+w*(2*toQ(y)-toQ(r[-a])-toQ(r[a])));
                    }
                    float& prev=g.h[z*9+x];
                    if(prev!=y){
                        if constexpr(Stats)++m.changedY;
                        if constexpr(Motion)m.motion=std::max(m.motion,std::abs(double(prev)-y));
                        g.touched|=1u<<((z>4)*2+(x>4));prev=y;
                    }
                    if constexpr(Stats)assert(y>=g.lo[z*9+x]&&y<=g.hi[z*9+x]);
                }
            }
            std::copy(p,p+5,g.ph);
            return;
        }
#endif
        std::copy(p,p+5,g.ph);
        }
        const I len=f*4,stride=len+1;
        float coarse[25];
        for(I z=0;z<=4;z++)for(I x=0;x<=4;x++)coarse[z*5+x]=raw[65*z*f+x*f];
        if(fresh&&cam.all==2){
            H6_SPAN(Envelope);
            // For a fixed native revision, every possible coefficient is in [0,1].
            // Nonnegative barycentrics preserve the enclosing interval recursively.
            const float *lo=old,*hi=old;
            if(e!=8){
                I pf=1<<(asc[e]-e);
                const auto& parentGrid=grids[at(asc[e],i/pf,j/pf)];
                lo=parentGrid.lo.data()+(old-parentGrid.h.data());
                hi=parentGrid.hi.data()+(old-parentGrid.h.data());
            }
            for(I z=0;z<=len;z++)for(I x=0;x<=len;x++){
                if(arithmetic){
                    const I m=z*stride+x;
#if H5_INDEX
                    float val=raw[z*65+x];
#if H6_BOUNDS
                    if(((x|z)&1)==0){
                        I k=(z/2)*row+x/2;
                        g.lo[m]=addRN(std::min(val,lo[k]),-.0005f);
                        g.hi[m]=addRN(std::max(val,hi[k]), .0005f);
                        continue;
                    }
#endif
                    float res=addRN(val,-boundMid(coarse,5,x,z));
                    float a=boundMid(lo,row,x,z),b=boundMid(hi,row,x,z);
                    if(res<0)a=addRN(a,res);
                    if(res>0)b=addRN(b,res);
                    g.lo[m]=addRN(std::min(val,a),-.0005f);
                    g.hi[m]=addRN(std::max(val,b), .0005f);
#else
                    float val=raw[z*65+x],res=val-mid(coarse,5,x,z);
                    g.lo[m]=std::min(val,mid(lo,row,x,z)+std::min(res,0.f))-.0005f;
                    g.hi[m]=std::max(val,mid(hi,row,x,z)+std::max(res,0.f))+.0005f;
#endif
                }else{
                    double val=raw[z*65+x],res=val-prolong(coarse,5,x,z,f);
                    g.lo[z*stride+x]=float(std::min(val,prolong(lo,row,x,z,f)+std::min(res,0.))-.0005);
                    g.hi[z*stride+x]=float(std::max(val,prolong(hi,row,x,z,f)+std::max(res,0.))+.0005);
                }
            }
            if constexpr(Stats)m.coarse+=stride*stride;
#if H6_LIST
            setRanges(positions[k],g);
#endif
        }
        H6_SPAN(Blend);
        if constexpr(Stats){m.sourceReads+=25+stride*stride;m.vertices+=stride*stride;}
#if H6_BOUNDS
        // A proper interior residual reuses endpoints on the same 5x5 patch.
        // Terminal grids usually only need the handful of transition edges.
        std::int64_t parentQ[25],coarseQ[25];
        bool reuseQ=arithmetic==2&&q<cam.duration;
        if(reuseQ)for(I j=0;j<5;j++)for(I i=0;i<5;i++){
            parentQ[j*5+i]=toQ(old[j*row+i]);coarseQ[j*5+i]=toQ(coarse[j*5+i]);
        }
#if H8_OPT & 2
        if(reuseQ&&f==2){
            blend<0,0>(g,raw,old,row,fresh,parentQ,coarseQ);
            blend<1,0>(g,raw,old,row,fresh,parentQ,coarseQ);
            blend<0,1>(g,raw,old,row,fresh,parentQ,coarseQ);
            blend<1,1>(g,raw,old,row,fresh,parentQ,coarseQ);
            if constexpr(Stats){
                extras[3]+=fresh?81:0;
                extras[4]+=!fresh&&edge?81:0;
                extras[5]+=inherited?81:0;
            }
            return;
        }
#endif
#endif
        for(I z=0;z<=len;z++)for(I x=0;x<=len;x++){
            const I w=weight(g,x,z,len);
            const float target=raw[z*65+x];
            const bool inheritedVertex=x%f==0&&z%f==0;
            float y=target;
            if(q<cam.duration||(!inheritedVertex&&w<cam.duration)){
                bool baseOnly=inheritedVertex||!w;
                if constexpr(Stats){extras[1]+=baseOnly;extras[2]+=!baseOnly;}
                if(!arithmetic){
                    double origin=prolong(old,row,x,z,f);
                    if constexpr(Stats)m.phaseReads+=3;
                    y=float(baseOnly?origin:origin+(target-prolong(coarse,5,x,z,f))*(double(w)/cam.duration));
                }else{
                    if constexpr(Stats)m.phaseReads+=2;
                    if(baseOnly)y=mid(old,row,x,z);
                    else if(arithmetic==1)y=mid(old,row,x,z)+(target-mid(coarse,5,x,z))*(float(w)*.0625f);
#if H6_BOUNDS
                    else if(reuseQ){
                        I k=z/2*5+x/2,a=k+(x&1),b=k+5*(z&1);
                        y=fromQ(16*(parentQ[a]+parentQ[b])+w*(2*toQ(target)-coarseQ[a]-coarseQ[b]));
                    }
#endif
                    else y=accurate(old,row,coarse,x,z,target,w);
                }
            }
            auto& out=g.h[z*stride+x];
            if(local&&(fresh||out!=y)){
                unsigned xbits=x<4?1u:x>4?2u:3u;
                g.touched|=z<4?xbits:z>4?xbits<<2:xbits*5;
            }
            if(Stats&&!fresh){
                if constexpr(Motion)m.motion=std::max(m.motion,std::abs(double(out)-y));
                m.changedY+=out!=y;
            }
            out=y;
            if(Stats&&cam.all==2)assert(y>=g.lo[z*stride+x]&&y<=g.hi[z*stride+x]);
        }
        if constexpr(Stats){
            extras[3]+=fresh?stride*stride:0;
            extras[4]+=!fresh&&edge?stride*stride:0;
            extras[5]+=inherited?stride*stride:0;
        }
    }
    // At 2x every noncoincident sample is the midpoint of two canonical vertices.
    static float mid(const float* h,I row,I x,I z){
        const float* p=h+(z/2)*row+x/2;
        return (p[x&1]+p[(z&1)*row])*.5f;
    }
#include "numbers.hpp"
    static float accurate(const float* p,I row,const float* c,I x,I z,float val,I w){
        // Q24 numerators and signed int64 products. At most 5*1024*2^24*16.
        p+=z/2*row+x/2;c+=z/2*5+x/2;
#if H5_FIXED
        auto Q=[](float v){return toQ(v);};
#else
        auto Q=[](float v){return std::int64_t(v*16777216.f);};
#endif
        auto origin=Q(p[x&1])+Q(p[(z&1)*row]);
        auto delta=2*Q(val)-Q(c[x&1])-Q(c[(z&1)*5]);
#if H5_FIXED
        return fromQ(16*origin+w*delta);
#else
        return float(16*origin+w*delta)*0x1p-29f;
#endif
    }
    void bake(const float* const* native){
        for(I e=8;e>=2;e--)for(I k=0;k<n;k++)if(nodes[k].e==e)update(k,native[k]);
    }
    bool visible(double x,double z,double s)const{
        if(cam.all==1)return true;
        double X=x+.5*s-cam.x,Z=z+.5*s-cam.z;
        double a=std::max(0.,std::abs(X)-s*.5),b=std::max(0.,std::abs(Z)-s*.5);
        if(a*a+b*b>cam.r*cam.r+1e-6)return false;
        return a0*X+b0*Z+(.5*s)*(std::abs(a0)+std::abs(b0))>=-1e-6&&
               a1*X+b1*Z+(.5*s)*(std::abs(a1)+std::abs(b1))>=-1e-6;
    }
    bool intersects(I x,I z,I s,const float* lo,const float* hi,I row)const{
        // Full vertical envelope, including intermediate and reversed phases.
        // Each bit denotes one plane that has at least one potentially inside vertex.
        I flags=0;
        constexpr double t=.5773502691896258;
        for(I v=0;v<=1;v++)for(I u=0;u<=1;u++){
            double X=x+u*s-cam.x,Z=z+v*s-cam.z;
            double forward=X*dx+Z*dz,right=-X*dz+Z*dx;
            for(double y:{double(lo[v*row+u])-cam.eye,double(hi[v*row+u])-cam.eye}){
                double a=t*(cs*forward-sn*y)+.0001,b=sn*forward+cs*y;
                flags|=(a>=right)|((a>=-right)<<1)|((a>=b)<<2)|((a>=-b)<<3);
            }
            if(flags==15)return true;
        }
        return false;
    }
    static Point mix(Point a,Point b,I i,I n){
        float t=float(i)/n;
        return {line(a.x,b.x,t),line(a.y,b.y,t),line(a.z,b.z,t)};
    }
    void triangle(Point a,Point b,Point c){
        if(m.sent>=cam.cap){++m.overflow;return;}
        auto* p=stream+3*m.sent++;
#if H10_FLAGS & 1
        p[0].set(a.x-16384,a.y,a.z-16384,1);
        p[1].set(b.x-16384,b.y,b.z-16384,1);
        p[2].set(c.x-16384,c.y,c.z-16384,1);
#else
        for(auto v:{a,b,c}){
#if H5_DIRECT
            p++->set(v.x-16384,v.y,v.z-16384,1);
#else
            *p++={v.x-16384,v.y,v.z-16384,1,1,1,1,1};
#endif
        }
#endif
    }
    // Subdivide both perpendicular legs, preserving the original anti-diagonal and its plane.
    void face(Point a,Point b,Point c,I nx,I nz){
        if(nx==1&&nz==1){H6_SPAN(SimpleFace);triangle(a,b,c);return;}
        H6_SPAN(SplitFace);
        Point first=mix(a,c,1,nz);
        for(I u=0;u<nx;u++)triangle(mix(a,b,u,nx),mix(a,b,u+1,nx),first);
        for(I v=1;v<nz;v++)triangle(mix(a,c,v,nz),b,mix(a,c,v+1,nz));
    }
    I ratio(I e,I i,I j){
        H6_SPAN(Adjacency);
        I k=nodeAt(e,i,j);
        if(k<0)return 1;
        I f=nodes[k].f;
        if constexpr(Stats){m.two+=f==2;m.four+=f==4;}return f;
    }
    void emit(I e,I i,I j,[[maybe_unused]] I source=-1){
        if constexpr(Stats)++extras[18];
        I k=nodeAt(e,i,j);
        if(k>=0){
            I f=nodes[k].f;
#if H5_FAST && defined_ee
            // Descendants stay in this XZ footprint. Preserve the contact
            // chain even for an empty or backwards view.
            I span=4<<e;
            float cx=i*span-clip.x+.5f*span,cz=j*span-clip.z+.5f*span;
            if(cam.all!=1&&horizontal(cx,cz,.5f*span)<0){
                if constexpr(Stats)++extras[20];
                return;
            }
#endif
            for(I a=0;a<f;a++)for(I b=0;b<f;b++)emit(desc[e],i*f+a,j*f+b,positions[k]);
            return;
        }
        I s=1<<e,X=i*s*4,Z=j*s*4;
        I tile=counting?0:m.tiles;
        ++m.tiles;
#if H8_OPT & 8
        // The parent was just resolved by the caller. Its dense index is
        // valid until the next start(), including all prefix searches.
        I slot=source;
        const Grid* g=e==8?nullptr:&grids[slot];
        I f=e==8?1:1<<(asc[e]-e);
        I row=g?4*f+1:129;
        I offset=4*((j%f)*row+i%f);
        const float* h=g?g->h.data()+offset:base+4*(j*129+i);
        if constexpr(Stats)m.changedTiles+=g&&(local?(g->touched&(1u<<((j%f)*f+(i%f))))!=0:g->dirty);
#else
        I row;bool dirty;
        auto h=parent(e,i,j,row,dirty);
        if constexpr(Stats)m.changedTiles+=dirty;
        I f=e==8?1:1<<(asc[e]-e);
        I slot=e==8?-1:at(asc[e],i/f,j/f);
        const Grid* g=e==8?nullptr:&grids[slot];
#endif
        const float *lo=h,*hi=h;
        if(g&&cam.all==2){lo=g->lo.data()+(h-g->h.data());hi=g->hi.data()+(h-g->h.data());}
#if H5_FAST
        U visibleCells=visibility(e,i,j,slot,X,Z,s,lo,hi,row);
        if constexpr(Stats)m.rejected+=16-__builtin_popcount(visibleCells);
#ifdef _EE
        bool contact=!counting&&!captured&&std::abs(float(X+2*s)-clip.x)<=2*s+band&&
            std::abs(float(Z+2*s)-clip.z)<=2*s+band&&X<=cam.x&&cam.x<=X+4*s&&Z<=cam.z&&cam.z<=Z+4*s;
        if(!visibleCells&&!contact)return;
        tile=contact?0:1;captured|=contact;
#endif
#endif
        auto& t=output[tile];
        t.x=float(X);t.z=float(Z);t.s=float(s);t.aux=0;
        // A complete cut has no collapsed odd vertices. Keep the one
        // contact tile for probe(), read every other height in place.
        bool direct=(H10_FLAGS&1)&&take>=n&&tile!=0;
        const float* heights=direct?h:t.grid;I pitch=direct?row:5;
        if(!counting&&!direct)for(I z=0;z<5;z++)for(I x=0;x<5;x++){
            I px=4*(i%f)+x,pz=4*(j%f)+z;
            t.grid[z*5+x]=h[z*row+x];
#if !H5_FAST || !defined_ee
            t.mask[z*5+x]=!g||(g->ph[0]==cam.duration&&
               ((px%f==0&&pz%f==0)||weight(*g,px,pz,4*f)==cam.duration));
#endif
            // Only odd edge vertices lose a neighbour on a prefix cut.
            // A finer child cannot meet this edge without the removed support.
            if(take<n&&g&&((px^pz)&1)){
                I a=i/2,b=j/2,r=0;
                if(px==0||px==8){a+=px?1:-1;r=row;}
                else if(pz==0||pz==8){b+=pz?1:-1;r=1;}
                if(r&&at(e+1,a,b)>=0&&nodeAt(e+1,a,b)<0){
                    auto ptr=h+z*row+x;
                    t.grid[z*5+x]=.5f*(ptr[-r]+ptr[r]);
                    t.mask[z*5+x]=0;if constexpr(Stats)++extras[16];
                }
            }
#if H5_FAST && H5_VALIDATE
            if(cam.all==2)assert(t.grid[z*5+x]>=lo[z*row+x]&&t.grid[z*5+x]<=hi[z*row+x]);
#endif
        }
        const I w=ratio(e,i-1,j),east=ratio(e,i+1,j),north=ratio(e,i,j-1),south=ratio(e,i,j+1);
#if H10_FLAGS & 128
        const I index=e==8?(i%9)*9+j%9:81+slot*4+(i&1)*2+(j&1);
        auto& last=prior[index];
        const bool full=!counting&&take>=n&&!emergency;
        if(full){
            U id=code(e,i,j),shape=visibleCells|U(w<<16|east<<19|north<<22|south<<25);
            bool dirty=g&&(g->touched&(1u<<((j&1)*2+(i&1))));
            if(!dirty&&complete==frame-1&&last.stamp==complete&&last.key==id&&last.shape==shape&&
               last.offset==m.sent&&m.sent+last.count<=cam.cap){
                last.stamp=frame;m.sent+=last.count;reusedTriangles+=last.count;
                return;
            }
            last={id,shape,frame,m.sent,0};
        }
#endif
        if constexpr(Stats)m.stored+=32+4*(w+east+north+south-4);
#if !H5_FAST
        if(!visible(X,Z,4*s)){if constexpr(Stats)m.rejected+=16;return;}
#endif
        for(I z=0;z<4;z++)for(I x=0;x<4;x++){
#if H5_DIRECT && (H8_OPT & 1)
            // A plain visible row has ten distinct corners for 24 emitted
            // vertices. Expand it once, in the original anti-diagonal order.
            if(!x&&!counting&&(w|east)==1&&(z!=0||north==1)&&(z!=3||south==1)
               &&((visibleCells>>(4*z))&15)==15&&m.sent+8<=cam.cap){
                alignas(16) Record pair[10];
                for(I v=0;v<2;v++)for(I u=0;u<5;u++)
                    pair[5*v+u].set(X+u*s-16384,heights[pitch*(z+v)+u],Z+(z+v)*s-16384,1);
                auto* dst=stream+m.sent*3;
                asm volatile(
                    "lq $8,0(%0)\n\t" "lq $9,16(%0)\n\t" "lq $10,80(%0)\n\t" "lq $11,96(%0)\n\t"
                    "sq $8,0(%1)\n\t" "sq $9,16(%1)\n\t" "sq $10,32(%1)\n\t" "sq $11,48(%1)\n\t" "sq $10,64(%1)\n\t" "sq $9,80(%1)\n\t"
                    "lq $8,32(%0)\n\t" "lq $10,112(%0)\n\t"
                    "sq $9,96(%1)\n\t" "sq $8,112(%1)\n\t" "sq $11,128(%1)\n\t" "sq $10,144(%1)\n\t" "sq $11,160(%1)\n\t" "sq $8,176(%1)\n\t"
                    "lq $9,48(%0)\n\t" "lq $11,128(%0)\n\t"
                    "sq $8,192(%1)\n\t" "sq $9,208(%1)\n\t" "sq $10,224(%1)\n\t" "sq $11,240(%1)\n\t" "sq $10,256(%1)\n\t" "sq $9,272(%1)\n\t"
                    "lq $8,64(%0)\n\t" "lq $10,144(%0)\n\t"
                    "sq $9,288(%1)\n\t" "sq $8,304(%1)\n\t" "sq $11,320(%1)\n\t" "sq $10,336(%1)\n\t" "sq $11,352(%1)\n\t" "sq $8,368(%1)\n\t"
                    : : "r"(pair),"r"(dst) : "$8","$9","$10","$11","memory");
                m.sent+=8;
                if constexpr(Stats)perLevel[e]+=8;
                break;
            }
#endif
            I a=X+x*s,b=Z+z*s;
#if H5_FAST
            if(!(visibleCells&(1u<<(4*z+x))))continue;
#else
            if constexpr(Stats)++m.cellTests;
            if(!visible(a,b,s)){if constexpr(Stats)++m.rejected;continue;}
            if(cam.all==2){
                if constexpr(Stats)++extras[6];
                if(!intersects(a,b,s,lo+z*row+x,hi+z*row+x,row)){if constexpr(Stats)++m.rejected;continue;}
            }
#endif
            I top=z==0?north:1,left=x==0?w:1,right=x==3?east:1,bottom=z==3?south:1;
            if(counting){m.sent+=top+left+right+bottom-2;continue;}
#if H6_BATCH && H5_DIRECT
            if((top|left|right|bottom)==1&&m.sent+2<=cam.cap){
                H6_SPAN(SimpleFace);
                auto* p=stream+3*m.sent;m.sent+=2;
                auto* cell=heights+z*pitch+x;
                float l=a-16384,r=l+s,u=b-16384,v=u+s;
                p[0].set(l,cell[0],u,1);p[1].set(r,cell[1],u,1);p[2].set(l,cell[pitch],v,1);
                p[3].set(r,cell[pitch+1],v,1);p[4].set(l,cell[pitch],v,1);p[5].set(r,cell[1],u,1);
                if constexpr(Stats)perLevel[e]+=2;
                continue;
            }
#endif
            const auto pt=[&](I u,I v){return Point{float(a+u*s),heights[(z+v)*pitch+x+u],float(b+v*s)};};
            face(pt(0,0),pt(1,0),pt(0,1),top,left);
            face(pt(1,1),pt(0,1),pt(1,0),bottom,right);
            I more=top+left+right+bottom-4;
            if constexpr(Stats){m.extra+=more;perLevel[e]+=2+more;}
        }
#if H10_FLAGS & 128
        if(full)last.count=m.sent-last.offset;
#endif
    }
    void rewind(){
#if H5_FAST
        captured=false;
#endif
        m.sent=m.extra=m.overflow=m.tiles=m.stored=m.cellTests=m.rejected=m.changedTiles=m.two=m.four=0;
        std::fill_n(perLevel,9,0);
    }
    void pack(){
        H6_SPAN(Emit);
        for(I i=std::max(cam.u/1024,(I(cam.x)-cam.r)/1024);i<std::min((cam.u+cam.n)/1024,(I(cam.x)+cam.r)/1024+1);i++)
            for(I j=std::max(cam.v/1024,(I(cam.z)-cam.r)/1024);j<std::min((cam.v+cam.n)/1024,(I(cam.z)+cam.r)/1024+1);j++)emit(8,i,j);
        if constexpr(!Stats)return;
        m.packets=(m.sent+31)/32;
        m.tri2=perLevel[1];m.tri4=perLevel[2];m.tri8=perLevel[3];m.tri16=perLevel[4];
        m.tri32=perLevel[5];m.tri64=perLevel[6];m.tri128=perLevel[7];m.tri256=perLevel[8];
        m.stores=m.vertices*4;
    }
};
}
