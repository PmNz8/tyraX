#pragma once
#include "qdvd_store.hpp"
#include <cstdio>
#include <cmath>

namespace qdvd_game {
using namespace T2m;
inline Store store;
inline qdvd::Limits limits;
inline std::unique_ptr<qdvd::Node[]> catalog;
inline bool started=false;
inline int profile=0, residentCount=0, disableCull=0, faultDelay=0, faultRate=0;
inline Word pressure=0, activeCount=0, activeNodes[4]{}, activeGen[4]{};
inline Word pendingParent=~0u;
inline qdvd::Kind pendingKind=qdvd::Kind::None;
inline float previousEye[3]{};
inline bool haveEye=false;
inline unsigned char failed[maxNodes]{};

inline Tyra::Color shade(float x,float y,float z) {
  // At a native grid point these are exactly A's four clamped height samples.
  // At an off-grid QEM point the same central difference evaluates A's triangular surface.
  const auto height=[](float x,float z) {
    return terrainHeightAtScene(g_activeScene,std::clamp(x,-512.f,512.f),std::clamp(z,-512.f,512.f));
  };
  V3 n={height(x-2,z)-height(x+2,z),4.f,height(x,z-2)-height(x,z+2)};
  const float len=std::sqrt(n.x*n.x+n.y*n.y+n.z*n.z);
  n.x/=len; n.y/=len; n.z/=len;
  const V3 world={x,y,z};
  V3 light=shadeOf(n);
  const V3 point=pointLightAt(world,n), emission=emissiveLightAt(world,n);
  return Tyra::Color(255*TERRAIN_TINT_R*std::min(1.f,light.x+point.x+emission.x),
                     255*TERRAIN_TINT_G*std::min(1.f,light.y+point.y+emission.y),
                     255*TERRAIN_TINT_B*std::min(1.f,light.z+point.z+emission.z),128.f);
}

inline bool readCatalog() {
  struct FileHeader { char magic[4]; Word version, size, stride, count, depth, page, bytes; } h{};
  FILE* f=std::fopen("cdrom0:\\QINDEX.BIN;1","rb");
  if (!f) return false;
  bool valid=std::fread(&h,1,sizeof(h),f)==sizeof(h) && std::memcmp(h.magic,"QDV1",4)==0 &&
      h.version==1 && h.size==sizeof(h) && h.stride==sizeof(qdvd::Node) &&
      h.count>0 && h.count<=maxNodes && h.depth<=5 && h.bytes==store.disc.length &&
      h.page==Pages::pageBytes;
  Word count=1,level=1;
  if (valid) for (Word i=0;i<h.depth;++i) { level*=4; count+=level; }
  valid=valid && count==h.count;
  if (valid) {
    catalog.reset(new(std::nothrow) qdvd::Node[h.count]);
    valid=catalog && std::fread(catalog.get(),h.stride,h.count,f)==h.count && std::fgetc(f)==EOF;
  }
  std::fclose(f);
  if (!valid) return false;
  Word previous=0;
  for (Word i=0;i<count;++i) {
    const auto& n=catalog[i];
    if (n.id!=i || n.version!=1 || !n.records || n.records%3 || n.records>totalRecords ||
        n.bytes!=16*n.records || n.expanded!=32*n.records || n.offset%16 || n.offset<previous ||
        n.offset>h.bytes || n.bytes>h.bytes-n.offset || !(n.error>=0) || !std::isfinite(n.error))
      return false;
    previous=n.offset+n.bytes;
    for (int k=0;k<3;++k) {
      if (!(std::isfinite(n.traversal[k]) && std::isfinite(n.traversal[k+3]) &&
            n.traversal[k]<=n.draw[k] && n.draw[k]<=n.draw[k+3] && n.draw[k+3]<=n.traversal[k+3])) return false;
      if (i && (catalog[(i-1)/4].traversal[k]>n.traversal[k] ||
                catalog[(i-1)/4].traversal[k+3]<n.traversal[k+3])) return false;
    }
  }
  qdvd_mailbox.nodes=count; qdvd_mailbox.inputBytes=h.bytes;
  return store.setup(catalog.get(),count);
}

inline void startup() {
  if (started || qdvd_mailbox.state) return;
  const Word before=ticks();
  qdvd_mailbox.stage=1;
  int tris=15000, milliPx=2000;
  if (FILE* f=std::fopen("cdrom0:\\QTEST.CFG;1","r")) {
    int longFlag=0;
    const int ok=std::fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d",
        &profile,&tris,&milliPx,&residentCount,&disableCull,&faultDelay,&faultRate,&diagnostics,&longFlag,
        &pacedSpeed,&store.injectBadCrc);
    longRun=longFlag==1;
    std::fclose(f);
    if (ok<7 || (profile!=9 && (profile<0 || profile>2)) || (tris!=10000 && tris!=15000) ||
        milliPx<=0 || milliPx>16000 || residentCount<0 || residentCount>64 ||
        faultDelay<0 || faultRate<0) { fail(10); return; }
  }
  // An equal-logger scene with the same collision heightfield isolates the
  // incremental cost of drawing terrain, including engine-owned allocations.
  if (profile==9) { qdvd_mailbox.stage=9; return; }
  limits.maxTriangles=tris; limits.maxRecords=tris*3; limits.maxBags=64;
  limits.maxPackages=1+limits.maxRecords/111+limits.maxBags; limits.errorPx=milliPx/1000.f;
  qdvd_mailbox.stage=2;
  if (!store.disc.open()) { fail(11); return; }
  qdvd_mailbox.stage=3;
  if (!readCatalog()) { fail(12); return; }
  qdvd_mailbox.streamCapacity=totalRecords*32; qdvd_mailbox.slotCount=maxSlots;
  qdvd_mailbox.stage=4;
  const Word preload=std::min(store.count,Word(std::max(1,residentCount)));
  for (Word id=0;id<preload;++id) {
    const int i=store.reserve(id);
    if (i<0) { fail(13); return; }
    Slot& s=store.slots[i];
    const Word waitStart=ticks();
    while (!store.ready(id)) {
      store.advance(i,id,s.generation,shade,true);
      if (s.state==State::Failed || ticks()-waitStart>8u*294912000u) { fail(14); return; }
    }
    s.held=false;
    if (id) store.cold(i);
  }
  store.disc.delay=faultDelay; store.disc.injectEvery=faultRate;
  started=true; qdvd_mailbox.stage=5; qdvd_mailbox.bootReady=preload;
  qdvd_mailbox.bootTicks=ticks()-before;
}

