// Standalone exercise of the DVD API on the first and final source records.
#include <sifrpc.h>
#include <libcdvd.h>
#include <kernel.h>
#include <cstdio>
#include <cstdint>
#include <graph.h>
#include <cstring>
#include "dvd.hpp"
static Drive drive;
int main(){
    SifInitRpc(0);
    printf("H6 disc probe start\n");
    sceCdlFILE file{};
    bool ok=drive.mount();
    file.lsn=drive.lba;file.size=1481896960;
    printf("H6 mounted=%d type=%d lsn=%u error=%d sig=%.5s\n",ok,sceCdGetDiskType(),file.lsn,sceCdGetError(),drive.staging+1);
    auto& data=drive.staging;
    for(unsigned n=0;n<2&&ok;n++){
        unsigned off=n?file.size-16960:0,skip=off&2047;
        unsigned sectors=(skip+16916+2047)/2048;
        sceCdRMode mode{3,SCECdSpinNom,SCECdSecS2048,0};
        std::memset(data,0xff,sizeof(data));SyncDCache(data,data+sizeof(data));
        int sent=sceCdRead(file.lsn+off/2048,sectors,data,&mode),wait=0;
        while(sent&&sceCdSync(1)&&wait<600){graph_wait_vsync();++wait;}
        InvalidDCache(data,data+sizeof(data));
        unsigned id;std::memcpy(&id,data+skip+8,4);
        int e=sceCdGetError();
        printf("H6 DVD offset=%u sent=%d error=%d frames=%d id=%08x\n",off,sent,e,wait,id);
        ok=sent&&!e&&wait<600&&id==(n?0x06003003u:0);
    }
    if(FILE* f=fopen(ok?"host:H6.done":"host:H6.fail","wb")){fwrite(&file,1,sizeof(file),f);fclose(f);}
    SleepThread();return 0;
}
