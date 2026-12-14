#pragma once
#include <iopheap.h>
#include <sbv_patches.h>
#include <ps2snd.h>

extern "C" {
extern u8 libsd_irx[],ps2snd_irx[];
extern int size_libsd_irx,size_ps2snd_irx;
}

namespace sound23 {
using study::U;
using study::I;
using tx::stamp;
constexpr U Core=1, Base=0x6000;
#include "bank23.hpp"
static_assert(Base+BankBytes<=0x1e0000);
constexpr int Voices=18;
constexpr U VoiceMask=(1u<<Voices)-1;

// The Tyra kit's EE sceSdProcBatch is a stub. Its *existing* ps2snd IOP
// server accepts 32 words of input and returns results in a second buffer.
// One count and 15 complete commands fit. Never span those two buffers.
struct Packet {
    U count;
    sceSdBatch list[15];
    U pad;
    void param(int v,U id,U x){list[count++]={SD_BATCH_SETPARAM,u16(SD_VOICE(Core,v)|id),x};}
    void address(int v,U offset){list[count++]={SD_BATCH_SETADDR,u16(SD_VOICE(Core,v)|SD_VADDR_SSA),Base+offset};}
    void keys(U mask){list[count++]={SD_BATCH_SETSWITCH,Core|SD_SWITCH_KON,mask};}
};
static_assert(sizeof(Packet)==128);

struct Link {
    alignas(64) SifRpcClientData_t client{};
    alignas(64) Packet packet{};
    alignas(64) int reply[16]{};
    alignas(64) volatile U roundtrip=0;
    U sent=0,expected=0,errors=0,busy=0,requests=0,longest=0;
    bool ready=false;
#if H19_TRACE
    U monitor=0,checks=0,quiet=0,ops=0,latency=0;
#endif
    static void complete(void* p){
        auto& self=*static_cast<Link*>(p);
        self.roundtrip=stamp()-self.sent;
    }
    bool acquire(){
        if(expected){
            if(SifCheckStatRpc(&client)){++busy;return false;}
            longest=std::max(longest,U(roundtrip));
            if(reply[0]!=int(expected)){++errors;ready=false;return false;}
#if H19_TRACE
            latency=roundtrip;
            if(monitor){++checks;quiet+=reply[monitor]==0;monitor=0;}
#endif
            expected=0;
        }
        packet.count=0;
        return true;
    }
    bool submit(bool wait){
        if(!packet.count)return true;
        if(packet.count>15)return false;
        // The SDK handles cache lines in both directions. The in-flight
        // packet is immutable until acquire() observes RPC completion.
        sent=stamp();
        if(SifCallRpc(&client,PS2SND_ProcBatch,wait?0:SIF_RPC_M_NOWAIT,&packet,
            4+8*packet.count,reply,sizeof(reply),wait?nullptr:complete,this)<0)return false;
        ++requests;
#if H19_TRACE
        ops=packet.count;
#endif
        if(wait)complete(this);
        expected=packet.count;
        return !wait||acquire();
    }
    bool load(Drive& dvd){
        if(dvd.air<=16 || dvd.airBytes!=BankBytes || dvd.air+BankBytes/2048!=dvd.lba)return false;
        SifInitIopHeap();
        if(sbv_patch_enable_lmb()<0)return false;
        int sd=0,snd=0;
        int a=SifExecModuleBuffer(libsd_irx,size_libsd_irx,0,nullptr,&sd);
        int b=SifExecModuleBuffer(ps2snd_irx,size_ps2snd_irx,0,nullptr,&snd);
        printf("H23 modules sd=%d/%d snd=%d/%d\n",a,sd,b,snd);
        if(a<0||b<0||sd!=0||snd!=0)return false;
        for(int i=0;i<60&&!client.server;i++){
            if(SifBindRpc(&client,BINDID_PS2SND,0)<0)return false;
            if(!client.server)graph_wait_vsync();
        }
        if(!client.server||sceSdInit(0)<0)return false;
        U free=sndQueryMaxFreeMemSize();
        // Preload once, borrowing the terrain staging area before the
        // first optical request. sndLoadSample frees each temporary IOP block.
        for(U at=0;at<BankBytes/2048;){
            U n=std::min(15u,BankBytes/2048-at);
            if(!dvd.issue(dvd.air+at,n))return false;
            sceCdSync(0);
            if(dvd.poll()!=1||sndLoadSample(dvd.staging,Base+at*2048,2048*n)!=int(n*2048))return false;
            at+=n;
        }
        sceSdSetSwitch(Core|SD_SWITCH_KOFF,0xffffff);
        sceSdSetSwitch(Core|SD_SWITCH_VMIXL,VoiceMask);
        sceSdSetSwitch(Core|SD_SWITCH_VMIXR,VoiceMask);
        sceSdSetSwitch(Core|SD_SWITCH_VMIXEL,0);
        sceSdSetSwitch(Core|SD_SWITCH_VMIXER,0);
        sceSdSetParam(Core|SD_PARAM_MVOLL,0x3fff);
        sceSdSetParam(Core|SD_PARAM_MVOLR,0x3fff);
        for(int v=0;v<Voices;v++){
            packet.param(v,SD_VPARAM_VOLL,0);
            packet.param(v,SD_VPARAM_VOLR,0);
            packet.param(v,SD_VPARAM_ADSR1,0x000f);
            packet.param(v,SD_VPARAM_ADSR2,0x1fc0);
            if(packet.count>=12&&!submit(true))return false;
        }
        if(!submit(true))return false;
        printf("H23 bank=%u base=%u iopFree=%u after=%u mix=%u\n",BankBytes,Base,free,
               sndQueryMaxFreeMemSize(),sceSdGetParam(Core|SD_PARAM_MMIX));
        longest=requests=0;
        return true;
    }
};
static Link link;
}