inline qdvd::View makeView(Tyra::Engine* engine,const Tyra::Vec4& eye,const Tyra::Vec4& look) {
  qdvd::View view{};
  view.eye[0]=eye.x; view.eye[1]=eye.y; view.eye[2]=eye.z;
  float delta[3]{};
  for (int k=0;k<3;++k) {
    delta[k]=haveEye?std::clamp(view.eye[k]-previousEye[k],-32.f,32.f):0.f;
    previousEye[k]=view.eye[k];
  }
  haveEye=true;
  const Tyra::Plane* planes=engine->renderer.core.renderer3D.frustumPlanes.getAll();
  for (int i=0;i<6;++i) {
    view.planes[i][0]=planes[i].normal.x; view.planes[i][1]=planes[i].normal.y;
    view.planes[i][2]=planes[i].normal.z; view.planes[i][3]=planes[i].distance;
  }
  view.planeMask=disableCull ? 0u : 63u;
  view.focalPx=448.f/(2.f*std::tan(3.14159265f/6.f));
  const Word lead=std::min(Word(60),store.disc.latency+4u);
  const float facing[]={look.x-eye.x,look.y-eye.y,look.z-eye.z};
  const float norm=std::sqrt(facing[0]*facing[0]+facing[1]*facing[1]+facing[2]*facing[2]);
  for (int k=0;k<3;++k) view.ahead[k]=view.eye[k]+std::clamp(delta[k]*lead,-32.f,32.f)+
        (norm>.001f?8.f*facing[k]/norm:0.f);
  view.prefetchDistance=48;
  if (profile==0) {
    view.window=true;
    for (int k=0;k<2;++k) {
      const float p=view.eye[2*k], shift=std::clamp(delta[2*k]*float(TERRAIN_CHUNK_LEAD_FRAMES),-32.f,32.f);
      auto tile=[](float v) { return std::clamp(int((v+512.f)/32.f),0,31); };
      // Conservative native draw+lead envelope and retention ring (2 cells).
      view.xz[k]=-512.f+32*std::max(0,tile(p+std::min(0.f,shift)-256)-2);
      view.xz[2+k]=-512.f+32*std::min(32,tile(p+std::max(0.f,shift)+256)+3);
    }
  } else if (profile==1) view.radius=512;
  return view;
}

