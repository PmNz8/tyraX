#define heightflight frozen
#include "../runtime/height_selection.hpp"
#undef heightflight
#include <height_selection.hpp>
#include <cassert>
#include <cstdio>
#include <random>
namespace A=frozen::selection;
namespace B=heightflight::selection;
float heights[513][513];
template<class Bounds> struct Source {
  Bounds bounds(int level,int x,int z) const {
    int s=8<<level;
    float low=1e6f,high=-1e6f;
    for(int j=z*s/32;j<=((z+1)*s-1)/32;j++)
      for(int i=x*s/32;i<=((x+1)*s-1)/32;i++){
        auto b=blocks[j][i]; low=std::min(low,b.low);high=std::max(high,b.high);
      }
    return {low-.1f,high+.1f};
  }
  Bounds blocks[16][16];
  Source(){
    for(int j=0;j<16;++j)for(int i=0;i<16;++i){
      auto& b=blocks[j][i]; b={1e6f,-1e6f};
      auto include=[&](int x,int z){
        b.low=std::min(b.low,heights[z][x]);
        b.high=std::max(b.high,heights[z][x]);
      };
      for(int z=0;z<=32;++z)for(int x=0;x<=32;++x)include(i*32+x,j*32+z);
      for(int z=0;z<2;++z)for(int x=0;x<2;++x)include((i/2+x)*64,(j/2+z)*64);
    }
  }
  bool ready(int,int,int){return true;}
};
namespace pyramid {
namespace selection=B;
constexpr int count=16;
B::Bounds bounds[16][16];
#include "upper.hpp"
}
template<class X,class Y> void equalMaps(const X& a,const Y& b){
  assert(a.size()==b.size());
  for(const auto& item:a){
    auto it=b.find(item.first);
    assert(it!=b.end() && it->second==item.second);
  }
}
template<class T> void resident(T& opt){
  if constexpr(requires {opt.resident;})opt.resident=true;
}
int main(){
  auto file=std::fopen("../inputs/HEIGHT.BIN","rb");
  assert(file && std::fread(heights,1,sizeof(heights),file)==sizeof(heights));
  std::fclose(file);
  Source<A::Bounds> src;
  Source<B::Bounds> trial;
  for(int z=0;z<16;++z)for(int x=0;x<16;++x)
    pyramid::bounds[z][x]=trial.blocks[z][x];
  pyramid::prepareUpper();
  for(int level=0;level<7;++level)for(int z=0;z<B::grid(level);++z)for(int x=0;x<B::grid(level);++x){
    auto f=pyramid::region(level,x,z),ref=trial.bounds(level,x,z);
    assert(f.low-.1f==ref.low && f.high+.1f==ref.high);
  }
  std::puts("5461 bound pairs match");
  A::Plan a;B::Plan b;
  std::mt19937 rnd(8461);
  unsigned limited=0,partial=0,demoted=0;
  for(int n=0;n<6000;++n){
    float x=(int(rnd()%110000)-55000)*.01f,z=(int(rnd()%110000)-55000)*.01f;
    if(n%7==0)x=16.f*(int(rnd()%65)-32);
    if(n%11==0)z=x;
    float y=heights[std::clamp(int(z/2+256),0,512)][std::clamp(int(x/2+256),0,512)]+(rnd()%1600)*.1f;
    A::Options o;B::Options p;
    resident(p);
    for(int l=1;l<7;++l){
      float radius=std::array<float,7>{0,48,80,144,288,576,1152}[l];
      if(n%5==1)radius*=(1+(rnd()%6))*.25f;
      o.splitSquared[l]=p.splitSquared[l]=radius*radius;
    }
    o.nearDistanceSquared=p.nearDistanceSquared=o.splitSquared[6];
    if(n%3==0){
      ++limited;
      o.nearReserve=p.nearReserve=0;
      o.maxChildren=p.maxChildren=4+rnd()%110;
    }
    if(n%13==0)o.horizonSquared=p.horizonSquared=1;
    auto check=[&](){
      equalMaps(a.masks,b.masks); equalMaps(a.coarseCorners,b.coarseCorners);
      assert(a.desired==b.desired && a.selected==b.selected &&
             a.admittedChildren==b.admittedChildren && a.rootOrder==b.rootOrder);
      assert(a.leaves.size()==b.leaves.size());
      for(unsigned i=0;i<a.leaves.size();++i){
        auto u=a.leaves[i]; auto v=b.leaves[i];
        assert(u.x==v.x && u.z==v.z && u.size==v.size && u.level==v.level);
      }
    };
    A::buildInto(a,o,{x,y,z},1,src);
    B::buildInto(b,p,{x,y,z},1,trial);
    check();
    demoted+=!a.balanceIdentity;
    if(n%4==0 && !a.masks.empty()){
      auto item=*a.masks.begin();
      int l=item.first>>48,i=item.first&0xffffff,j=(item.first>>24)&0xffffff;
      A::clearDescendants(a,l,i,j);B::clearDescendants(b,l,i,j);
      a.masks[item.first]=b.masks[item.first]=0;
      A::balance(a,1,7);B::balance(b,1,7);
      check();++partial;
    }
  }
  std::printf("6000 tested, %u budgeted, %u changed by balance, %u extra trims\n",limited,demoted,partial);
}
