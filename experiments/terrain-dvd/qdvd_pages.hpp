#pragma once
#include <libcdvd.h>
#include <kernel.h>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include "qdvd_stats.hpp"

namespace qdvd_game {
// The device writes exclusively to page buffers. Retargeting can never send
// an outstanding DMA transfer into a new geometry slot.
class Pages {
 public:
  static constexpr Word pageBytes=65536, sectorBytes=2048;
  alignas(64) unsigned char page[2][pageBytes]{};
  Word length=0, lba=0, latency=1, delay=0, injectEvery=0;
  bool open() {
    sceCdlFILE file{};
    if (!sceCdInit(SCECdINIT) || !sceCdSearchFile(&file,"\\QGEOM.BIN;1")) return false;
    length=file.size; lba=file.lsn;
    return length && length%sectorBytes==0;
  }

  // Distinguish a read in flight from an invalid page and a completed failure.
  enum Result { Wait, Hit, Error };
  void discard(Word offset,Word bytes) {
    for (Word& t: tag) if (t!=invalid && t<offset+bytes && t+pageBytes>offset) t=invalid;
  }
  Result lookup(Word offset,const unsigned char*& bytes,Word& available,bool startup) {
    if (offset>=length) return Error;
    const Word base=offset/pageBytes*pageBytes;
    if (active>=0) {
      if (sceCdSync(1)==0 && (startup || epoch-birth>=delay)) {
        const int i=active;
        active=-1;
        if (sceCdGetError() || (!startup && injectEvery && sequence%injectEvery==0)) {
          tag[i]=invalid;
          if (reading==base) return Error;
        } else {
          InvalidDCache(page[i],page[i]+span);
          tag[i]=reading;
          latency=std::max(Word(1),(latency*3+epoch-birth)/4);
          current.ioTicks+=ticks()-startTicks;
        }
      }
    }
    for (int i=0;i<2;++i) {
      if (tag[i]!=base) continue;
      bytes=page[i]+(offset-base);
      available=std::min(pageBytes,length-base)-(offset-base);
      last=i; ++current.cacheHits;
      return Hit;
    }
    if (active>=0) return Wait;
    const int next=last^1;
    const Word count=std::min(pageBytes,length-base);
    tag[next]=invalid;
    sceCdRMode mode{}; mode.trycount=3;
    SyncDCache(page[next],page[next]+count);
    if (!sceCdRead(lba+base/sectorBytes,count/sectorBytes,page[next],&mode)) return Error;
    reading=base; span=count; active=next; birth=epoch; startTicks=ticks(); ++sequence;
    ++current.realReads; current.readBytes+=count;
    ++qdvd_mailbox.reads; qdvd_mailbox.readBytes+=count; qdvd_mailbox.lba=lba+base/sectorBytes;
    return Wait;
  }
 private:
  static constexpr Word invalid=~0u;
  Word tag[2]{invalid,invalid},reading=0,span=0,birth=0,startTicks=0,sequence=0;
  int active=-1,last=1;
};
}  // namespace qdvd_game
