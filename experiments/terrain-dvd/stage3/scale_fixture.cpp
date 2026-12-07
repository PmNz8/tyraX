#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <vector>
#include "host_context.hpp"
using namespace qdvd_game;
static qdvd::View camera(unsigned f,float agl,float radius){
  float x=-200,z=-100,angle=0;
  if(f>=80 && f<220)x=-200+(f-80)*400.f/140;
  else if(f>=220 && f<320)x=200-(f-220);
  else if(f>=320 && f<480){float t=(f-320)/160.f;x=100-200*t;z=-100+200*t;angle=2.35619f;}
  else if(f>=480){x=-100;z=100;angle=2.35619f+3.14159265f*std::min(1.f,(f-480)/40.f);}
  if(f>=1120){x+=1.625f*(f-1120);z-=.063f*(f-1120);}
  qdvd::View v{};v.eye[0]=x;v.eye[1]=scale::height(x,z)+agl;v.eye[2]=z;
  float dx=std::cos(angle),dz=std::sin(angle),cy=.93f,sy=-.36756f;
  float fw[]={dx*cy,sy,dz*cy},rt[]={-dz,0,dx},up[]={-dx*sy,cy,-dz*sy};
  for(unsigned k=0;k<3;++k){v.planes[0][k]=fw[k];v.planes[1][k]=-fw[k];
    v.planes[2][k]=rt[k]+.65983f*fw[k];v.planes[3][k]=-rt[k]+.65983f*fw[k];
    v.planes[4][k]=up[k]+.57735f*fw[k];v.planes[5][k]=-up[k]+.57735f*fw[k];
    v.ahead[k]=v.eye[k]+8*fw[k];}
  for(auto& p:v.planes)p[3]=-p[0]*x-p[1]*v.eye[1]-p[2]*z;
  v.planes[0][3]-=.1f;v.planes[1][3]+=51200;v.planeMask=63;v.focalPx=387.979f;
  v.radius=radius;v.prefetchDistance=48;return v;
}
static void verify(const std::map<unsigned,unsigned>& leaves){
  // Independent verifier storage. No planner or store method can access it.
  unsigned width=scale::width;std::vector<int> owners(width*width,-1);
  for(auto [id,m]:leaves){auto t=regular_dvd::tile(id,width);for(int z=t.z;z<t.z+t.size;++z)for(int x=t.x;x<t.x+t.size;++x){
    auto& cell=owners[z*width+x];assert(cell==-1);cell=id;}}
  for(int id:owners)assert(id>=0);
  for(auto [id,m]:leaves){auto t=regular_dvd::tile(id,width);unsigned mask=0;
    auto edge=[&](int x,int z,unsigned side){if(x<0||z<0||x>=int(width)||z>=int(width))return;
      auto o=regular_dvd::tile(owners[z*width+x],width);assert(t.size<=2*o.size && o.size<=2*t.size);
      if(t.size<o.size)mask|=side;};
    for(int j=0;j<t.size;++j){edge(t.x-1,t.z+j,1);edge(t.x+t.size,t.z+j,2);edge(t.x+j,t.z-1,4);edge(t.x+j,t.z+t.size,8);}
    assert(mask==m);}
}
int main(int argc,char** argv){
  if(argc!=6)return 2;
  scale::worldMetres=std::atoi(argv[1]);unsigned radius=std::atoi(argv[2]),agl=std::atoi(argv[3]);fakeDelay=std::atoi(argv[4]);
  scale::width=scale::worldMetres/32;scale::logicalNodes=(4*scale::width*scale::width-1)/3;
  layout.width=scale::width;layout.present.set(0,true);
  scale::World world;assert(store.setup({&world},scale::logicalNodes));stripMode=true;frontierFirst=0;
  unsigned ratio=0;for(unsigned i=0;i<16;++i){auto p=qregular::pattern(16,i,true);ratio=std::max(ratio,(p.records*1024u+p.triangles-1)/p.triangles);}
  limits.maxTriangles=15000;limits.maxRecords=(15000*ratio+1023)/1024;limits.maxBags=maxSlots;limits.recordsPerPackage=75;
  limits.maxPackages=(limits.maxRecords+74)/75+maxSlots;
  int root=store.reserve(0,0);store.slots[root].state=State::Ready;store.slots[root].held=false;store.activate(root);
  std::ofstream out(argv[5]);out<<"frame,leaves,drawn,surface,live,slots,queue,beneficiary,visits,metaReads,metaMiss,hashProbes,neighborTests,publication,needCount,slotRefusals,byteRefusals,budgetRefusals,exitRefusals,closestDraw3D,lod0,signature,actionable,funded,served,invalidated\n";
  std::ofstream picture(std::string(argv[5])+".cut");
  for(unsigned f=0;f<1280;++f,++epoch){
    qdvd::View v=camera(f,agl,radius);current={};
    scale::metaReads=scale::metaMiss=scale::probes=scale::neighbor=0;
    auto change=store.cut.plan(v,limits,epoch,pressure!=0);if(pressure)--pressure;
#ifdef STAGE3_SERVICE
    change=selectWork(change,v);
#endif
    prepare(change,v);
    unsigned drawn=0,tris=0,lod0=0,slots=0;double closest=1e9;
    std::map<unsigned,unsigned> leaves;
    store.cut.draw(v,[&](unsigned id){auto& slot=store.slots[store.find(id)];slot.lastDraw=epoch;slot.drew=true;++drawn;
      tris+=qregular::pattern(16,slot.mask,true).triangles;auto t=regular_dvd::tile(id,scale::width);lod0+=t.size==1;
      closest=std::min(closest,double(std::sqrt(qdvd::distanceSquared(v.eye,store.nodes[id].traversal))));});
    for(auto& s:store.slots)if(s.state!=State::Empty){++slots;if(store.find(s.id)==int(&s-store.slots))leaves.emplace(s.id,s.mask);}
    assert(slots<=maxSlots && store.live<=totalRecords*32);
    unsigned long long sig=14695981039346656037ull;
    for(auto [id,m]:leaves)for(auto w:{id,m,id*2654435761u+3,3u})sig=(sig^w)*1099511628211ull;
    auto reads=scale::metaReads,miss=scale::metaMiss,probes=scale::probes,neighbor=scale::neighbor;
    if(current.splits || current.merges || f==0)verify(leaves);
    unsigned need=0,actionable=0,ref[4]{};
    if(f%60==0 || f==1119)for(auto [id,m]:leaves)if(store.cut.wantsSplit(id)){
      ++need;auto a=now(store.cut.offer(qdvd::Kind::Split,id),v);
      actionable+=a.reason==0;ref[0]+=!!(a.reason&terrain_scheduler::Slots);ref[1]+=!!(a.reason&terrain_scheduler::Arena);
      ref[2]+=!!(a.reason&terrain_scheduler::Visible);ref[3]+=!!(a.reason&terrain_scheduler::Fence);
    }
    out<<f<<','<<leaves.size()<<','<<drawn<<','<<tris<<','<<store.live<<','<<slots<<','<<(job.active?job.tx.count:0)<<','<<beneficiary<<','
       <<store.cut.stats.visited+store.cut.stats.desiredVisited<<','<<reads<<','<<miss<<','<<probes<<','<<neighbor<<','
       <<current.splits+current.merges<<','<<need<<','<<ref[0]<<','<<ref[1]<<','<<ref[2]<<','<<ref[3]<<','<<closest<<','<<lod0<<','<<sig<<','<<actionable<<','<<fundedCount<<','<<servedCount<<','<<invalidatedCount<<'\n';
    if(f==1119)for(auto [id,m]:leaves){auto t=regular_dvd::tile(id,scale::width);const auto& n=store.nodes[id];
      float dist=std::sqrt(qdvd::distanceSquared(v.eye,n.traversal));picture<<id<<' '<<m<<' '<<t.x<<' '<<t.z<<' '<<t.size<<' '<<dist<<' '<<n.error*v.focalPx/std::max(.1f,dist)<<'\n';}
  }
  terrain_scheduler::Capacity<64> bad{};
  bad.arenaBlocks=totalRecords/blockRecords;bad.blockBytes=blockRecords*32;
  unsigned blocks=slotBlocks(0);
  for(unsigned i=0;i<64;++i)bad.leases[i]={21+i,0,i*blocks,blocks,0,true,true,false,false,false};
  Transaction next{};next.count=4;for(unsigned i=0;i<4;++i)next.variants[i]={85+i,0};
  int ids[12];auto negative=bad.acquire(next,slotBlocks,ids);
  assert(negative.reason==terrain_scheduler::Slots && negative.uniquePeak==68);
  std::cout<<sizeof(store)<<' '<<sizeof(world)<<' '<<sizeof(layout)<<' '<<sizeof(failed)+sizeof(cooldown)<<' '<<sizeof(job)<<' '<<scale::tableHigh<<' '<<negative.reason<<'\n';
}
