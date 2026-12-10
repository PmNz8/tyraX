#pragma once
#include <libcdvd.h>
#include <kernel.h>
#include <graph.h>
#include <cstdio>
#include <cstring>
// The two filesystem reads run only during mount. Terrain reads use poll().
struct Drive {
    using Word=unsigned;
    alignas(64) unsigned char staging[10*2048];
    Word lba=0,sectors=0;
    sceCdRMode mode{3,SCECdSpinNom,SCECdSecS2048,0};
    static Word le(const unsigned char* p){
        Word v;std::memcpy(&v,p,4);return v;
    }
    bool issue(Word start,Word n){
        if(!n||n>10)return false;
        sectors=n;
        SyncDCache(staging,staging+n*2048);
        return sceCdRead(start,n,staging,&mode)!=0;
    }
    int poll(){
        if(sceCdSync(1))return 0;
        InvalidDCache(staging,staging+sectors*2048);
        return sceCdGetError()==SCECdErNO?1:-1;
    }
    bool sector(Word at){
        if(!issue(at,1))return false;
        for(int i=0;i<600;i++){
            int state=poll();
            if(state)return state==1;
            graph_wait_vsync();
        }
        return false;
    }
    bool mount(){
        if(!sceCdInit(SCECdINIT))return false;
        sceCdMmode(SCECdMmodeDvd);
        if(sceCdDiskReady(0)!=SCECdComplete)return false;
        if(!sector(16)||std::memcmp(staging+1,"CD001",5))return false;
        Word root=le(staging+158),bytes=le(staging+166);
        if(!root||!bytes||bytes>2048||!sector(root))return false;
        for(Word i=0;i+34<=bytes&&staging[i];i+=staging[i]){
            auto p=staging+i;
            if(*p<34||i+*p>bytes||33u+p[32]>*p)return false;
            if(p[32]==11&&!std::memcmp(p+33,"PAGES.BIN;1",11)){
                lba=le(p+2);return lba>16&&le(p+10)==1481896960;
            }
        }
        return false;
    }
};
