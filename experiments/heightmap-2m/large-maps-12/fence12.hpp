#pragma once
#if H12_FENCE
#include <ee_regs.h>
namespace fence12 {
using U=unsigned;
struct State { U cpu,bus,gif,vif,dma,csr; };
struct Sample { U frame,polls,batches,largestGap,waitTicks; State sent,quarter,one,five,ready; };
static Sample saved[160];
static U used,overflow,slowest,total,overQuarter,overOne,overFive,lastWait;
inline State sample(){
    return {tx::stamp(),U(GetTimerSystemTime()),*R_EE_GIF_STAT,*R_EE_VIF1_STAT,*R_EE_D1_CHCR,U(*GS_REG_CSR)};
}
// Instrumented builds alone observe the FINISH flag before the library consumes it.
// No polling read clears the flag. Keep the original clear -> send -> waitAndClear.
inline void observe(Tyra::RendererCoreSync& fence,U frame){
    Sample s{};s.frame=frame;s.sent=sample();
    U last=s.sent.cpu;
    while(!fence.check()){
        ++s.polls;
        if((s.polls&127)!=0)continue;
        U now=tx::stamp(),elapsed=now-s.sent.cpu;
        ++s.batches;s.largestGap=std::max(s.largestGap,now-last);last=now;
        if(!s.quarter.cpu&&elapsed>=73728)s.quarter=sample();
        if(!s.one.cpu&&elapsed>=294912)s.one=sample();
        if(!s.five.cpu&&elapsed>=1474560)s.five=sample();
    }
    s.ready=sample();
    s.largestGap=std::max(s.largestGap,s.ready.cpu-last);
    s.waitTicks=s.ready.cpu-s.sent.cpu;
    lastWait=s.waitTicks;
    ++total;overQuarter+=s.waitTicks>=73728;overOne+=s.waitTicks>=294912;overFive+=s.waitTicks>=1474560;
    // Keep an unconditional periodic control, all >=1 ms until capacity, and
    // an independent worst sample even if the bounded detailed table fills.
    if(s.waitTicks>slowest){slowest=s.waitTicks;saved[159]=s;}
    if(frame%500==0||s.waitTicks>=294912){
        if(used<159)saved[used++]=s;else ++overflow;
    }
}
inline void flush(){
    FILE* file=fopen("host:H12.fence","wb");assert(file);
    U header[]={0x48313246,sizeof(Sample),used,overflow,total,overQuarter,overOne,overFive};
    assert(fwrite(header,sizeof(header),1,file)==1);
    assert(fwrite(saved,sizeof(Sample),used,file)==used);
    assert(fwrite(saved+159,sizeof(Sample),1,file)==1);
    fclose(file);
}
}
#endif
