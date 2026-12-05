#pragma once
#include <algorithm>
#include <limits>
#include <memory>
#include <new>
#include <tyra>
#include <zlib.h>
#include "qcut.hpp"
#include "qdvd_pages.hpp"

namespace qdvd_game {
using namespace Tyra;
constexpr Word maxNodes=1365, maxSlots=64, blockRecords=32;
constexpr Word totalRecords=96*1024; // Two 16-byte streams = 3 MiB.
static_assert(sizeof(Vec4)==16 && sizeof(Color)==16);
enum class State { Empty, Queued, Expanding, Ready, Failed };
struct Slot {
  StaPipBag bag;
  StaPipColorBag color;
  State state=State::Empty;
  Word id=0, generation=0, version=0, start=0, blocks=0, done=0, crc=0;
  Word birth=0, readyFrame=0, lastDraw=0, attempts=0, first=0, firstReadComplete=0;
  unsigned int stamp=0;
  bool drew=false, held=false;
  int prev=-1,next=-1;
};

class Store {
 public:
  Pages disc;
  qdvd::Node* nodes=nullptr;
  qdvd::Cut<maxNodes> cut;
  Slot slots[maxSlots]{};
  Word count=0, upper=0, live=0;
  int injectBadCrc=-1;
  bool setup(qdvd::Node* catalog,Word size) {
    nodes=catalog; count=size;
    if (!cut.reset(nodes,count)) return false;
    pos.reset(new(std::nothrow) Vec4[totalRecords]);
    colors.reset(new(std::nothrow) Color[totalRecords]);
    if (!pos || !colors) return false;
    std::fill_n(byId,maxNodes,-1);
    for (Word i=0;i<maxSlots;++i) freeIds[i]=maxSlots-1-i;
    freeCount=maxSlots;
    spans[0]={0,totalRecords/blockRecords}; spanCount=1;
    return true;
  }
  int find(Word id) const { return id<count ? byId[id] : -1; }
  bool ready(Word id) const {
    const int s=find(id);
    return s>=0 && slots[s].state==State::Ready && slots[s].version==nodes[id].version;
  }
  void cold(int i) {
    Slot& s=slots[i];
    if (i==tail || s.next>=0 || s.prev>=0 || i==head) return;
    s.prev=tail;
    if (tail>=0) slots[tail].next=i; else head=i;
    tail=i;
  }
  void protect(int i) {
    Slot& s=slots[i];
    if (s.prev>=0) slots[s.prev].next=s.next; else if (head==i) head=s.next;
    if (s.next>=0) slots[s.next].prev=s.prev; else if (tail==i) tail=s.prev;
    s.prev=s.next=-1;
  }
  int reserve(Word id) {
    int existing=find(id);
    if (existing>=0) { protect(existing); return existing; }
    const Word blocks=(nodes[id].records+blockRecords-1)/blockRecords;
    auto span=firstFit(blocks);
    int candidate=head;
    while ((!freeCount || span<0) && candidate>=0) {
      auto& c=slots[candidate];
      const int next=c.next;
      if (c.id!=0 && !cut.isPublished(c.id) && !c.held &&
          (!c.drew || epoch-c.lastDraw>=2)) {
        release(candidate); span=firstFit(blocks);
      }
      candidate=next;
    }
    if (!freeCount || span<0) return -1;
    const int i=freeIds[--freeCount];
    const Word start=spans[span].begin;
    if ((spans[span].count-=blocks)==0) {
      for (int j=span;j+1<spanCount;++j) spans[j]=spans[j+1];
      --spanCount;
    } else spans[span].begin+=blocks;
    auto& s=slots[i]; ++s.generation;
    s.id=id; s.version=nodes[id].version; s.start=start*blockRecords; s.blocks=blocks;
    s.state=State::Queued; s.birth=epoch; s.done=s.crc=s.attempts=s.first=s.firstReadComplete=0;
    s.drew=false; s.held=true; byId[id]=i;
    live+=blocks*blockRecords*32; upper=std::max(live,upper);
    return i;
  }

