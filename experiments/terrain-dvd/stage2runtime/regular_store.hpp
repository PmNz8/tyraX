#pragma once
#include <algorithm>
#include <memory>
#include <new>
#include <tyra>
#include <zlib.h>
#include "qcut.hpp"
#include "topology.hpp"
#include "regular_patterns.hpp"
#include "qdvd_pages.hpp"

namespace qdvd_game {
using namespace Tyra;
constexpr Word maxNodes=1365, maxSlots=64, blockRecords=32, totalRecords=96*1024;
static_assert(sizeof(Vec4)==16 && sizeof(Color)==16);
enum class State { Empty, Queued, Expanding, Ready, Failed };
struct Slot {
  StaPipBag bag; StaPipColorBag color;
  State state=State::Empty;
  Word id=0, mask=0,generation=0,start=0,blocks=0,done=0,loaded=0;
  Word birth=0,lastDraw=0,attempts=0,first=0;
  unsigned stamp=0;
  bool drew=false, held=false;
  int same=-1;
  float grid[17*17]{};
};
inline bool stripMode=false;
inline regular_dvd::Topology layout;
inline Word requestNode=0,requestGen=0;

class Store {
public:
  Pages disc; qdvd::Node* nodes=nullptr; qdvd::Cut<maxNodes> cut;
  Slot slots[maxSlots]{};
  Word count=0,live=0,upper=0,sequence=0;
  int injectBadCrc=-1;
  bool setup(qdvd::Node* ns,Word countIn) {
    nodes=ns;count=countIn;
    if(!cut.reset(nodes,count))return false;
    pos.reset(new(std::nothrow) Vec4[totalRecords]);
    colors.reset(new(std::nothrow) Color[totalRecords]);
    std::fill_n(byId,maxNodes,-1); std::fill_n(drawn,maxNodes,-1);
    spans[0]={0,totalRecords/blockRecords}; spanCount=1;
    return pos && colors;
  }
  int find(Word id) const { return drawn[id]; }
  int findVariant(Word id,Word mask) const {
    for(int i=byId[id];i>=0;i=slots[i].same) if(slots[i].mask==mask)return i;
    return -1;
  }
  bool ready(Word id) const { const int i=find(id);return i>=0 && slots[i].state==State::Ready; }
  void activate(int i){drawn[slots[i].id]=i;}
  void deactivate(Word id){drawn[id]=-1;}
  int reserve(Word id,Word mask) {
    int i=findVariant(id,mask);
    if(i>=0) {slots[i].held=true;return i;}
    const auto pat=qregular::pattern(16,mask,stripMode);
    const Word blocks=(pat.records+blockRecords-1)/blockRecords;
    auto span=firstFit(blocks);
    int empty=-1;
    for (unsigned j=0;j<maxSlots;++j) if(slots[j].state==State::Empty){empty=j;break;}
    while(empty<0 || span<0){
      int oldest=-1;Word maxAge=0;
      for(unsigned j=0;j<maxSlots;++j){
        auto& s=slots[j];
        if(s.state==State::Empty || s.held || drawn[s.id]==int(j) || s.id==0)continue;
        if(s.drew && epoch-s.lastDraw<2)continue;
        const Word age=epoch-(s.drew?s.lastDraw:s.birth);
        if(oldest<0 || age>maxAge){oldest=j;maxAge=age;}
      }
      if(oldest<0)return -1;
      release(oldest); empty=oldest;span=firstFit(blocks);
    }
    const Word start=spans[span].begin;
    if((spans[span].count-=blocks)==0){
      for(int j=span;j+1<spanCount;++j)spans[j]=spans[j+1];
      --spanCount;
    }else spans[span].begin+=blocks;
    auto& s=slots[empty];s.generation=++sequence;s.id=id;s.mask=mask;
    s.start=start*blockRecords;s.blocks=blocks;s.birth=epoch;
    s.done=s.loaded=s.first=s.attempts=0;s.drew=false;s.held=true;s.state=State::Queued;
    s.same=byId[id];byId[id]=empty;
    live+=blocks*blockRecords*32;upper=std::max(live,upper);
    return empty;
  }
  template<class Shade>
  Pages::Result advance(int i,Word id,Word generation,Shade shade,bool boot) {
    auto& s=slots[i];const auto& n=nodes[id];
    if(s.id!=id || generation!=s.generation || (s.state!=State::Queued && s.state!=State::Expanding)) return Pages::Error;
    requestNode=id;requestGen=generation;
    if(s.loaded<n.bytes){
      const unsigned char* input=nullptr; Word available=0;
      auto r=disc.lookup(n.offset+s.loaded,input,available,boot);
      if(r==Pages::Error) retry(s);
      if(r!=Pages::Hit)return r;
      const Word chunk=std::min(n.bytes-s.loaded,available);
      std::memcpy(reinterpret_cast<unsigned char*>(s.grid)+s.loaded,input,chunk);
      s.loaded+=chunk;current.usedBytes+=chunk;
      if(s.loaded<n.bytes)return Pages::Hit;
      event(2,id,generation,s.birth,s.mask);
      Word crc=::crc32(0u,reinterpret_cast<unsigned char*>(s.grid),n.bytes);
      if(!boot && int(id)==injectBadCrc){crc^=1;injectBadCrc=-1;}
      if(crc!=n.crc){
        ++qdvd_mailbox.crcFailures;event(7,id,generation,s.birth,s.mask);
        disc.discard(n.offset,n.bytes);retry(s);return Pages::Error;
      }
    }
    auto pat=qregular::pattern(16,s.mask,stripMode);
    const Word start=ticks(),last=std::min(Word(pat.records),s.done+12);
    const float step=(n.draw[3]-n.draw[0])/16.f;
    for(;s.done<last;++s.done){
      const unsigned index=pat.indices[s.done];
      const float x=n.draw[0]+float(index%17)*step,z=n.draw[2]+float(index/17)*step,y=s.grid[index];
      if(!(y>=n.draw[1] && y<=n.draw[4])){s.state=State::Failed;return Pages::Error;}
      pos[s.start+s.done].set(x,y,z,1.f);
      colors[s.start+s.done]=shade(x,y,z);
    }
    s.state=State::Expanding;
    if(s.done==pat.records){
      s.state=State::Ready;
      event(3,id,generation,s.birth,s.mask);
      s.bag.vertices=&pos[s.start];s.bag.count=pat.records;
      s.color.many=&colors[s.start];s.bag.color=&s.color;s.bag.packageSize=stripMode ? 75 : 111;
      s.bag.stripped=stripMode;s.bag.refineStrips=true;s.stamp=++T2m::g_contentStamp;
      s.bag.contentVersion=&s.stamp;s.color.contentVersion=&s.stamp;
      s.bag.bboxVersion=++T2m::g_bboxStamp;s.bag.revisionClass=Tyra::DrawEpochs::kClassTerrainChunk;
      ++current.geometryDone;current.readDone=id+1;current.age=epoch-s.birth;
    }
    const Word elapsed=ticks()-start;current.decode+=elapsed;current.maxAtom=std::max(current.maxAtom,elapsed);
    return Pages::Hit;
  }
private:
  std::unique_ptr<Vec4[]> pos;std::unique_ptr<Color[]> colors;
  short byId[maxNodes],drawn[maxNodes];
  struct Extent{Word begin,count;};Extent spans[maxSlots+1]{};int spanCount=0;
  int firstFit(Word blocks) const {
    for(int j=0;j<spanCount;++j) if(spans[j].count>=blocks)return j;
    return -1;
  }
  void retry(Slot& s){
    ++qdvd_mailbox.retries;s.loaded=s.done=0;s.state=++s.attempts>=3?State::Failed:State::Queued;
  }
  void release(int i){
    auto& s=slots[i]; const Word begin=s.start/blockRecords,end=begin+s.blocks;
    int j=0;while(j<spanCount && spans[j].begin<begin)++j;
    const bool left=j && spans[j-1].begin+spans[j-1].count==begin;
    const bool right=j<spanCount && spans[j].begin==end;
    if(left){spans[j-1].count+=s.blocks;if(right){spans[j-1].count+=spans[j].count;
      for(int k=j;k+1<spanCount;++k)spans[k]=spans[k+1];--spanCount;}}
    else if(right){spans[j].begin=begin;spans[j].count+=s.blocks;}
    else{for(int k=spanCount;k>j;--k)spans[k]=spans[k-1];spans[j]={begin,s.blocks};++spanCount;}
    if(byId[s.id]==i)byId[s.id]=s.same;
    else for(int j=byId[s.id];j>=0;j=slots[j].same) if(slots[j].same==i){slots[j].same=s.same;break;}
    live-=s.blocks*blockRecords*32;s.state=State::Empty;s.held=false;
  }
};
}

