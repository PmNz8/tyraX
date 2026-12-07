// The generated host store retains the real allocator, planner, publication and masks.
// Only DVD/EE expansion and the renderer are replaced by a deterministic source and fence clock.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <set>
#include <vector>
#include "host_store.hpp"
namespace qdvd_game {
inline Store store;
inline qdvd::Limits limits;
inline unsigned char failed[maxNodes]{};
inline unsigned pressure=0;
inline int shade=0,residentCount=0;
inline void fail(unsigned code){std::cerr<<"invariant "<<code<<"\n";std::abort();}
#include "transaction.inc"
inline bool admissibleMerge(unsigned id){return id>=frontierFirst && layout.legalMerge(id);}
inline bool eligibleSplit(unsigned id){return epoch>=cooldown[id];}
inline unsigned effectiveMask(unsigned id){return store.cut.isPublished(id)?layout.masks[id]:0;}
void decision(unsigned,unsigned,unsigned,unsigned,unsigned){}
bool witnessFrame(){return false;}
}
using namespace qdvd_game;
static unsigned check() {
  std::set<unsigned> ids(layout.owners.begin(),layout.owners.end());
  std::array<unsigned char,totalRecords/blockRecords> occupied{};
  for(unsigned i=0;i<maxSlots;++i){
    const auto& s=store.slots[i];if(s.state==State::Empty)continue;
    for(unsigned b=s.start/blockRecords;b<s.start/blockRecords+s.blocks;++b){assert(b<occupied.size() && !occupied[b]);occupied[b]=1;}
  }
  unsigned sum=0;
  for(unsigned id:ids){
    assert(store.cut.isPublished(id) && store.ready(id));
    const auto t=regular_dvd::tile(id,layout.width);sum+=t.size*t.size;
    for(int z=t.z;z<t.z+t.size;++z)for(int x=t.x;x<t.x+t.size;++x)assert(layout.owners[z*layout.width+x]==id);
    unsigned mask=0;layout.border(t,[&](int x,int z,int side){
      const auto v=regular_dvd::tile(layout.owners[z*layout.width+x],layout.width);
      assert(v.size<=t.size*2 && t.size<=2*v.size);if(v.size>t.size)mask|=side;
    });
    assert(mask==layout.masks[id] && store.slots[store.find(id)].mask==mask);
  }
  assert(sum==unsigned(layout.width*layout.width));return ids.size();
}
static unsigned long long signature(){
  unsigned long long h=14695981039346656037ull;
  std::set<unsigned> ids(layout.owners.begin(),layout.owners.end());
  for(auto id:ids)for(auto w:{id,unsigned(layout.masks[id]),store.nodes[id].crc,store.nodes[id].version}){
    for(int j=0;j<4;++j){h=(h^(w&255u))*1099511628211ull;w>>=8;}
  }
  return h;
}
static void shift(qdvd::View& v,float dx,float dz,bool turn){
  for(auto& p:v.planes){
    p[3]-=p[0]*dx+p[2]*dz;
    if(turn){p[3]+=2*(p[0]*(v.eye[0]+dx)+p[2]*(v.eye[2]+dz));p[0]=-p[0];p[2]=-p[2];}
  }
  v.eye[0]+=dx;v.eye[2]+=dz;v.ahead[0]+=dx;v.ahead[2]+=dz;
  if(turn){v.ahead[0]=2*v.eye[0]-v.ahead[0];v.ahead[2]=2*v.eye[2]-v.ahead[2];}
  v.xz[0]+=dx;v.xz[1]+=dz;v.xz[2]+=dx;v.xz[3]+=dz;
}
int main(int argc,char** argv){
  if(argc!=5)return 2;
  std::ifstream index(argv[1],std::ios::binary);index.seekg(32);
  std::vector<qdvd::Node> nodes(maxNodes);index.read(reinterpret_cast<char*>(nodes.data()),nodes.size()*sizeof(nodes[0]));assert(index);
  assert(store.setup(nodes.data(),nodes.size()));stripMode=true;frontierFirst=1;
  unsigned ratio=0;for(unsigned i=0;i<16;++i){auto p=qregular::pattern(16,i,true);ratio=std::max(ratio,(p.records*1024u+p.triangles-1)/p.triangles);}
  limits.maxTriangles=15000;limits.maxRecords=(15000*ratio+1023)/1024;limits.maxBags=maxSlots;limits.recordsPerPackage=75;
  limits.maxPackages=(limits.maxRecords+74)/75+maxSlots;
  std::ifstream in(argv[2]);unsigned words,slotN;in>>epoch>>words>>slotN;
  qdvd::View base{};assert(words*4==sizeof(base));for(unsigned i=0;i<words;++i){
    unsigned w;in>>w;std::memcpy(reinterpret_cast<char*>(&base)+4*i,&w,4);
  }
  std::set<unsigned> branches;
  for(unsigned c=0;c<slotN;++c){
    unsigned i,id,mask,roles,begin,length,generation,birth,last;in>>i>>id>>mask>>roles>>begin>>length>>generation>>birth>>last;
    auto& s=store.slots[i];s.id=id;s.mask=mask;s.state=State::Ready;s.start=begin*blockRecords;s.blocks=length;
    s.generation=generation;s.birth=birth;s.lastDraw=last;s.held=roles&4;s.drew=last!=0 || (roles&8);
    store.sequence=std::max(store.sequence,generation);store.live+=length*blockRecords*32;
    s.same=store.byId[id];store.byId[id]=i;
    if(roles&1){store.activate(i);for(unsigned n=id;n>0;){n=(n-1)/4;branches.insert(n);}}
  }
  assert(in);store.spanCount=0;
  std::vector<bool> used(totalRecords/blockRecords);
  for(auto& s:store.slots)if(s.state!=State::Empty)for(unsigned j=0;j<s.blocks;++j)used[s.start/blockRecords+j]=true;
  for(unsigned i=0;i<used.size();){if(used[i]){++i;continue;}unsigned j=i;while(j<used.size() && !used[j])++j;store.spans[store.spanCount++]={i,j-i};i=j;}
  for(auto id:branches){
    auto change=store.cut.offer(qdvd::Kind::Split,id);assert(store.cut.publish(change,[](unsigned){return true;}));
    // Intermediate BFS restoration may not yet be balanced. Install the recorded final map below.
  }
  for(unsigned i=0;i<maxSlots;++i){auto& s=store.slots[i];if(s.state==State::Empty || store.find(s.id)!=int(i))continue;
    auto t=regular_dvd::tile(s.id,layout.width);
    for(int z=t.z;z<t.z+t.size;++z)for(int x=t.x;x<t.x+t.size;++x)layout.owners[z*layout.width+x]=s.id;
    layout.masks[s.id]=s.mask;
  }
  check();const int scenario=std::atoi(argv[3]);
  std::ofstream out(argv[4]);out<<"frame,published,signature,kind,parent,queue,changeMarker,visible,splits,merges,beneficiary,donor,blocked,reason,delay,fault\n";
  std::ofstream refusals(std::string(argv[4])+".needs");
  refusals<<"frame target parent reason distance px beforeTris afterTris occupied recoverable peak incomingBytes retainedBytes largestFree published pinned held protected variants\n";
  if(scenario==1)shift(base,4,-3,false);if(scenario==2)shift(base,-12,8,true);
  fakeDelay=scenario==3?6:0;injectOnce=scenario==4;
  if(scenario==5)for(auto& s:store.slots)if(s.state!=State::Empty){s.drew=true;s.lastDraw=epoch;}
  for(unsigned f=0;f<780;++f,++epoch){
    qdvd::View v=base;if(f>=600)shift(v,float(f-600)*.5f,0,true);
    current={};auto proposal=store.cut.plan(v,limits,epoch,pressure!=0);if(pressure)--pressure;
#ifdef STAGE3_HOST
    if(f==0 || f==100 || f==599 || f==600 || f==720){
      for(unsigned id=0;id<maxNodes;++id)if(store.cut.isPublished(id) && store.cut.wantsSplit(id)){
        auto a=now(store.cut.offer(qdvd::Kind::Split,id),v);auto& g=a.physical;
        float d=std::sqrt(qdvd::distanceSquared(v.eye,store.nodes[id].traversal));
        refusals<<f<<' '<<id<<' '<<a.tx.cut.parent<<' '<<a.reason<<' '<<d<<' '<<store.nodes[id].error*v.focalPx/std::max(.1f,d)
          <<' '<<store.cut.stats.visible.triangles<<' '<<a.next.triangles<<' '<<g.occupied<<' '<<g.reclaimable<<' '<<g.uniquePeak
          <<' '<<g.incomingBytes<<' '<<g.protectedBytes<<' '<<g.largestFreeBytes<<' '<<g.published<<' '<<g.pinned<<' '<<g.incoming<<' '<<g.protectedSlots;
        for(unsigned j=0;j<a.tx.count;++j)refusals<<' '<<a.tx.variants[j].id<<':'<<a.tx.variants[j].mask;
        refusals<<'\n';
      }
    }
#endif
    auto before=store.cut.revision();
#ifdef STAGE3_SERVICE
    proposal=selectWork(proposal,v);
#endif
    prepare(proposal,v);
    unsigned count=check();
    if(before!=store.cut.revision())assert(current.splits+current.merges==1);
    store.cut.draw(v,[&](unsigned id){auto& s=store.slots[store.find(id)];s.lastDraw=epoch;s.drew=true;});
    unsigned target=~0u,donorId=~0u;
#ifdef STAGE3_HOST
    target=beneficiary;donorId=donor;
#endif
    out<<f<<','<<count<<','<<signature()<<','<<int(proposal.kind)<<','<<proposal.parent<<','<<job.active<<','<<current.cutHash<<','<<store.cut.stats.visible.triangles<<','<<current.splits<<','<<current.merges<<','<<target<<','<<donorId<<','<<current.blockedRam<<','<<store.cut.stats.deniedByMemory<<','<<fakeMisses<<','<<fakeFailures<<'\n';
  }
  return 0;
}