  template<class Shade>
  Pages::Result advance(int i,Word id,Word generation,Shade shade,bool boot) {
    auto& s=slots[i]; auto& n=nodes[id];
    if (s.id!=id || generation!=s.generation || s.version!=n.version ||
        (s.state!=State::Queued && s.state!=State::Expanding)) return Pages::Error;
    const Word offset=n.offset+s.done*16;
    const unsigned char* input=nullptr; Word available=0;
    auto result=disc.lookup(offset,input,available,boot);
    if (result==Pages::Wait) return result;
    if (result==Pages::Error) { retry(s); return result; }
    const Word batch=std::min({n.records-s.done,available/16,Word(12)});
    if (!batch) { s.state=State::Failed; return Pages::Error; }
    const Word start=ticks();
    if (s.done*16 < n.bytes && available>=n.bytes-s.done*16 && s.firstReadComplete==0) {
      s.firstReadComplete=epoch+1; event(2,id,generation,s.birth);
    }
    s.state=State::Expanding;
    const Word at=s.start+s.done;
    s.crc=::crc32(s.crc,input,batch*16);
    for (Word v=0;v<batch;++v) {
      float p[4]; std::memcpy(p,input+v*16,16);
      if (!(p[0]>=n.draw[0] && p[0]<=n.draw[3] && p[1]>=n.draw[1] && p[1]<=n.draw[4]
           && p[2]>=n.draw[2] && p[2]<=n.draw[5] && p[3]==1.0f)) {
        retry(s); return Pages::Error;
      }
      pos[at+v].set(p[0],p[1],p[2],1.0f);
      colors[at+v]=shade(p[0],p[1],p[2]);
    }
    current.usedBytes+=batch*16; s.done+=batch;
    if (s.done==n.records) {
      if (!boot && int(id)==injectBadCrc) { s.crc^=1; injectBadCrc=-1; }
      if (s.crc!=n.crc) {
        ++qdvd_mailbox.crcFailures; event(7,id,generation,s.birth);
        disc.discard(n.offset,n.bytes); retry(s); return Pages::Error;
      }
      s.readyFrame=epoch; s.state=State::Ready;
      event(3,id,generation,s.birth);
      s.bag.vertices=&pos[s.start]; s.bag.count=n.records;
      s.color.many=&colors[s.start]; s.bag.color=&s.color;
      s.stamp=++T2m::g_contentStamp;
      s.bag.contentVersion=&s.stamp; s.color.contentVersion=&s.stamp;
      s.bag.bboxVersion=++T2m::g_bboxStamp;
      s.bag.refineStrips=true; s.bag.revisionClass=Tyra::DrawEpochs::kClassTerrainChunk;
      ++current.geometryDone; current.readDone=id+1; current.age=epoch-s.birth;
    }
    const Word elapsed=ticks()-start;
    current.decode+=elapsed; current.maxAtom=std::max(current.maxAtom,elapsed);
    return Pages::Hit;
  }

 private:
  std::unique_ptr<Vec4[]> pos;
  std::unique_ptr<Color[]> colors;
  int byId[maxNodes],freeIds[maxSlots],freeCount=0,head=-1,tail=-1;
  struct Extent { Word begin,count; };
  Extent spans[maxSlots+1]{}; int spanCount=0;
  int firstFit(Word need) const {
    for (int j=0;j<spanCount;++j) if (spans[j].count>=need) return j;
    return -1;
  }
  void retry(Slot& s) {
    ++qdvd_mailbox.retries;
    if (++s.attempts>=3) { s.state=State::Failed; return; }
    s.done=s.crc=s.firstReadComplete=0; s.state=State::Queued;
  }
  void release(int i) {
    auto& s=slots[i]; protect(i);
    const Word begin=s.start/blockRecords, end=begin+s.blocks;
    int j=0; while (j<spanCount && spans[j].begin<begin) ++j;
    const bool left=j && spans[j-1].begin+spans[j-1].count==begin;
    const bool right=j<spanCount && spans[j].begin==end;
    if (left) {
      spans[j-1].count+=s.blocks;
      if (right) {
        spans[j-1].count+=spans[j].count;
        for (int k=j;k+1<spanCount;++k) spans[k]=spans[k+1];
        --spanCount;
      }
    } else if (right) {
      spans[j].begin=begin; spans[j].count+=s.blocks;
    } else {
      for (int k=spanCount;k>j;--k) spans[k]=spans[k-1];
      spans[j]={begin,s.blocks}; ++spanCount;
    }
    live-=s.blocks*blockRecords*32; byId[s.id]=-1;
    s.state=State::Empty; s.held=false; freeIds[freeCount++]=i;
  }
};
}  // namespace qdvd_game
