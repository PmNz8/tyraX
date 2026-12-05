#pragma once
#include <array>
#include <cstdint>
#include <algorithm>
#include "qcut.hpp"

namespace regular_dvd {
// Coordinates in the smallest leaf grid. Only cells bordering the change are inspected.
struct Tile { int x,z,size; };
inline Tile tile(uint32_t id,int width) {
  unsigned x=0,z=0,level=0;
  while (id) {
    unsigned q=(id-1)%4;
    x |= (q&1)<<level; z |= (q>>1)<<level;
    ++level; id=(id-1)/4;
  }
  const int size=width>>level;
  return {int(x)*size,int(z)*size,size};
}
struct Variant { unsigned id, mask; };
struct Transaction {
  qdvd::Change cut{};
  Variant variants[12]{};
  unsigned count=0;
};
class Topology {
 public:
  static constexpr int width=32;
  std::array<unsigned short,width*width> owners{};
  // valid only for published leaves
  unsigned char masks[1365]{};
  template<class Visit>
  void border(Tile t,Visit visit) const {
    for (int d=0;d<t.size;++d) {
      if (t.x) visit(t.x-1,t.z+d,1);
      if (t.x+t.size<width) visit(t.x+t.size,t.z+d,2);
      if (t.z) visit(t.x+d,t.z-1,4);
      if (t.z+t.size<width) visit(t.x+d,t.z+t.size,8);
    }
  }
  unsigned prerequisite(unsigned id) const {
    const auto t=tile(id,width); unsigned coarser=id;
    border(t,[&](int x,int z,int) {
      const auto other=owners[z*width+x];
      if (tile(other,width).size>t.size) coarser=other;
    });
    return coarser;
  }
  bool legalMerge(unsigned id) const {
    const auto t=tile(id,width); bool ok=true;
    border(t,[&](int x,int z,int){ if (tile(owners[z*width+x],width).size*2<t.size) ok=false; });
    return ok;
  }
  unsigned ownerAfter(int x,int z,const qdvd::Change& c,Tile target) const {
    if (x<target.x || z<target.z || x>=target.x+target.size || z>=target.z+target.size)
      return owners[z*width+x];
    if(c.kind==qdvd::Kind::Merge) return c.parent;
    return c.parent*4+1+(x>=target.x+target.size/2)+2*(z>=target.z+target.size/2);
  }
  bool propose(const qdvd::Change& c,Transaction& tx) const {
    if (c.kind==qdvd::Kind::None) return false;
    const auto target=tile(c.parent,width);
    tx={}; tx.cut=c;
    unsigned ids[12]{},count=0;
    for(unsigned i=0;i<c.newCount;++i) ids[count++]=c.newNodes[i];
    bool good=true;
    border(target,[&](int x,int z,int){
      unsigned id=owners[z*width+x];
      for(unsigned j=0;j<count;++j) if(ids[j]==id) return;
      if(count<12) ids[count++]=id; else good=false;
    });
    for(unsigned j=0;j<count && good;++j) {
      unsigned id=ids[j],mask=0; const Tile t=tile(id,width);
      if(!t.size)return false;
      border(t,[&](int x,int z,int side){
        const unsigned neighbor=ownerAfter(x,z,c,target);
        const int size=tile(neighbor,width).size;
        if(size>t.size*2 || size*2<t.size) good=false;
        if(size>t.size) mask|=side;
      });
      if(j<c.newCount || mask!=masks[id]) tx.variants[tx.count++]={id,mask};
    }
    return good;
  }
  void commit(const Transaction& tx) {
    const auto t=tile(tx.cut.parent,width);
    for(int z=t.z;z<t.z+t.size;++z)
      for(int x=t.x;x<t.x+t.size;++x) owners[z*width+x]=ownerAfter(x,z,tx.cut,t);
    for(unsigned i=0;i<tx.count;++i) masks[tx.variants[i].id]=tx.variants[i].mask;
  }
};
}

