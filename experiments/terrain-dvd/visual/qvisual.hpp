#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <kernel.h>
#include <screenshot.h>
#include <tyra>
#include "qdvd_stats.hpp"

// Separate diagnostic ELF. PINE reads only the stable published result.
namespace qvisual {
using qdvd_game::Word;
extern "C" { inline volatile qdvd_game::Mailbox qvisual_mailbox={0x314d4451u}; }
inline bool loaded=false;
inline Word mode=0, splits=0, submitted=0, published=0, records=0, frame=0;
inline Word poseBits[6]{};
inline void error(Word code) { qvisual_mailbox.error=code; qvisual_mailbox.state=2; }
inline void load() {
  if(loaded) return;
  loaded=true;
  auto* file=std::fopen("cdrom0:\\QPOSE.CFG;1","r");
  if (!file) { error(1); return; }
  unsigned tmp[8]{};
  int n=std::fscanf(file,"%u %u %x %x %x %x %x %x",&tmp[0],&tmp[1],&tmp[2],&tmp[3],
                    &tmp[4],&tmp[5],&tmp[6],&tmp[7]);
  mode=tmp[0]; splits=tmp[1];
  for (int i=0;i<6;++i) poseBits[i]=tmp[i+2];
  std::fclose(file);
  if(n!=8 || mode>1 || splits>15) error(2);
}
inline void pose(Tyra::Vec4& eye,Tyra::Vec4& look) {
  load();
  float p[6]; std::memcpy(p,poseBits,sizeof(p));
  eye.set(p[0],p[1],p[2],1); look.set(p[3],p[4],p[5],1);
}
template<class Cut> auto fixed(Cut& cut) {
  load();
  if (cut.isPublished(0)) return cut.diagnosticSplit(0);
  for(Word i=1;i<=4;++i)
    if((splits&(1u<<(i-1))) && cut.isPublished(i)) return cut.diagnosticSplit(i);
  return decltype(cut.diagnosticSplit(0)){};
}
template<class Cut> void observe(const Cut& cut, Word epoch) {
  submitted=published=records=0; frame=epoch;
  for(Word id=0;id<21;++id) if(cut.isPublished(id)) published|=1u<<id;
}
inline void mark(Word id,Word n) { if(id<21) submitted|=1u<<id; records+=n; }
inline void capture(Tyra::Engine* e) {
  if (qvisual_mailbox.state) return;
  auto& renderer=e->renderer.core;
  renderer.synchronizeFrame();
  auto* fb=renderer.gs.getPreviousRealFrameBuffer();
  if(!fb || fb->width>1024 || !fb->width || !fb->height || fb->psm>2) { error(3); return; }
  const Word w=fb->width,h=fb->height,bpp=fb->psm==2?2:fb->psm==1?3:4;
  const Word size=64+w*h*bpp;
  auto* result=static_cast<unsigned char*>(std::malloc(size));
  if(!result) {error(4);return;}
  Word hdr[16]={0x31534956u,w,h,fb->psm,bpp,frame,published,submitted,records,splits};
  std::memcpy(hdr+10,poseBits,24);
  std::memcpy(result,hdr,64);
  alignas(64) static Word band[16*1024];
  renderer.sync.align2D();
  for(Word z=0;z<h;z+=16) {
    const Word rows=(h-z<16)?(h-z):16;
    if(!ps2_screenshot(band,fb->address/64,0,z,w,rows,fb->psm)) { error(5); return; }
    FlushCache(0);
    std::memcpy(result+64+z*w*bpp,band,rows*w*bpp);
  }
  qvisual_mailbox.address=reinterpret_cast<Word>(result); qvisual_mailbox.bytes=size;
  asm volatile("" ::: "memory");
  qvisual_mailbox.state=1;
}
}  // namespace qvisual
