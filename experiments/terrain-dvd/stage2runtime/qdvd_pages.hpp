#pragma once
#include <libcdvd.h>
#include <kernel.h>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include "qdvd_stats.hpp"
namespace qdvd_game {
extern Word requestNode,requestGen;
class Pages {
 public:
  static constexpr Word pageBytes=65536,sectorBytes=2048;
  alignas(64) unsigned char page[2][pageBytes]{};
  Word length=0,lba=0,latency=1,delay=0,injectEvery=0;
  bool open(){
    sceCdlFILE f{};
    if(!sceCdInit(SCECdINIT) || !sceCdSearchFile(&f,"\\QGEOM.BIN;1"))return false;
    length=f.size;lba=f.lsn;return length && length%sectorBytes==0;
  }
  enum Result{Wait,Hit,Error};
  void discard(Word offset,Word bytes){
    for(auto& t:tag)if(t!=invalid && t<offset+bytes && t+pageBytes>offset)t=invalid;
  }
  void poll(bool boot){
    if(active<0 || sceCdSync(1)!=0 || (!boot && epoch-birth<delay))return;
    const int i=active;active=-1;const Word now=ticks();
    const bool bad=sceCdGetError() || (!boot && injectEvery && sequence%injectEvery==0);
    event(9,sequence,now,reading/sectorBytes+lba,bad?0:span/sectorBytes);
    if(bad){tag[i]=invalid;failedPage=reading;return;}
    InvalidDCache(page[i],page[i]+span);
    tag[i]=reading;latency=std::max(Word(1),(latency*3+epoch-birth)/4);
    current.ioTicks+=now-startTicks;
  }
  Result lookup(Word offset,const unsigned char*& bytes,Word& available,bool boot){
    if(offset>=length)return Error;
    poll(boot);
    const Word base=offset/pageBytes*pageBytes;
    if(base==failedPage){failedPage=invalid;return Error;}
    for(int i=0;i<2;++i)if(tag[i]==base){
      bytes=page[i]+offset-base;available=std::min(pageBytes,length-base)-(offset-base);
      last=i;++current.cacheHits;return Hit;
    }
    if(active>=0)return Wait;
    const int next=last^1;const Word count=std::min(pageBytes,length-base);
    tag[next]=invalid;sceCdRMode mode{};mode.trycount=3;
    SyncDCache(page[next],page[next]+count);
    if(!sceCdRead(lba+base/sectorBytes,count/sectorBytes,page[next],&mode))return Error;
    reading=base;span=count;active=next;birth=epoch;startTicks=ticks();++sequence;
    ++current.realReads;current.readBytes+=count;
    ++qdvd_mailbox.reads;qdvd_mailbox.readBytes+=count;qdvd_mailbox.lba=lba+base/sectorBytes;
    event(8,sequence,startTicks,qdvd_mailbox.lba,count/sectorBytes);
    event(11,requestNode,requestGen,epoch,sequence);
    return Wait;
  }
 private:
  static constexpr Word invalid=~0u;
  Word tag[2]{invalid,invalid},failedPage=invalid,reading=0,span=0,birth=0,startTicks=0,sequence=0;
  int active=-1,last=1;
};
}

