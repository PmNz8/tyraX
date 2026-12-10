// Standalone native guest. No Python decisions injected after each seed.
#include "config.hpp"
#include "adapter.hpp"
#include "budget.hpp"
#include <malloc.h>
#include <zlib.h>
#include <cstring>
#include <graph.h>
// Count exposed calls and command qwords. Referenced streams are separate.
static unsigned calls,commands,waits,insideWait,zeroSize;
#if H5_VALIDATE
#define WRAP_SEND(NAME) \
extern "C" unsigned __real_##NAME(const void*,unsigned,bool*); \
extern "C" unsigned __wrap_##NAME(const void* chain,unsigned n,bool* copied){ \
    ++calls;commands+=n;zeroSize+=!n;return __real_##NAME(chain,n,copied); }
WRAP_SEND(_ZN4Tyra9Vif1Queue6submitEPKvjPb)
WRAP_SEND(_ZN4Tyra9Vif1Queue11submitOwnedEPKvjPb)
extern "C" void __real__ZN4Tyra9Vif1Queue7waitForEj(unsigned);
extern "C" void __wrap__ZN4Tyra9Vif1Queue7waitForEj(unsigned seq){
    unsigned a=tx::stamp();__real__ZN4Tyra9Vif1Queue7waitForEj(seq);
    insideWait+=tx::stamp()-a;++waits;
}
#endif
extern "C" unsigned __malloc_max_total_mem;
extern "C" const unsigned char input[],inputEnd[];
asm(".section .rodata\n.balign 64\n.global input\ninput:\n.incbin \"input.bin\"\n.global inputEnd\ninputEnd:\n.previous");
namespace {
using namespace study;
using tx::stamp;
struct Tape {U id,arm,first,length,limit,bytes,screen,pad;};
struct Frame {
    double x,z,eye,h,yaw,pitch,rad,angle;
    U i,px,pz,dir,tilt,model,ready,n,plans,phases,choice,tri,blend,prepared,seed,discarded,limit,boost;
    const Mark* keys()const{return reinterpret_cast<const Mark*>(this+1);}
    const Mark* states()const{return keys()+ready;}
    const Frame* next()const{return reinterpret_cast<const Frame*>(states()+(seed?n:0));}
};
static_assert(sizeof(Frame)==136&&sizeof(Tape)==32&&sizeof(Mark)==8);
struct Banks {
    U guard[16];
    Record buf[3*7168];
    U tail[16];
};
struct Pools {
    Planner picker;Surface mesh;
    Mark ready[Max];Node nodes[Max];const float* raw[Max];
    Tile tiles[H5_FAST?2:81+3*Max];
    alignas(64) Banks banks[2];
};
static Pools pool;
static const float* base;
static const float* pages;
static U pageCount;
static FILE* logFile;
static FILE* checks;
#if H6_PROFILE
static FILE* profile;
#endif
static U maxStack,rootSP,highHeap,heapBase;
static unsigned overhead[256];
static U keys[Max];
#if H5_VALIDATE
static float audit[3*7168];
constexpr U auditBytes=sizeof(audit);
#else
constexpr U auditBytes=0;
#endif
static U stable[2],sizes[2];
static bool owned[2];
static U digest(const void* ptr,U n){return crc32(0,static_cast<const Bytef*>(ptr),n);}
inline U stack(){U s;asm volatile("move %0,$sp":"=r"(s));return s;}
inline void mark(){maxStack=std::max(maxStack,rootSP-stack());}
void append(FILE* f,const void* ptr,U bytes){
    if(f&&fwrite(ptr,1,bytes,f)!=bytes){printf("H4 write failed\n");SleepThread();}
}
void record(const U* ptr,U n){append(logFile,ptr,n*4);}
void fail(U why,U id,U frame){
    const U error[]={0xBAD44444,why,id,frame};record(error,4);
    if(logFile)fflush(logFile);
    printf("H4 FAIL %u %u %u\n",why,id,frame);
    if(FILE* errorFile=fopen("host:H4.fail","wb")){append(errorFile,error,sizeof(error));fclose(errorFile);}
    SleepThread();
}
void prepare(){
    for(auto& g:pool.mesh.grids){g.h.reserve(81);g.lo.reserve(81);g.hi.reserve(81);}
    for(auto& b:pool.banks)for(U i=0;i<16;i++)b.guard[i]=b.tail[i]=0x57cde4a9;
}
void links(const Frame& f){
    auto& p=pool.picker;
    for(U i=0;i<f.ready;i++){
        Mark a=f.keys()[i];
        assert(U(a.q)<pageCount);
        pool.ready[i]={a.k,a.q+1};
    }
    if(f.seed){
        p.present.clear();
        for(U i=0;i<f.ready;i++)p.present.add(i,pool.ready);
        std::copy_n(f.states(),f.n,p.active);p.n=f.n;
    }else p.advance(pool.ready,f.ready,f.boost);
    for(I i=0;i<p.n;i++){
        auto [key,q]=p.active[i];I e=level(key),x=ix(key),z=iz(key);
        I idx=p.present.get(bank(key),pool.ready)-1;
        if(idx<0)fail(1,key,f.i);
        pool.nodes[i]={e,x,z,2,q};
        pool.raw[i]=pages+4225*idx+65*((z*8)%64)+(x*8)%64;
    }
}
U validate(const Tape& tape,const Frame& f,U kind,bool preflight){
    auto& s=pool.mesh;auto& p=pool.picker;auto& m=s.m;
    auto& b=pool.banks[f.i&1];
    U bad=0;
    for(U i=0;i<16;i++)if(b.guard[i]!=0x57cde4a9||b.tail[i]!=0x57cde4a9)fail(2,tape.id,f.i);
    if(U(p.n)!=f.n||digest(p.active,8*p.n)!=f.phases)bad|=1;
    for(I i=0;i<p.count;i++)keys[i]=p.plan[i].k;
    if(U(p.count)!=f.plans||digest(keys,4*p.count)!=f.choice)bad|=2;
    if(U(m.sent)!=f.tri||(Stats&&U(s.extras[7])!=f.discarded))bad|=4;
    if(Stats&&(U(m.vertices)!=f.blend||U(m.newGrid)!=f.prepared))bad|=8;
    if(m.overflow||U(m.sent)>f.limit||m.tiles>81+3*Max)fail(3,tape.id,f.i);
#if H5_VALIDATE
    if(preflight){
        const U prefix[]={tape.id,f.i,kind,U(p.n),U(m.sent),bad};
        append(checks,prefix,sizeof(prefix));
        for(I i=0;i<p.n;i++){
            const auto& g=s.grids[s.positions[i]];
            for(auto* a:{g.h.data(),g.lo.data(),g.hi.data()})append(checks,a,324);
        }
        for(I j=0;j<3*m.sent;j++)audit[j]=s.stream[j].y;
        append(checks,audit,12*m.sent);
        std::int16_t coords[2*128];
        for(I i=0;i<m.sent*3;i+=128){
            I n=std::min<I>(128,m.sent*3-i);
            for(I j=0;j<n;j++){
                Record r=s.stream[i+j];
                coords[j*2]=I(r.x);coords[j*2+1]=I(r.z);
                if(r.x!=coords[j*2]||r.z!=coords[j*2+1]||r.w!=1
#if !H5_DIRECT
                   ||r.g!=1||r.r!=1||r.b!=1||r.a!=1
#endif
                )fail(4,tape.id,f.i);
            }
            append(checks,coords,n*4);
        }
    }
#endif
    return bad;
}
void sequence(const Tape& tape,U kind,U rep){
    auto& p=pool.picker;auto& s=pool.mesh;
    p.reset({0,0,32768,4096,7168,192,972,16,3,1});p.tilt=-1;
    s.local=true;s.arithmetic=H5_MODE==7?1:2;
    const Frame* step=reinterpret_cast<const Frame*>(&tape+1);
    bool init=true;
    for(U k=0;k<tape.length+(tape.first?1:0);k++,step=step->next()){
        const Frame& f=*step;
        assert(f.ready<=Max&&f.n<=Max&&f.plans<=Max&&f.i==tape.first+k-(tape.first?1:0));
        Camera c{f.x,f.z,f.rad,f.angle,f.eye,4096,0,0,32768,16,I(f.limit),2,init};
        if(!init&&U(p.model)!=f.model){p.x=p.z=p.h=p.dir=p.tilt=-1;p.count=0;}
        p.model=f.model;
        if(f.seed){p.x=f.px;p.z=f.pz;p.dir=f.dir;p.tilt=f.tilt;}
        init=false;
        U bi=f.i&1;
        if(owned[bi])fail(11,tape.id,f.i);
        if(H5_VALIDATE&&sizes[bi]&&digest(pool.banks[bi].buf,sizes[bi])!=stable[bi])fail(12,tape.id,f.i);
        U seq0=Tyra::Vif1Queue::lastSequence(),stall0=tx::view.core.getStallTotal();
        U frame=stamp();
#if H6_PROFILE
        std::memset(Span::bins,0,sizeof(Span::bins));
#endif
        if(!f.seed)tx::begin(f.x,f.z,f.eye,f.rad,f.angle);
        U a=stamp();
        p.choose(f.x,f.z,f.h,f.yaw,f.pitch);
        U b=stamp();
        links(f);
        U d=stamp();
        s.start(c,pool.nodes,p.n,base,pool.tiles,pool.banks[f.i&1].buf);
        s.bake(pool.raw);
        U e=stamp();
        if(f.seed)continue;
        Budget{s,p}.submit(true);
        double ground=probe(s,f.x,f.z);
        U h=stamp();
#if H5_DIRECT
        auto* vertices=s.stream;
#else
        auto* vertices=tx::vertices;
        for(I j=0;j<3*s.m.sent;j++){
            const auto& v=s.stream[j];tx::vertices[j].set(v.x,v.y,v.z,v.w);
        }
#endif
        if(H5_VALIDATE&&((U(vertices)&63u)||(U(s.stream)&63u)))fail(13,tape.id,f.i);
        U initial=H5_VALIDATE?digest(vertices,48*s.m.sent):0;
        owned[bi]=true;
        waits=commands=calls=insideWait=zeroSize=0;
        U u=stamp();
        tx::send(3*s.m.sent,vertices);
        U v=stamp();
        U submitted=calls,qwords=commands,waitTicks=insideWait,waitCount=waits,unknown=zeroSize;
        Tyra::Vif1Queue::drain();
        U w=stamp();
        tx::view.core.sync.align3D();
        U y=stamp();
        owned[bi]=false;
        tx::finish();
        U z=stamp();
        auto& m=s.m;auto* x=s.extras;
        U stall=tx::view.core.getStallTotal()-stall0;
        U chains=Tyra::Vif1Queue::lastSequence()-seq0;
        mark();
        U bad=validate(tape,f,kind,rep==0);
        U hash=digest(vertices,48*m.sent);
        if(H5_VALIDATE){
            if(initial!=hash)fail(14,tape.id,f.i);
            sizes[bi]=3*sizeof(Record)*m.sent;stable[bi]=digest(s.stream,sizes[bi]);
        }
        U active=0,changed=0;
        for(I i=0;i<p.n;i++)active+=p.active[i].q<16;
        for(I i=0;i<p.n;i++)changed+=s.grids[s.positions[i]].dirty;
        U Y[2];memcpy(Y,&ground,8);
        U row[]={0x344c4f47,tape.id,f.i,kind,rep,bad,hash,Y[0],Y[1],
            z-frame,a-frame,b-a,d-b,e-d,h-e,h-a,u-h,v-u,w-v,y-w,y-a,z-y,stall,
            U(m.sent),U(m.vertices),U(m.newGrid),U(m.retained),U(m.cellTests),U(m.extra),
            U(p.tests),U(p.support),U(p.probes),U(p.count),U(p.n),active,changed,
            U(x[1]),U(x[2]),U(x[7]),U(x[8]),U(x[12]),U(x[13]),U(x[6]),U(x[15]),
            chains,U(malloc_usable_size(s.grids[0].h.data())),__malloc_max_total_mem,U(sbrk(0)),maxStack,
            U(f.ready),U(m.tiles),U(m.sourceReads),U(m.coarse),U(x[11]),U(x[16]),U(m.lookup),
            submitted,qwords,waitTicks,waitCount,unknown,U(m.stored),U(m.rejected),U(x[10]),
            U(x[18]),U(x[19]),U(x[20]),U(x[21]),U(f.limit),bi,U(x[17]),U(x[9])};
        static_assert(sizeof(row)==72*4);
        record(row,72);
#if H6_PROFILE
        append(profile,Span::bins,sizeof(Span::bins));
#endif
        if(bad)fail(100+bad,tape.id,f.i);
    }
}
void sweep(U r){
    const auto* words=reinterpret_cast<const U*>(input);
    auto* tp=reinterpret_cast<const Tape*>((U(pages)+16900*pageCount+15)&~15u);
    for(U i=0;i<words[1];i++){
        const auto& t=*tp;assert(i==t.id);
        if((H5_SCOPE==0&&t.screen)||(H5_SCOPE==1&&t.arm!=2)||(H5_SCOPE==2&&t.arm==2)||H5_SCOPE==3)
            sequence(t,H5_MODE,r);
        tp=reinterpret_cast<const Tape*>(reinterpret_cast<const B*>(tp+1)+tp->bytes);
        fflush(logFile);
    }
    assert(reinterpret_cast<const B*>(tp)==inputEnd);
}
}
int main(){
    rootSP=stack();heapBase=__malloc_max_total_mem;
    auto header=reinterpret_cast<const U*>(input);
    base=reinterpret_cast<const float*>(input+16);
    pages=base+16641;pageCount=header[2];
    assert(header[0]==0x48354545&&header[3]==66564);
    tx::init();
    U rx=__malloc_max_total_mem;
    prepare();highHeap=__malloc_max_total_mem;
    logFile=fopen("host:H4.bin","wb");
#if H6_PROFILE
    profile=fopen("host:H6.profile","wb");assert(profile);
#endif
    if(!logFile){printf("H4 host output unavailable\n");SleepThread();}
    const bool shortRun=H5_VALIDATE;
    if(shortRun){checks=fopen("host:H4.check","wb");if(!checks)fail(5,0,0);}
    U reserve=0;
    for(auto& g:pool.mesh.grids)reserve+=malloc_usable_size(g.h.data())+malloc_usable_size(g.lo.data())+malloc_usable_size(g.hi.data());
    for(U& val:overhead){U t=stamp();val=stamp()-t;}
    auto ab=GetTimerSystemTime();U aa=stamp();
    for(int i=0;i<4;i++)graph_wait_vsync();
    U ac=stamp();auto ad=GetTimerSystemTime();
    const U meta[]={0x35484545,1,72,header[1],pageCount,U(inputEnd-input),sizeof(pool),sizeof(Planner),
        sizeof(Surface),sizeof(Grid),sizeof(Banks),sizeof(pool.tiles),H5_DIRECT?0:344064,sizeof(tx::bags),
        sizeof(tx::view),sizeof(tx::pipe),sizeof(Frame),sizeof(tx::info),sizeof(tx::paint),sizeof(Node),sizeof(Record),
        sizeof(Mark),sizeof(Tile),sizeof(pool.raw),rootSP,heapBase,rx,highHeap,reserve,U(sbrk(0)),__malloc_max_total_mem,
        U(tx::view.core.getSettings().getWidth()),U(tx::view.core.getSettings().getRenderHeightF()),
        U(tx::view.core.getSettings().getRefreshRate()*1000),U(tx::view.core.renderer3D.getFov()*100),
        U(tx::view.core.getSettings().getNear()*10000),U(tx::view.core.getSettings().getFar()),U(auditBytes+sizeof(keys)+sizeof(overhead)),
        sizeof(tx::model),sizeof(tx::constant),ac-aa,U(ad-ab),U(Tyra::Vif1Queue::lastSequence()),U(sizeof(tx::eye))};
    static_assert(sizeof(meta)==44*4);
    record(meta,44);record(overhead,256);fflush(logFile);
    U ca=stamp();auto wall=GetTimerSystemTime();
    if(shortRun)sweep(0);
    auto delta=GetTimerSystemTime()-wall;U cb=stamp();
    if(checks){fclose(checks);checks=nullptr;}
    if(!shortRun)for(U r=1;r<=4;r++)sweep(r);
    auto& q=tx::pipe.core.qbufferRenderer;
    U maxQ=0;
    for(U i=0;i<q.kPacketCount;i++)maxQ+=q.packets[i]->max_qwords_count;
    const U tail[]={0x34454e44,cb-ca,U(delta),U(delta>>32),__malloc_max_total_mem,U(sbrk(0)),maxStack,
                    q.kPacketCount,maxQ,sizeof(packet2_t),q.packetSize,U(shortRun)};
    record(tail,12);fclose(logFile);
#if H6_PROFILE
    fclose(profile);
#endif
    FILE* end=fopen("host:H4.done","wb");
    if(end){append(end,tail,sizeof(tail));fclose(end);}
    printf("H4 completed\n");SleepThread();return 0;
}
