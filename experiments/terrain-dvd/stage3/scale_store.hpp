#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <stdexcept>
namespace scale {
inline unsigned width=32,worldMetres=1024,logicalNodes=1365;
inline unsigned long long probes=0,metaReads=0,metaMiss=0,neighbor=0;
inline unsigned tableHigh=0;
template<class T,unsigned N,int Default=0> class Table {
  static_assert(!(N&(N-1)));
  struct Entry {unsigned id=~0u;T value=T(Default);};
  std::array<Entry,N> data{};
  unsigned used=0;
  unsigned index(unsigned id,bool write) const {
    unsigned i=(id*2654435761u)>>(32-__builtin_ctz(N)),hole=N;
    for(unsigned k=0;k<N;++k,i=(i+1)&(N-1)){
      ++probes;
      if(data[i].id==id)return i;
      if(data[i].id==~0u)return write && hole<N?hole:i;
      if(data[i].id==~1u && hole==N)hole=i;
    }
    if(!write || hole<N)return hole;
    throw std::runtime_error("bounded state table full");
  }
 public:
  T get(unsigned id)const{auto i=index(id,false);return i<N && data[i].id==id ? data[i].value:T(Default);}
  void set(unsigned id,T v){
    if(v==T(Default)){unsigned i=index(id,false);if(i<N && data[i].id==id){data[i].id=~1u;--used;}return;}
    unsigned i=index(id,true);if(data[i].id!=id){++used;tableHigh=std::max(tableHigh,used);}
    data[i]={id,v};
  }
  struct Ref {Table& t;unsigned id;operator T()const{return t.get(id);}Ref& operator=(T v){t.set(id,v);return *this;}};
  Ref operator[](unsigned id){return {*this,id};}
  T operator[](unsigned id)const{return get(id);}
  void clear(){*this=Table{};}
};
inline double height(double x,double z){return 12*std::sin(x/900.)+8*std::sin(z/650.);}
}
// Included after qdvd::Node is declared. Metadata is generated on demand.
namespace scale {
struct World {
  struct Entry {unsigned id=~0u;qdvd::Node node{};};
  std::array<Entry,128> cache{};
  const qdvd::Node& get(unsigned id){
    ++metaReads;auto& line=cache[(id*2654435761u)>>25];if(line.id==id)return line.node;
    ++metaMiss;unsigned key=id,x=0,z=0,level=0;
    while(key){unsigned q=(key-1)%4;x|=(q&1)<<level;z|=(q>>1)<<level;key=(key-1)/4;++level;}
    float span=float(worldMetres)/(1u<<level),x0=-float(worldMetres)*.5f+x*span,z0=-float(worldMetres)*.5f+z*span;
    double h=height(x0+span/2,z0+span/2),spread=(12./900+8./650)*span/2+.001;
    qdvd::Node n{};float b[]={x0,float(std::max(-20.,h-spread)),z0,x0+span,float(std::min(20.,h+spread)),z0+span};
    std::copy_n(b,6,n.draw);std::copy_n(b,6,n.traversal);
    bool rough=b[3]>=-float(worldMetres)*.12f && b[0]<=worldMetres*.27f && b[5]>=-float(worldMetres)*.31f && b[2]<=worldMetres*.18f;
    n.error=span*(rough?.030f:.004f);n.id=id;n.records=1536;n.version=3;n.crc=id*2654435761u+3;
    n.bytes=1156;n.expanded=49152;line={id,n};return line.node;
  }
};
struct Catalog {
  World* world=nullptr;
  explicit operator bool()const{return world!=nullptr;}
  const qdvd::Node& operator[](unsigned id)const{return world->get(id);}
};
}