inline void clearWork() {
  for (Word k=0;k<activeCount;++k) {
    const int i=store.find(activeNodes[k]);
    if (i<0) continue;
    auto& s=store.slots[i]; s.held=false;
    if (s.id && !store.cut.isPublished(s.id)) store.cold(i);
  }
  activeCount=0; pendingParent=~0u; pendingKind=qdvd::Kind::None;
}

inline Word prepBegin=0;
// The pilot measured up to 116 us for a 24-record expansion. A 12-record
// slice and 70 us of headroom leave time for the last slice and publication.
constexpr Word sliceDeadline=126812;
inline void prepare(const qdvd::Change& change) {
  if (change.kind!=pendingKind || change.parent!=pendingParent) {
    if (activeCount) {
      ++current.cancels;
      for (Word k=0;k<activeCount;++k) event(6,activeNodes[k],activeGen[k],epoch,change.parent);
    }
    clearWork();
    if (change.kind==qdvd::Kind::None) return;
    for (Word k=0;k<change.newCount;++k) {
      const Word id=change.newNodes[k];
      if (failed[id] || (residentCount>0 && !store.ready(id))) { clearWork(); return; }
      const int i=store.reserve(id);
      if (i<0) { clearWork(); ++current.blockedRam; pressure=8; return; }
      auto& s=store.slots[i]; s.held=true;
      activeNodes[activeCount]=id; activeGen[activeCount++]=s.generation;
    }
    pendingParent=change.parent; pendingKind=change.kind;
    for (Word k=0;k<activeCount;++k) event(1,activeNodes[k],activeGen[k],epoch,change.parent);
  }
  bool all=true;
  for (Word k=0;k<activeCount;++k) {
    const Word id=activeNodes[k];
    if (store.ready(id)) continue;
    const int i=store.find(id); if (i<0) { fail(21); return; }
    Slot& s=store.slots[i];
    if (s.generation!=activeGen[k]) { fail(22); return; }
    current.node=id; current.generation=s.generation; current.requestFrame=s.birth;
    while (!store.ready(id) && ticks()-prepBegin<sliceDeadline) {
      auto r=store.advance(i,id,activeGen[k],shade,false);
      if (s.state==State::Failed) {
        failed[id]=1; clearWork(); return;
      }
      if (r!=Pages::Hit) { all=false; break; }
    }
    if (!store.ready(id)) { all=false; break; }
  }
  if (!all || !activeCount) return;
  if (!store.cut.publish(change,[](Word id){return store.ready(id);})) return;
  ++qdvd_mailbox.publications;
  current.cutHash=(change.parent+1) | (change.kind==qdvd::Kind::Merge ? 0x80000000u : 0u);
  for (Word k=0;k<activeCount;++k) event(4,activeNodes[k],activeGen[k],epoch,change.parent);
  if (change.kind==qdvd::Kind::Split) ++current.splits; else ++current.merges;
  for (Word k=0;k<change.oldCount;++k) {
    int i=store.find(change.oldNodes[k]); if(i>=0 && store.slots[i].id) store.cold(i);
  }
  clearWork();
}

