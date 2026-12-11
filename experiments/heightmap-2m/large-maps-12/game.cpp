// The standalone disc starts in chase view. Only diagnostics use HostFS.
#include "config.hpp"
#include "adapter.hpp"
#include "budget.hpp"
#include <malloc.h>
#include <zlib.h>
#include <cstring>
#include <graph.h>
#if H7_LOG==4
#include "allocations.hpp"
#endif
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
#include "residency.hpp"
#include "pilot.hpp"
#include "material.hpp"
#include "scene.hpp"
#include "entry.hpp"
#include "fence12.hpp"
#include <screenshot.h>
namespace {
using namespace study;
using tx::stamp;
struct Bank {
    U guard[16];Record buf[3*7168];U tail[16];
};
struct Pools {
    Planner picker;Surface mesh;
    Node nodes[Max];const float* raw[Max];Tile tiles[2];
    alignas(64) Bank banks[(H7_VARIANT&1)?1:2];
};
static Pools pool;
static Cache media;
static Pilot player;
static Material mat;
static Scene scene;
#include "measure.hpp"
static FILE* logFile;
static FILE* validation;
static FILE* capture;
#if H7_LOG==1 || H7_LOG==2
// Diagnostic ELF only. This extra data never exists in the DVD executable.
alignas(64) static B reportBuffer[14*1024*1024];
static U usedBytes;
#endif
static U rootSP,minSP;
inline U stack(){U s;asm volatile("move %0,$sp":"=r"(s));return s;}
static U digest(const void* ptr,U n){return crc32(0,static_cast<const Bytef*>(ptr),n);}
void fail(U why,U frame){
    printf("H6 FAIL %u %u\n",why,frame);
    if(logFile)fflush(logFile);
    if(FILE* error=fopen("host:H6.fail","wb")){fwrite(&why,4,1,error);fclose(error);}
    SleepThread();
}
void write(FILE* f,const void* data,U size){
#if H7_LOG==1 || H7_LOG==2
    if(f&&f==logFile){
        if(usedBytes+size>sizeof(reportBuffer))fail(41,usedBytes);
        std::memcpy(reportBuffer+usedBytes,data,size);usedBytes+=size;return;
    }
#endif
    if(f&&size&&fwrite(data,1,size,f)!=size)fail(8,size);
}
// Diagnostic only. Read the actual last scene in GS memory after the flip.
// In 32-bit mode a 16-line band can leave directly in RGBA order.
void photograph(U k){
    auto& core=tx::view.core;
    core.synchronizeFrame();core.sync.align2D();
    auto* fb=core.gs.getPreviousRealFrameBuffer();
    if(!fb||fb->width!=448||fb->height!=448||fb->psm!=0)fail(30,k);
#if (H10_FLAGS & 128) && (H7_LOG==1 || H7_LOG==2)
    alignas(64) static B band[448*16*4]; // capture cannot clobber retained positions
#else
    auto* band=pool.banks[(H7_VARIANT&1)?0:((k&1)^1)].buf;
#endif
    for(U y=0;y<448;y+=16){
        SyncDCache(band,reinterpret_cast<B*>(band)+448*16*4);
        if(!ps2_screenshot(band,fb->address/64,0,y,448,16,fb->psm))fail(31,k);
        InvalidDCache(band,reinterpret_cast<B*>(band)+448*16*4);
        write(capture,band,448*16*4);
    }
}
void publish(U frame,bool boost){
    auto& p=pool.picker;
    p.advance(media.ready,media.n,boost);
    for(I i=0;i<p.n;i++){
        auto [key,q]=p.active[i];I e=level(key),x=ix(key),z=iz(key);
        I idx=p.present.get(bank(key),media.ready)-1;
        if(idx<0||media.slots[idx].key!=bank(key))fail(1,frame);
        pool.nodes[i]={e,x,z,2,q};
        pool.raw[i]=media.slots[idx].h+65*((z*8)%64)+(x*8)%64;
    }
}
U check(U frame,I n,U initial){
    auto& b=pool.banks[(H7_VARIANT&1)?0:(frame&1)];
    for(U i=0;i<16;i++)
        if(b.guard[i]!=0x57cde4a9||b.tail[i]!=0x57cde4a9||mat.head[i]!=0x57cde4a9||mat.tail[i]!=0x57cde4a9)fail(2,frame);
    if(!H5_VALIDATE)return 0;
    U crc=digest(b.buf,16*n);
    if(crc!=initial)fail(3,frame);
    if(mat.texture)for(I j=0;j<n;j++)
        if(mat.uv[j].x!=b.buf[j].x/32||mat.uv[j].y!=b.buf[j].z/32||mat.uv[j].z!=1||mat.uv[j].w!=1)fail(4,frame);
    return crc;
}
}
#if H8_FREEZE
#include "frozen.hpp"
#else
int main(){
    using namespace study;
    const U entry=stamp();
    rootSP=minSP=stack();
    // The pinned linker reserves 128 KiB for main. Stay inside that block.
    for(U addr=rootSP-112*1024;addr<rootSP-256;addr+=4)
        *reinterpret_cast<volatile U*>(addr)=0xa58c22f7;
    U initialHeap=__malloc_max_total_mem;
    auto& s=pool.mesh;auto& p=pool.picker;auto& a=player;
    auto base=reinterpret_cast<const float*>(input);
    tx::init();measure(0);
    U rendererHeap=__malloc_max_total_mem;
    U route=0,limit=7168,texture=1,frames=0,prepare=0,detail=0;
    U chase=1,parts=H9_RENDER?3:0,policy=H9_POLICY,photos=0;
    if(FILE* f=fopen("host:H6.cfg","r")){
        if(fscanf(f,"%u %u %u %u %u %u %u %u %u %u",&route,&limit,&texture,&frames,&prepare,&detail,
                  &chase,&parts,&policy,&photos)!=10)fail(20,0);
        fclose(f);
    }
    if(route>28||limit>7168||limit<3000||texture>1||prepare>2000||frames>60000||chase>1||parts>3||policy>10||
       inputEnd-input<66564||(parts&&!chase))fail(21,0);
    printf("H6 boot route=%u limit=%u tex=%u steps=%u prepare=%u check=%u\n",route,limit,texture,frames,prepare,H5_VALIDATE);
#if H10_FLAGS & 512
    if(policy!=2&&policy!=10)fail(52,0);
#endif
    U m0=stamp();
    if(!media.dvd.mount())fail(5,0);
    U mount=stamp()-m0;
    printf("H6 mounted DVD type=%d pages=%u\n",sceCdGetDiskType(),media.dvd.lba);
    media.index();a.chase=chase;a.start(route);
    if(route>=24&&route<=26){
        constexpr double sites[][3]={{19328,13248,24},{9600,23936,-52},{32608,7488,175}};
        const auto& site=sites[route-24];
        a.x=site[0];a.z=site[1];a.heading=a.yaw=site[2];a.h=5;a.pitch=18;
    }
    measure(1);mat.init(texture);measure(2);
    U materialHeap=__malloc_max_total_mem;
    scene.init(input+66624,inputEnd-input-66624,parts);
    printf("H9 view=%u parts=%u policy=%u library=%u scene=%u heap=%u permanent=%u\n",
        chase,parts,policy,U(inputEnd-input-66624),U(sizeof(scene)),__malloc_max_total_mem,scene.permanent);
    p.reset({0,0,32768,4096,7168,192,972,16,3,1});
    s.local=true;s.arithmetic=2;
    U reserve=0;
    for(auto& g:s.grids)for(auto* arr:{&g.h,&g.lo,&g.hi}){arr->reserve(81);reserve+=malloc_usable_size(arr->data());}
    for(auto& b:pool.banks)for(U i=0;i<16;i++)b.guard[i]=b.tail[i]=0x57cde4a9;
    measure(3);
    U readyHeap=__malloc_max_total_mem;
    if(route){
        logFile=fopen("host:H6.bin","wb");
        if(detail)validation=fopen("host:H6.xyz","wb");
        if(photos)capture=fopen("host:H6.gs","wb");
        if(!logFile||(detail&&!validation)||(photos&&!capture))fail(6,0);
    }
    measure(4);
    auto t0=GetTimerSystemTime();U c0=stamp();
    for(I i=0;i<4;i++)graph_wait_vsync();
    U c1=stamp();auto t1=GetTimerSystemTime();
    const U meta[]={0x36484545,route,limit,texture,frames,prepare,detail,H5_VALIDATE,c1-c0,U(t1-t0),
        media.dvd.lba,mount,sizeof(pool),sizeof(Planner),sizeof(Surface),sizeof(Bank),sizeof(pool.tiles),sizeof(media),
        sizeof(media.slots),sizeof(Drive),sizeof(media.dvd.staging),sizeof(mat),sizeof(mat.chunks),sizeof(mat.uv),
        sizeof(player),sizeof(pad),sizeof(tx::bags),sizeof(tx::view),sizeof(tx::pipe),reserve,
        rootSP,initialHeap,rendererHeap,materialHeap,readyHeap,__malloc_max_total_mem,U(sbrk(0)),sizeof(Tyra::Texture),
        sizeof(Tyra::TextureData),U(tx::view.core.getSettings().getWidth()),U(tx::view.core.getSettings().getRenderHeightF()),
        U(tx::view.core.getSettings().getRefreshRate()*1000),U(tx::view.core.getSettings().getNear()*10000),
        U(tx::view.core.getSettings().getFar()),sizeof(Events)+16*sizeof(U)};
    write(logFile,meta,sizeof(meta));
    U previous=stamp(),lastFlip=previous;
    auto start=GetTimerSystemTime();
    bool owned=false;
    U lastTurn=0,lastLeg=0;
    [[maybe_unused]] double priorYaw=a.yaw;
#if H7_LOG==1 || H7_LOG==2
    summary.capacity=sizeof(reportBuffer);
#endif
    U played=0;
    Entry arrival;
    I commandStep=0;
#if H12_FENCE==2
    // The supplementary 40 m/s run shares the sparse long-turn record layout.
    const bool journey=route==18;
    I atTurn=0,parked=0;
    if(journey){a.course=false;a.fast=false;}
#endif
    if(route==27){a.start(0);a.chase=true;}
    if(H11_ENTRY&&chase)arrival.reset();
    for(U k=0;!route||k<frames+prepare;k++){
        if(owned)fail(9,k);
        U first=stamp(),step=first-previous;previous=first;
        I i=I(k)-I(prepare);
        Shot shot{};
        bool fixed=photos||(chase&&(route==11||route==12||route==15||route==16||route==19||route>=21));
        double dt=(!k||fixed||(route>=7&&route<=10))?1001./60000.:double(step)/294912000.;
        double old=a.h;
        bool jump=false;
        if(route==28){
            // Return to the original location after filling and evicting optical pages.
            if(i==220||i==440||i==660||i==880){
                constexpr double sites[][2]={{19328,13248},{9600,23936},{32608,7488},{19449.5,13324.25}};
                const auto& site=sites[i/220-1];
                a.x=site[0];a.z=site[1];a.previous=NAN;a.admitted=false;jump=true;
            }
            a.vx=a.vz=0;
        }
        else if(route==27){
            if(arrival.pending)pad.update();else a.manual(dt);
        }
        else if(route>=24)a.qualification(arrival.pending?-1:commandStep++,dt);
#if H12_FENCE==2
        else if(journey){
            if(i<0){a.vx=a.vz=0;}
            else{
                if(!a.legs&&a.x>=19449.5+3072)a.legs=1;
                else if(a.legs==1&&atTurn>=470&&a.x<=19449.5)a.legs=2;
                else if(a.legs==2&&a.x>=19449.5+320)a.legs=3;
                if(a.legs==1)++atTurn;
                if(a.legs==3)++parked;
                double f=a.legs==3?0.:a.legs!=1?1.:atTurn<=125?0.:atTurn<=212?.7:atTurn<470?0.:-1.;
                double turn=a.legs==1&&atTurn<93?1.:a.legs==2&&a.yaw>1.?-1.:0.;
                a.drive(dt,f,0,turn,0,atTurn==5||atTurn==235,i==121,true,
                        i<21?-1:atTurn>235&&atTurn<320?1:0);
            }
        }
#endif
        else if(!route&&arrival.pending)pad.update();
        else jump=a.control(route==10?4:route,i,dt);
        if(jump&&H11_ENTRY&&chase)arrival.reset();
        shot.px=a.x;shot.pz=a.z;shot.trip=a.distance;shot.heading=a.heading;
        const double boom=chase?9.6*std::cos(a.pitch*rad):0.;
        double cx=std::clamp(a.x-boom*std::cos(a.yaw*rad),0.,32767.999);
        double cz=std::clamp(a.z-boom*std::sin(a.yaw*rad),0.,32767.999);
        if(i==0){a.admitted=false;a.previous=NAN;}
        U cap=(route==4||route==10)?(i<100?4500:i<215?3000:7168):limit;
        U control=stamp();
        I model=a.policy(old);
        if(model!=p.model){p.x=p.z=p.h=p.dir=p.tilt=-1;p.count=0;p.model=model;}
        double speed2=a.vx*a.vx+a.vz*a.vz;
        double lead=0;
#if H7_VARIANT & (8|16)
        // Shift the detail priority, never the camera, clip planes or contact.
        if(speed2>=400&&std::min({a.x,a.z,32768-a.x,32768-a.z})>512)
            lead=(H7_VARIANT&16)?.38:.20;
#endif
#if H7_VARIANT & 64
        // Avoid rebuilding a directional belt four times during a tight turn.
        I bias=speed2>=400&&a.h>=6?1:3;
        if(p.f.bias!=bias){p.f.bias=bias;p.x=-1;}
#endif
        if(H7_VARIANT&128)lead*=.5;
        if(H7_VARIANT&8192)lead=std::min(lead,.30);
#if H7_VARIANT & 512
        // At angular speed a fixed directional belt falls behind and jumps
        // between octants. Give the lateral area equal priority during turns.
        double delta=a.yaw-priorYaw;
        bool rotating=std::abs(delta)>35*dt&&speed2>=400;
        double aim=a.yaw;
        I currentBias=rotating?1:3;
#if H8_POLICY
        // Use the last two view samples only. Keep the prior response to
        // discontinuous reversals, where angular extrapolation is undefined.
        bool steering=std::abs(delta)>15*dt&&std::abs(delta)<45&&speed2>=400;
        bool slow=speed2<400;
        bool cruise=!slow&&std::abs(delta)<45&&policy>=3;
        // The existing grid-aligned belt is already accurate along either
        // cardinal axis. Switch to a vector priority off those axes.
        if(cruise&&policy==10)cruise=std::abs(std::remainder(aim,90.))>=1.;
        if(slow&&std::abs(delta)<45)steering=true;
        if(cruise&&(policy==4||policy==10))lead=std::min(lead,.12);
        if(steering){
            currentBias=3;
            lead=std::min(lead,H8_POLICY==4?.12:.20);
            double horizon=.12,bound=25.;
            if(H8_POLICY>=2)aim+=std::clamp(delta/dt*horizon,-bound,bound);
        }
#if H8_POLICY >= 3
        p.mode=policy;
        p.direction(steering||cruise,aim*rad);
#endif
#endif
        if(p.f.bias!=currentBias){p.f.bias=currentBias;p.x=-1;}
        if(rotating)lead=std::min(lead,.20);
        priorYaw=a.yaw;
#endif
        I target=192;
        if(p.f.units!=target){p.f.units=target;p.x=-1;}
        p.choose(a.x+lead*a.vx,a.z+lead*a.vz,a.h,aim,a.pitch);
        p.f.work=(H7_VARIANT&32)&&speed2>=400?4*81:972;
        bool boost=!a.admitted&&a.vx*a.vx+a.vz*a.vz>=400&&a.h<=16;
        U choose=stamp();
        Events event;
        media.plan(p,k,a.x,a.z,a.vx,a.vz);
        arrival.order(media);
        media.service(k,event,jump,route==3&&k>=4&&k<18,route==3||(route==21&&i>=240&&i<256)?14:route==7?12:0);
        U io=stamp();
        p.f.units=192;publish(k,boost);p.f.units=target;
        U published=stamp();
        double collision=media.sample(a.x,a.z);
        Camera cam{cx,cz,a.yaw*rad,a.pitch*rad,0,4096,0,0,32768,16,I(cap),2,I(k==0)};
        auto& b=pool.banks[(H7_VARIANT&1)?0:(k&1)];
        if((U(b.buf)&63)||(U(mat.uv)&63))fail(13,k);
        s.start(cam,pool.nodes,p.n,base,pool.tiles,b.buf);
        s.bake(pool.raw);
        double surface=ahead(s,a.x,a.z);
        const double footEye=std::isfinite(collision)?std::max(collision+a.h,surface+.15):surface+a.h;
        cam.eye=footEye;
        if(chase){
            // Contact still gates motion against the authoritative page.
            // The chase eye follows the same published support as the pose.
            const double support=(H10_FLAGS&8)?surface+a.h:footEye;
            const double desired=support+9.6*std::sin(cam.pitch)+.10+.94*std::clamp((a.h-2.)/3.,0.,1.);
            cam.eye=std::max(desired,ahead(s,cx,cz)+.4);
            shot.cameraRaise=cam.eye-desired;
        }
        s.cam.eye=cam.eye;s.clip.y=float(cam.eye);
        U baked=stamp();
        Budget{s,p}.submit(true);
        [[maybe_unused]] U retained=0;
#if H10_FLAGS & 128
        s.complete=s.take>=s.n&&!s.extras[7]?s.frame:0;
        if(s.complete)retained=s.reusedTriangles;
#endif
        if(s.m.overflow||s.m.sent>I(cap)||!s.captured)fail(11,k);
        U packed=stamp();
        Contact foot;
        bool staging=arrival.pending;
        foot.apply(a,s,media,p,footEye,dt,boost,staging);
#if H12_FENCE==2
        if(journey)a.distance+=foot.moved;
#endif
        if(staging){
            if(arrival.ready(p,foot,shot.px,shot.pz))arrival.pending=false;
            retained=U(arrival.pending)|(U(foot.safe)<<1)|4|(arrival.progress<<8);
        }
        shot.contact=foot.visible;
        U contact=stamp();
        tx::begin(cam.x,cam.z,cam.eye,cam.yaw,cam.pitch);
        U begin=stamp();
        I n=3*s.m.sent;
        mat.map(b.buf,n);
        U uvEnd=stamp();
        if(parts)scene.prepare(shot,a,s,dt);
        if constexpr(Stats)scene.signature=scene.verify(k);
        U before=H5_VALIDATE?digest(b.buf,n*16):0;
        U seq=Tyra::Vif1Queue::lastSequence();
        waits=commands=calls=insideWait=zeroSize=0;
        owned=true;
        U ready=stamp();
        tx::send(n,b.buf);
        U sent=stamp();
        if(parts)scene.send(shot);
        U sceneEnd=stamp(),packets=calls,qwords=commands,wait=insideWait,unknown=zeroSize;
#if H7_LOG==1 || H7_LOG==2
        U pending=Tyra::Vif1Queue::busy(),seqEnd=Tyra::Vif1Queue::lastSequence();
#endif
        Tyra::Vif1Queue::drain();
        U drained=stamp();
#if H10_FLAGS & 32
        // Same single FINISH as align3D, exposed only for the split probe.
        auto& fence=tx::view.core.sync;
        assert(!Tyra::Vif1Queue::recordingFrame());
        fence.clear();U cleared=stamp();
        fence.sendPath1Req();U requested=stamp();
#if H12_FENCE
        fence12::observe(fence,k);
#endif
        fence.waitAndClear();
#else
        tx::view.core.sync.align3D();
        [[maybe_unused]] U cleared=drained,requested=drained;
#endif
        [[maybe_unused]] U aligned=stamp();
#if H7_VARIANT & 256
        // Every submitted span was read-only until both fences. Include
        // unregistering it in service, before reusing either stream.
        for(I j=0;j<(n+tx::span-1)/tx::span;j++){
            auto& bag=tx::bags[j];
            if(!bag.immutableRegistered)fail(47,k);
            bag.releaseImmutableStreams();
            if(bag.immutableRegistered)fail(48,k);
        }
#endif
        [[maybe_unused]] U released=stamp();
        if(parts)scene.release();
        if(arrival.pending)arrival.panel();
        U finished=stamp();
        owned=false;
        tx::finish();
        U flip=stamp(),interval=flip-lastFlip;lastFlip=flip;
#if H12_FENCE>=2
        if(k%120==0||fence12::lastWait>=294912)
            printf("H12 mark k=%u ticks=%u wait=%u\n",k,flip,fence12::lastWait);
#endif
        if(route==27&&k%24==0)
            printf("H12 input k=%u panel=%u pad=%u fast=%u fly=%u h=%.2f x=%.2f z=%.2f yaw=%.2f\n",
                   k,arrival.pending,pad.isConnected(),a.fast,a.fly,a.h,a.x,a.z,a.yaw);
        if(!k&&!route)printf("H10 mainToFlip=%u flags=%d limit=%d\n",flip-entry,H10_FLAGS,H10_OBJECTS);
        U crc=check(k,n,before);
        if constexpr(Stats)if(scene.verify(k)!=scene.signature)fail(50,k);
        shot.bytesGS=scene.memory();shot.valid=parts;
        minSP=std::min(minSP,stack());
        if(!route){
            if(staging&&!arrival.pending)printf("H9 reveal frame=%u elapsed=%u heap=%u\n",k,flip-entry,__malloc_max_total_mem);
            if(k%300==0){
                printf("H9 clip=%u pose=%u phase=%.3f actor=%u props=%u tri=%u gs=%u speed=%u\n",
                    shot.clip,shot.sample,shot.phase,shot.actors,shot.submitted,shot.decor,shot.bytesGS,a.fast?40:20);
                printf("H6 play frame=%u pad=%u pos=%.2f,%.2f pages=%d active=%d tri=%d wait=%u\n",
                    k,pad.isConnected(),a.x,a.z,media.n,p.n,s.m.sent,foot.reason);
            }
            continue;
        }
        U recording=stamp();
        countStep(i,finished-first,interval,event,foot,k);
#if H7_LOG==4
        accounting::snapshot(U(mallinfo().uordblks),k);
#endif
#if H7_LOG==1 || H7_LOG==2
        auto elapsed=GetTimerSystemTime()-start;
        auto heap=mallinfo();
        bool witness=detail&&(k%detail==0||i==0||i==30||i==215||i==245||i==345||i==375||i==700||i==730);
        const double state[]={cam.x,cam.z,cam.eye,a.h,a.yaw,a.pitch,a.vx,a.vz,dt,foot.ground,probe(s,cx,cz),
            foot.nx,foot.nz,foot.nextGround,foot.nextVisible,foot.asked,foot.moved};
        const U row[]={k,cap,U(elapsed),U(elapsed>>32),step,interval,control-first,choose-control,io-choose,
            published-io,baked-published,packed-baked,contact-packed,begin-contact,uvEnd-begin,
            sent-ready,drained-sceneEnd,finished-drained,ready-first,finished-first,flip-finished,flip-first,
            U(model),boost,jump,a.legs,foot.reason,U(media.n),U(p.count),U(p.n),U(p.prepared),U(s.m.sent),
            U(s.extras[7]),U(s.extras[14]),U(s.extras[15]),U(s.m.tiles),U(s.m.extra),U(s.m.vertices),
            __malloc_max_total_mem,U(sbrk(0)),Tyra::Vif1Queue::lastSequence()-seq,packets,qwords,wait,unknown,
            crc,U(witness),U(s.m.cellTests),U(s.extras[12]),U(s.m.newGrid),U(s.m.changed),U(s.m.edges),
            U(heap.uordblks),U(heap.fordblks),U(heap.arena)};
        write(logFile,row,sizeof(row));write(logFile,state,sizeof(state));write(logFile,&event,sizeof(event));
        const U span[]={aligned-drained,released-aligned,finished-released,pending,seqEnd-seq,
            cleared-drained,requested-cleared,aligned-requested,Tyra::Vif1Queue::busy(),
            U((n+tx::span-1)/tx::span),U((shot.decor*3+tx::span-1)/tx::span),retained,
            U(!k?flip-entry:0),scene.reused,scene.rebuilt,scene.signature};
        write(logFile,span,sizeof(span));write(logFile,&shot,sizeof(shot));
        // Preserve the complete decision stream on ordinary routes. A long
        // run samples exact cuts around startup and every actual reversal.
        if(a.loop&&(i==0||k==0||a.legs!=lastLeg)){lastTurn=k;lastLeg=a.legs;}
        if(!a.loop||k-lastTurn<=40||k%300==0||(a.loop&&!a.vx&&i>=0)||(a.loop&&event.done!=none)){
            write(logFile,p.active,p.n*sizeof(Mark));write(logFile,p.plan,p.count*sizeof(Mark));
            for(I j=0;j<media.count;j++)write(logFile,&media.want[j].k,sizeof(U));
        }
        if(witness)write(validation,b.buf,16*n);
        if(capture&&(photos>1000?k%(photos-1000)==0:i>=0&&i%photos==0))photograph(k);
#endif
        summary.recordCycles+=stamp()-recording;
        if(i>=0)++played;
        if(a.course&&a.distance>=a.finishDistance())break;
#if H12_FENCE==2
        if(journey&&parked>=180)break;
#endif
    }
    measure(5);
    auto& q=tx::pipe.core.qbufferRenderer;
    U maxQ=0;
    for(U i=0;i<q.kPacketCount;i++)maxQ+=q.packets[i]->max_qwords_count;
    for(U addr=rootSP-112*1024;addr<rootSP-256;addr+=4)
        if(*reinterpret_cast<volatile U*>(addr)!=0xa58c22f7){minSP=addr;break;}
    if(minSP==rootSP-112*1024)fail(32,0);
    const U tail[]={0x36454e44,__malloc_max_total_mem,U(sbrk(0)),rootSP-minSP,q.kPacketCount,maxQ,
        sizeof(packet2_t),q.packetSize,media.pending,a.legs};
    if(validation)fclose(validation);
    if(capture)fclose(capture);
#if H7_LOG==1 || H7_LOG==2
    if(a.course
#if H12_FENCE==2
       ||journey
#endif
       )std::memcpy(reportBuffer+16,&played,4);
    if(fwrite(reportBuffer,1,usedBytes,logFile)!=usedBytes)fail(42,usedBytes);
    printf("H6 deferred %u bytes after last flip\n",usedBytes);
#endif
    printf("H9 played=%u vram=%u library=%u permanent=%u\n",played,scene.memory(),U(inputEnd-input-66624),scene.permanent);
    fclose(logFile);logFile=nullptr;
#if H7_LOG==4
    accounting::report();
#endif
#if H12_FENCE
    fence12::flush();
#endif
    auto stats=fopen("host:H7.sum","wb");if(!stats)fail(43,0);write(stats,&summary,sizeof(summary));fclose(stats);
    auto end=fopen("host:H6.done","wb");write(end,tail,sizeof(tail));fclose(end);
    printf("H6 complete legs=%u\n",a.legs);
    SleepThread();return 0;
}
#endif
