// Portable cut and height kernels. Platform I/O, timing and observations are external.
#pragma once
#include <algorithm>
#include <cstdint>
#include <cassert>
namespace h2 {
using I=std::int32_t;
using U=std::uint32_t;
using W=std::uint64_t;
using B=std::uint8_t;
static_assert(sizeof(float)==4);
constexpr I Max=181, Roots=81, Leaves=Roots+Max*3;
constexpr U None=~0u;
constexpr U key(I l,I i,I j) {
    return i<0||j<0||i>4095||j>4095?None:(U(l+1)<<24)|(U(i)<<12)|U(j);
}
constexpr I level(U k){return I(k>>24)-1;}
constexpr I X(U k){return I((k>>12)&4095u);}
constexpr I Z(U k){return I(k&4095u);}
constexpr U page(U k,I cells){return key(level(k),X(k)/(cells/8),Z(k)/(cells/8));}
constexpr U side(U k,int d) {
    return key(level(k),X(k)+(d==1)-(d==0),Z(k)+(d==3)-(d==2));
}
struct Input {I x,z,h,yaw,r,u,v,n,cap,p,axis,guard,x1024,z1024;};
struct Counts {
    I visited,supports,order,active,tiles,stitched,extra,prepared,written,ready,probes,commands;
};
struct Published {
    U id;
    B phase[5]; // own, west, east, north, south
    B pad[3];
    float grid[81];
};
static_assert(sizeof(Input)==56&&sizeof(Counts)==48&&sizeof(Published)==336);
struct Ready {U id; const float* samples;};
struct Candidate {
    W score;U id;
    bool operator<(const Candidate& other)const {
        return score!=other.score?score>other.score:id>other.id;
    }
};
struct Entry {U id;I phase;};
struct Index {
    // At most 256 present items. Hash into a fixed local table, confirmed by full key.
    struct Slot {U id;I pos;};
    Slot slots[512];
    void clear(){for(auto& s:slots)s.id=None;}
    I locate(U id,Counts& c)const{
        I i=I((id*2654435761u)>>23);
        while(true){
            ++c.probes;
            if(slots[i].id==None||slots[i].id==id)return i;
            i=(i+1)&511;
        }
    }
    void add(U id,I pos,Counts& c){slots[locate(id,c)]={id,pos};}
    I find(U id,Counts& c)const{
        if(id==None)return -1;
        const auto& s=slots[locate(id,c)];
        return s.id==None?-1:s.pos;
    }
};
struct Core {
    Input in{},prev{};
    Counts c{};
    Entry state[Max],next[Max];
    U desired[Max],tiles[Leaves];
    Published grids[Max];
    Index selected,resident,active;
    Candidate heap[Roots+Max*4];
    I size=0,count=0,used=0;
    void reset(){count=used=0;prev.r=0;active.clear();}
    bool within(U k)const{
        if(k==None)return false;
        int s=16<<level(k);
        return in.u<=X(k)*s&&X(k)*s<in.u+in.n&&in.v<=Z(k)*s&&Z(k)*s<in.v+in.n;
    }
    template<class F> void parents(U k,F fn)const{
        if(level(k)==6)return;
        I x=X(k)/2,z=Z(k)/2,l=level(k)+1;
        for(U a:{key(l,x,z),key(l,x+(X(k)%2?1:-1),z),key(l,x,z+(Z(k)%2?1:-1))})
            if(within(a))fn(a);
    }
    template<class F> void roots(I x,I z,F fn)const{
        for(I i=std::max(in.u/1024,(x-in.r)/1024);i<std::min((in.u+in.n)/1024,(x+in.r)/1024+1);i++)
            for(I j=std::max(in.v/1024,(z-in.r)/1024);j<std::min((in.v+in.n)/1024,(z+in.r)/1024+1);j++)fn(key(6,i,j));
    }
    template<class F> void children(U k,F fn)const{
        for(I i=0;i<2;i++)for(I j=0;j<2;j++)fn(key(level(k)-1,X(k)*2+i,Z(k)*2+j));
    }
    void push(U k){
        static constexpr I dx[]={1,1,0,-1,-1,-1,0,1},dz[]={0,1,1,1,0,-1,-1,-1};
        ++c.visited;
        I s=16<<level(k),x=X(k)*s+s/2-in.x,z=Z(k)*s+s/2-in.z;
        I a=std::max(0,std::abs(x)-s/2),b=std::max(0,std::abs(z)-s/2);
        if(a*a+b*b>in.r*in.r)return;
        I dot=x*dx[in.yaw]+z*dz[in.yaw],cross=std::abs(z*dx[in.yaw]-x*dz[in.yaw]);
        I mult=in.axis?(std::abs(dot)>=cross?1:4):(dot>=cross?1:dot>0?3:6);
        W score=(W((x*x+z*z)*mult+in.h*in.h/4+1)<<12)/W(s*s);
        assert(size<Roots+4*Max);
        heap[size++]={score,k};
        std::push_heap(heap,heap+size);
    }
    void accept(U k){
        if(used>=in.cap||selected.find(k,c)>=0)return;
        parents(k,[&](U a){++c.supports;accept(a);});
        if(used>=in.cap)return;
        selected.add(k,used,c);desired[used++]=k;
        if(level(k))children(k,[&](U a){push(a);});
    }
    void choose(){
        if(prev.x==in.x&&prev.z==in.z&&prev.yaw==in.yaw&&prev.h==in.h&&prev.r==in.r)return;
        prev=in;used=size=0;
        selected.clear();
        roots(in.x,in.z,[&](U k){push(k);});
        while(size&&used<in.cap){
            std::pop_heap(heap,heap+size);
            U k=heap[--size].id;
            accept(k);
        }
    }
    I phase(U k){
        I i=active.find(k,c);
        return i<0?0:state[i].phase;
    }
    void step(){
        bool locked[Max]={};
        for(I i=0;i<count;i++)parents(state[i].id,[&](U a){
            I j=active.find(a,c);assert(j>=0&&state[j].phase==8);locked[j]=true;
        });
        I n=0;
        for(I i=0;i<count;i++){
            auto old=state[i];
            I f=locked[i]||selected.find(old.id,c)>=0?std::min(8,old.phase+1):old.phase-1;
            if(f){
                next[n]={old.id,f};
                if(n!=i)grids[n]=grids[i];
                ++n;
            }
        }
        for(I i=0;i<used;i++){
            U k=desired[i];
            if(resident.find(page(k,in.p),c)<0)continue;
            ++c.ready;
            if(n>=in.cap||c.prepared>=4||phase(k))continue;
            bool ok=true;
            parents(k,[&](U a){if(phase(a)!=8)ok=false;});
            if(!ok)continue;
            grids[n].id=None;
            next[n++]={k,1};++c.prepared;
        }
        count=n;active.clear();
        for(I i=0;i<count;i++){state[i]=next[i];active.add(state[i].id,i,c);}
    }
    void grid(I i,const Ready* data){
        const auto k=state[i].id;
        auto& g=grids[i];
        B f=B(state[i].phase),sig[5]={f};
        for(int d=0;d<4;d++){
            U a=side(k,d);
            sig[1+d]=within(a)?std::min(f,B(phase(a))):f;
        }
        if(g.id==k&&std::equal(sig,sig+5,g.phase))return;
        ++c.written;
        g.id=k;std::copy(sig,sig+5,g.phase);
        int row=in.p+1;
        auto slot=resident.find(page(k,in.p),c);assert(slot>=0);
        auto p=data[slot].samples+(Z(k)*8%in.p)*row+X(k)*8%in.p;
        for(I z=0;z<9;z++)for(I x=0;x<9;x++){
            const float* v=p+z*row+x;
            const B q=(x&1)&&z==0?sig[3]:(x&1)&&z==8?sig[4]:(z&1)&&x==0?sig[1]:(z&1)&&x==8?sig[2]:f;
            I step=(z&1)?row-(x&1):(x&1);
            float coarse=(v[-step]+v[step])*.5f;
            g.grid[z*9+x]=q==8?*v:coarse+(*v-coarse)*(q*.125f);
        }
    }
    void emit(U k){
        if(phase(k)){children(k,[&](U a){emit(a);});return;}
        assert(c.tiles<Leaves);
        tiles[c.tiles++]=k;
        if(level(k)<0)return;
        int faces=0;
        for(int d=0;d<4;d++)faces+=phase(side(k,d))!=0;
        c.stitched+=faces!=0;c.extra+=4*faces;
    }
    Counts run(Input input,const Ready* data,I n){
        c={};in=input;
        assert(in.cap<=Max&&in.p>=32&&n<=256);
        in.x=std::min(in.x,in.u+in.n-1);in.z=std::min(in.z,in.v+in.n-1);
        if(in.guard&&prev.r){
            if(in.x<prev.x&&prev.x*1024-in.x1024<=128)in.x=prev.x;
            if(in.z<prev.z&&prev.z*1024-in.z1024<=128)in.z=prev.z;
        }
        choose();
        resident.clear();
        for(I i=0;i<n;i++)resident.add(data[i].id,i,c);
        step();
        for(I i=0;i<count;i++)grid(i,data);
        roots(input.x,input.z,[&](U k){emit(k);});
        c.order=used;c.active=count;c.commands=c.tiles+c.stitched;
        return c;
    }
};
}