template<class Emit>
void render(Tyra::Engine* engine,Tyra::StaPipInfoBag* info,const Tyra::Vec4& eye,
            const Tyra::Vec4& look,Emit emit) {
  if (!started || qdvd_mailbox.state==2) return;
  if (terrain_stage2::measuring) {
    observation=terrain_stage2::frame;
    startLog(terrain_stage2::limit);
  }
  current={}; current.drawHash=2166136261u;
  const Word begin=ticks();
  auto view=makeView(engine,eye,look);
  static qdvd::View previousView{};
  static qdvd::Change previousChange{};
  static Word previousRevision=0,lastPlan=0;
  const bool sameView=std::memcmp(&previousView,&view,sizeof(view))==0;
  const bool reuse=sameView && !pressure && previousRevision==store.cut.revision() &&
                   epoch-lastPlan<16;
  if (!reuse) {
    previousChange=store.cut.plan(view,limits,epoch,pressure!=0);
    previousRevision=store.cut.revision(); previousView=view; lastPlan=epoch;
  }
  const auto& change=previousChange;
  if (pressure) --pressure;
  const auto& stat=store.cut.stats;
  current.visited=reuse ? 0 : stat.visited+stat.desiredVisited;
  current.flags=reuse ? 1u : 0u; current.desired=stat.desiredVisibleBags;
  current.denied=stat.deniedByBudget; current.overGeom=stat.overBudget;
  current.select=ticks()-begin;
  prepBegin=ticks(); prepare(change);
  current.prepare=ticks()-prepBegin; current.overTime=current.prepare>147456;
  current.queue=activeCount; current.liveBytes=store.live; current.revision=store.cut.revision();
  for (const Slot& s : store.slots) {
    current.ready+=s.state==State::Ready;
    if (s.drew && epoch-s.lastDraw<2 && !store.cut.isPublished(s.id)) {
      ++current.retiring; current.retiredBytes+=s.blocks*blockRecords*32;
    }
  }
  if (trace) {
    for (Word i=0;i<store.count;++i) {
      if (store.cut.isDesired(i)) mark(0,i);
      if (store.ready(i)) mark(1,i);
      if (store.cut.isPublished(i)) mark(2,i);
    }
    for (Word k=0;k<activeCount;++k) mark(4,activeNodes[k]);
  }
  const Word drawStart=ticks();
  store.cut.draw(view,[&](Word id){
    const int i=store.find(id);
    if (i<0 || !store.ready(id)) { fail(24); return; }
    Slot& s=store.slots[i]; s.bag.info=info;
    s.lastDraw=epoch; s.drew=true;
    mark(3,id);
    if (!s.first) { s.first=epoch+1; current.firstDraw=id+1; event(5,id,s.generation,s.birth); }
    const auto& n=store.nodes[id];
    current.drawHash=bumped(current.drawHash,id);
    current.records+=n.records; ++current.bags;
    const float error=n.error*view.focalPx/std::max(.1f,std::sqrt(qdvd::distanceSquared(view.eye,n.traversal)));
    current.maxErrorMilliPx=std::max(current.maxErrorMilliPx,Word(std::min(4.e9f,error*1000)));
    if (!store.cut.isDesired(id)) ++current.fallback;
    emit(&s.bag); ++qdvd_mailbox.submits;
  });
  current.submit=ticks()-drawStart;
  terrain_stage2::row.bags=current.bags; terrain_stage2::row.records=current.records;
  terrain_stage2::row.submit=current.submit; terrain_stage2::row.cull=current.select;
}
}  // namespace qdvd_game
