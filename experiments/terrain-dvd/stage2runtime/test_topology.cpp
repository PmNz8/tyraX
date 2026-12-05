#include "topology.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <set>
using namespace regular_dvd;
static qdvd::Change change(unsigned parent,bool split) {
  qdvd::Change c{}; c.kind=split?qdvd::Kind::Split:qdvd::Kind::Merge;c.parent=parent;
  (split?c.oldNodes:c.newNodes)[0]=parent;
  for(unsigned j=0;j<4;++j)(split?c.newNodes:c.oldNodes)[j]=4*parent+1+j;
  c.oldCount=split?1:4;c.newCount=split?4:1;return c;
}
static void check(const Topology& t){
  std::set<unsigned> ids(t.owners.begin(),t.owners.end());
  for(auto id:ids){
    auto b=tile(id,t.width);unsigned mask=0;
    for(int z=b.z;z<b.z+b.size;++z) for(int x=b.x;x<b.x+b.size;++x)assert(t.owners[z*t.width+x]==id);
    t.border(b,[&](int x,int z,int side){
      auto neighbor=tile(t.owners[z*t.width+x],t.width);
      assert(neighbor.size<=2*b.size && 2*neighbor.size>=b.size);
      if(neighbor.size>b.size)mask|=side;
    });
    assert(t.masks[id]==mask);
  }
}
int main(){
  Topology t{}; std::mt19937 rng(20261204);unsigned published=0,denied=0,adjacentVariants=0;
  for(unsigned i=0;i<8000;++i){
    unsigned id=t.owners[rng()%1024];bool split=id==0 || (id<341 && (rng()&1));
    if(!split){id=(id-1)/4;
      bool siblings=true;
      for(unsigned j=1;j<=4;++j){auto b=tile(id*4+j,t.width);
        if(t.owners[b.z*t.width+b.x]!=id*4+j)siblings=false;}
      if(!siblings)continue;
    }
    const auto old=t;Transaction tx;
    if(!t.propose(change(id,split),tx)){++denied;assert(t.owners==old.owners);continue;}
    if((rng()%7)==0){assert(t.owners==old.owners);continue;} // cancelled or incoming slot unavailable
    adjacentVariants+=tx.count-tx.cut.newCount;t.commit(tx);++published;check(t);
  }
  assert(published>100 && denied>0 && adjacentVariants>100);
  std::printf("PASS: %u atomic changes, %u changed neighbour variants, %u denied unbalanced operations\n",
      published,adjacentVariants,denied);
}

