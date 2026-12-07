#pragma once
#include "qvisual.hpp"
#include <cstdint>

// Diagnostic-only software GS readback. The renderer is synchronized at these frames.
namespace qfilm {
using qdvd_game::Word;
extern "C" { inline volatile qdvd_game::Mailbox qfilm_mailbox={0x314d4451u}; }
constexpr Word nodes=1365, imageBytes=64+448*448*4, stride=8+2*nodes+imageBytes;
inline unsigned char cut[nodes],draw[nodes],*buffer=nullptr;
inline Word count=0;
inline bool wanted(Word frame) {
  if(qdvd_game::pacedSpeed>=100)return frame==119 || frame==720 || frame==1080 || frame==1620;
  if(terrain_stage2::cfg.route==1)return frame==1188 || frame==1980;
  return frame==1088 || frame==1092 || frame==1096 || frame==1104 || frame==1696;
}
inline void pose(const Tyra::Vec4& eye,const Tyra::Vec4& at) {
  float p[]={eye.x,eye.y,eye.z,at.x,at.y,at.z};
  std::memcpy(qvisual::poseBits,p,sizeof(p));
}
template<class Cut,class Layout> void observe(const Cut& c,const Layout& l,Word f) {
  if(!wanted(f))return;
  std::memset(cut,255,nodes);std::memset(draw,255,nodes);
  for(Word i=0;i<nodes;++i)if(c.isPublished(i))cut[i]=l.masks[i];
}
inline void mark(Word i,Word mask,Word f){if(wanted(f) && i<nodes)draw[i]=mask;}
inline void capture(Tyra::Engine* e,Word f,Word last) {
  if(qfilm_mailbox.state)return;
  if(wanted(f)) {
    if(!buffer)buffer=static_cast<unsigned char*>(std::malloc(16+5*stride));
    if(!buffer || count>=5){qfilm_mailbox.error=5;qfilm_mailbox.state=2;return;}
    qvisual::frame=f;qvisual::records=qdvd_game::current.records;
    qvisual::capture(e);
    if(qvisual::qvisual_mailbox.state!=1 || qvisual::qvisual_mailbox.bytes!=imageBytes) {
      qfilm_mailbox.error=6;qfilm_mailbox.state=2;return;
    }
    auto* out=buffer+16+count*stride;
    Word header[]={f,qvisual::records};std::memcpy(out,header,8);
    std::memcpy(out+8,cut,nodes);std::memcpy(out+8+nodes,draw,nodes);
    auto* pixels=reinterpret_cast<unsigned char*>(qvisual::qvisual_mailbox.address);
    std::memcpy(out+8+2*nodes,pixels,imageBytes);std::free(pixels);
    qvisual::qvisual_mailbox.state=0;++count;
  }
  if(f+1==last) {
    if(!count){qfilm_mailbox.error=7;qfilm_mailbox.state=2;return;}
    Word hdr[]={0x324d4c46,count,nodes,stride};std::memcpy(buffer,hdr,16);
    qfilm_mailbox.address=reinterpret_cast<Word>(buffer);qfilm_mailbox.bytes=16+count*stride;
    asm volatile("" ::: "memory");qfilm_mailbox.state=1;
  }
}
}

