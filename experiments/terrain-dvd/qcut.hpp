#pragma once

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>

namespace qdvd {

using std::uint32_t;

struct Node {
  float draw[6], traversal[6], error;
  uint32_t id, offset, bytes, records, expanded, crc, version;
};
static_assert(sizeof(Node) == 80, "QDV1 node layout");

struct View {
  float eye[3]{};
  float planes[6][4]{};  // inward-facing planes, n.p + d >= 0
  unsigned planeMask = 0;
  float focalPx = 388.0f;
  float radius = 0;      // XZ metres, <=0 unlimited
  bool window = false;
  float xz[4]{};         // optional closed [xMin,zMin,xMax,zMax] rectangle
  float ahead[3]{};      // predicted eye, absolute world metres
  float prefetchDistance = 0;  // independent sphere around predicted eye
};

inline float axisDistance(float p, float lo, float hi) {
  return p < lo ? lo-p : p > hi ? p-hi : 0;
}

inline float distanceSquared(const float* p, const float* b) {
  const float x = axisDistance(p[0], b[0], b[3]);
  const float y = axisDistance(p[1], b[1], b[4]);
  const float z = axisDistance(p[2], b[2], b[5]);
  return x*x + y*y + z*z;
}

// Carry only the planes still intersecting this conservative subtree.
inline int classify(const View& v, const float* b, unsigned mask) {
  if (v.window && (b[3] < v.xz[0] || b[5] < v.xz[1] ||
                   b[0] > v.xz[2] || b[2] > v.xz[3])) return -1;
  if (v.radius > 0) {
    const float x = axisDistance(v.eye[0], b[0], b[3]);
    const float z = axisDistance(v.eye[2], b[2], b[5]);
    if (x*x + z*z > v.radius*v.radius) return -1;
  }
  for (unsigned i=0; i!=6; ++i) {
    const unsigned bit = 1u << i;
    if (!(mask & bit)) continue;
    const float* p = v.planes[i];
    float hi = p[3], lo = p[3];
    for (unsigned a=0; a!=3; ++a) {
      hi += p[a]*b[a+(p[a]>=0 ? 3 : 0)];
      lo += p[a]*b[a+(p[a]>=0 ? 0 : 3)];
    }
    if (hi < 0) return -1;
    if (lo >= 0) mask &= ~bit;
  }
  return static_cast<int>(mask);
}

struct Cost {
  uint32_t triangles=0, records=0, bags=0, packages=0;
  Cost operator+(const Cost& b) const {
    return {triangles+b.triangles,records+b.records,bags+b.bags,packages+b.packages};
  }
  Cost operator-(const Cost& b) const {
    return {triangles-b.triangles,records-b.records,bags-b.bags,packages-b.packages};
  }
};

struct Limits {
  uint32_t maxTriangles=10000, maxRecords=30000, maxBags=128, maxPackages=512;
  uint32_t recordsPerPackage=111;
  uint32_t maxStreamBytes=3u*1024u*1024u, allocationRecords=32;
  float errorPx=2.0f, splitScale=1.2f, mergeScale=0.8f;
  bool fits(const Cost& c) const {
    return c.triangles<=maxTriangles && c.records<=maxRecords &&
           c.bags<=maxBags && c.packages<=maxPackages;
  }
};

enum class Kind { None, Split, Merge };
struct Change {
  Kind kind=Kind::None;
  uint32_t parent=0, oldNodes[4]{}, newNodes[4]{}, oldCount=0, newCount=0;
  uint32_t revision=0, epoch=0;
  float priority=0;
};

struct Statistics {
  Cost visible{}, wholeCut{}, desiredVisible{};
  uint32_t visited=0, desiredVisited=0, desiredVisibleBags=0, deniedByBudget=0;
  uint32_t publishedStreamBytes=0, deniedByMemory=0;
  bool overBudget=false;
};

template <std::size_t MaxNodes>
class Cut {
 public:
  bool reset(const Node* nodes, uint32_t count) {
    if (!nodes || !count || count > MaxNodes) return false;
    uint32_t level=1, total=1;
    while (total<count && level<=count/4) { level*=4; total+=level; }
    if (total!=count) return false;
    nodes_=nodes; count_=count; revision_=1; epoch_=0; lastOffer_={};
    maxParentRecords_=0;
    for (uint32_t n=0;n<(count-1)/4;++n)
      if (nodes[n].records>maxParentRecords_) maxParentRecords_=nodes[n].records;
    for (uint32_t i=0; i<count; ++i) {
      state_[i]=Inactive; splitQuality_[i]=false; desiredStamp_[i]=0; qualityEpoch_[i]=0;
      demandFrame_[i]=0; lastDemandEpoch_[i]=0;
    }
    state_[0]=Leaf;
    return true;
  }

  bool isPublished(uint32_t id) const { return id<count_ && state_[id]==Leaf; }
  bool isSplit(uint32_t id) const { return id<count_ && state_[id]==Branch; }
  bool isDesired(uint32_t id) const { return epoch_ && id<count_ && desiredStamp_[id]==epoch_; }
  uint32_t revision() const { return revision_; }
  Statistics stats{};

  Change plan(const View& view, const Limits& limits, uint32_t frame, bool memoryPressure=false) {
    stats={};
    if (!nodes_ || !limits.recordsPerPackage || !limits.allocationRecords || !(limits.errorPx>0)) return {};
    if (++epoch_==0) { // keep stamps unambiguous over wraparound
      for (uint32_t i=0; i<count_; ++i) { desiredStamp_[i]=0; qualityEpoch_[i]=0; lastDemandEpoch_[i]=0; }
      epoch_=1;
    }
    evaluateDesired(0,view,limits,view.planeMask);
    tally(0,view,limits,static_cast<int>(view.planeMask));
    if (state_[0]==Branch) stats.publishedStreamBytes+=storage(nodes_[0].records,limits);
    stats.overBudget=!limits.fits(stats.visible);
    Options candidates{};
    inspect(0,view,limits,frame,static_cast<int>(view.planeMask),candidates);
    if (stats.overBudget) {
      if (candidates.pressure.kind!=Kind::None) return candidates.pressure;
      if (candidates.merge.kind!=Kind::None) return candidates.merge;
      return {};
    }
    if (memoryPressure) {
      if (candidates.merge.kind!=Kind::None) return candidates.merge;
      // Retired streams can outlive publication. Avoid collapsing the ancestry
      // of a high-priority split while its freed space is still behind a fence.
      bool ancestor=lastOffer_.kind==Kind::Split && lastOffer_.parent>0 &&
                    (lastOffer_.parent-1)/4==candidates.pressure.parent;
      const auto& trade=ancestor ? candidates.secondPressure : candidates.pressure;
      float need=ancestor ? candidates.secondError : candidates.pressureError;
      if (trade.kind!=Kind::None && need<lastOffer_.priority*0.75f) return trade;
      return {};
    }
    if (candidates.split.kind!=Kind::None) { lastOffer_=candidates.split; return lastOffer_; }
    if (candidates.merge.kind!=Kind::None) return candidates.merge;
    if (candidates.blockedPriority>0) {
      Change trade{};
      fundedMerge(0,view,limits,static_cast<int>(view.planeMask),candidates,trade);
      if (trade.kind!=Kind::None) return trade;
    }
    return {};
  }

  // The reader must acquire every new slot/lease before publish. Nothing mutates on failure.
  template <class Ready>
  bool publish(const Change& c, Ready ready) {
    if (c.kind==Kind::None || c.epoch!=epoch_ || c.revision!=revision_ ||
        c.parent>=count_ || !hasChildren(c.parent)) return false;
    const bool split=c.kind==Kind::Split;
    const Change expected=change(c.kind,c.parent,c.priority);
    if (c.newCount!=expected.newCount || c.oldCount!=expected.oldCount) return false;
    for (uint32_t i=0;i<c.oldCount;++i)
      if (c.oldNodes[i]!=expected.oldNodes[i] || !isPublished(c.oldNodes[i])) return false;
    for (uint32_t i=0;i<c.newCount;++i)
      if (c.newNodes[i]!=expected.newNodes[i] || !ready(c.newNodes[i])) return false;
    state_[c.parent]=split ? Branch : Leaf;
    for (uint32_t j=0;j<4;++j) state_[4*c.parent+1+j]=split ? Leaf : Inactive;
    ++revision_;
    return true;
  }

  template <class Emit>
  void draw(const View& view, Emit emit) const {
    if (nodes_) drawNode(0,view,view.planeMask,emit);
  }

 private:
  enum State : unsigned char { Inactive,Leaf,Branch };
  const Node* nodes_=nullptr;
  uint32_t count_=0, revision_=0, epoch_=0, maxParentRecords_=0;
  Change lastOffer_{};
  State state_[MaxNodes]{};
  bool splitQuality_[MaxNodes]{};
  uint32_t desiredStamp_[MaxNodes]{}, qualityEpoch_[MaxNodes]{};
  uint32_t demandFrame_[MaxNodes]{}, lastDemandEpoch_[MaxNodes]{};

  struct Options {
    Change split{}, merge{}, pressure{}, secondPressure{};
    float blockedPriority=0, pressureError=std::numeric_limits<float>::max(), secondError=std::numeric_limits<float>::max();
    uint32_t blockedNode=0, blockedStreamBytes=0;
    Cost blockedVisible{};
  };
  static uint32_t storage(uint32_t records,const Limits& l) {
    return ((records+l.allocationRecords-1)/l.allocationRecords)*l.allocationRecords*32;
  }
  bool hasChildren(uint32_t n) const { return n<(count_-1)/4; }
  Cost cost(uint32_t i,const Limits& l) const {
    uint32_t n=nodes_[i].records;
    return {n/3,n,1,1+(n-1)/l.recordsPerPackage};
  }
  int childMask(uint32_t i,const View& v,int mask) const {
    return mask<0 ? -1 : classify(v,nodes_[i].traversal,static_cast<unsigned>(mask));
  }
  bool visibleDraw(uint32_t i,const View& v,int mask) const {
    return mask>=0 && classify(v,nodes_[i].draw,static_cast<unsigned>(mask))>=0;
  }
  float error(uint32_t n,const View& v,const float* pos) const {
    const float d2=distanceSquared(pos,nodes_[n].traversal);
    return nodes_[n].error*v.focalPx / std::sqrt(d2>0.01f ? d2 : 0.01f);
  }
  bool inPrefetch(uint32_t n,const View& v) const {
    return v.prefetchDistance>0 &&
           distanceSquared(v.ahead,nodes_[n].traversal)<=v.prefetchDistance*v.prefetchDistance;
  }
  void evaluateDesired(uint32_t n,const View& v,const Limits& l,int parentMask) {
    ++stats.desiredVisited;
    const int mask=childMask(n,v,parentMask);
    bool seen=mask>=0;
    if (!seen && !inPrefetch(n,v)) return;
    qualityEpoch_[n]=epoch_;
    const float px=error(n,v,seen ? v.eye : v.ahead);
    splitQuality_[n]=hasChildren(n) &&
                     px>l.errorPx*(splitQuality_[n] ? l.mergeScale : l.splitScale);
    if (splitQuality_[n]) {
      for (uint32_t i=4*n+1;i<=4*n+4;++i) evaluateDesired(i,v,l,mask);
    } else {
      desiredStamp_[n]=epoch_;
      if (visibleDraw(n,v,mask)) { ++stats.desiredVisibleBags; stats.desiredVisible=stats.desiredVisible+cost(n,l); }
    }
  }
  void tally(uint32_t n,const View& v,const Limits& l,int parentMask) {
    const int mask=childMask(n,v,parentMask);
    if (state_[n]==Leaf) {
      const Cost c=cost(n,l);
      stats.wholeCut=stats.wholeCut+c;
      stats.publishedStreamBytes+=storage(nodes_[n].records,l);
      if (visibleDraw(n,v,mask)) stats.visible=stats.visible+c;
    } else {
      for (uint32_t i=4*n+1;i<=4*n+4;++i) tally(i,v,l,mask);
    }
  }
  Change change(Kind k,uint32_t n,float priority) const {
    Change c{};
    c.parent=n; c.kind=k; c.revision=revision_; c.epoch=epoch_; c.priority=priority;
    const bool split=k==Kind::Split;
    c.oldCount=split ? 1:4; c.newCount=split ? 4:1;
    (split ? c.oldNodes : c.newNodes)[0]=n;
    for (uint32_t j=0;j<4;++j) (split ? c.newNodes : c.oldNodes)[j]=4*n+1+j;
    return c;
  }
  void inspect(uint32_t n,const View& v,const Limits& l,uint32_t frame,int parentMask,Options& o) {
    ++stats.visited;
    if (!hasChildren(n)) return;
    const int mask=childMask(n,v,parentMask);
    const bool seen=mask>=0, prefetch=!seen && inPrefetch(n,v);
    const bool wanted=qualityEpoch_[n]==epoch_ && splitQuality_[n];
    const float px=(seen || prefetch) ? error(n,v,seen ? v.eye : v.ahead) : 0;
    const uint32_t first=4*n+1;
    const bool leaf=state_[n]==Leaf;
    if (!leaf) {
      bool quartet=true;
      for (uint32_t j=first;j<first+4;++j) {
        inspect(j,v,l,frame,mask,o);
        quartet=quartet && state_[j]==Leaf;
      }
      if (!quartet) return;
    }
    if (leaf && !wanted) return;
    Cost parent{}, children{};
    if (visibleDraw(n,v,mask)) parent=cost(n,l);
    uint32_t incoming=0;
    for (uint32_t j=first;j<first+4;++j) {
      incoming+=storage(nodes_[j].records,l);
      if (visibleDraw(j,v,mask)) children=children+cost(j,l);
    }
    if (leaf) {
      if (lastDemandEpoch_[n]!=epoch_-1) demandFrame_[n]=frame;
      lastDemandEpoch_[n]=epoch_;
      const uint32_t age=frame-demandFrame_[n];
      // Visible demand always outranks speculative demand. Age breaks near ties.
      float rank=px/l.errorPx * (1.0f+0.001f*static_cast<float>(age>200 ? 200 : age));
      if (prefetch) rank=0.01f*rank/(1.0f+rank);
      const bool geometryFits=l.fits(stats.visible-parent+children);
      const bool memoryFits=stats.publishedStreamBytes + incoming +
                            storage(maxParentRecords_,l)<=l.maxStreamBytes;
      if (!geometryFits || !memoryFits) {
        if (!geometryFits) ++stats.deniedByBudget;
        if (!memoryFits) ++stats.deniedByMemory;
        if (rank>o.blockedPriority) {
          o.blockedPriority=rank; o.blockedNode=n;
          o.blockedVisible=stats.visible-parent+children;
          o.blockedStreamBytes=stats.publishedStreamBytes+incoming+storage(maxParentRecords_,l);
        }
      } else if (o.split.kind==Kind::None || rank>o.split.priority) o.split=change(Kind::Split,n,rank);
      return;
    }
    const float parentNeed=px/l.errorPx;
    const Cost next=stats.visible-children+parent;
    // A merge which increases visible work must not obstruct recovery from a turn.
    bool useful=stats.overBudget ?
        (next.triangles<=stats.visible.triangles && next.records<=stats.visible.records &&
         next.packages<=stats.visible.packages && next.bags<=stats.visible.bags &&
         (next.triangles<stats.visible.triangles || next.bags<stats.visible.bags ||
          next.packages<stats.visible.packages)) : l.fits(next);
    if (!useful) return;
    if (parentNeed<o.pressureError) {
      o.secondError=o.pressureError; o.secondPressure=o.pressure;
      o.pressureError=parentNeed;
      o.pressure=change(Kind::Merge,n,1.0f/(1.0f+parentNeed));
    } else if (parentNeed<o.secondError) {
      o.secondError=parentNeed; o.secondPressure=change(Kind::Merge,n,1.0f/(1.0f+parentNeed));
    }
    if (!wanted && (o.merge.kind==Kind::None || parentNeed<1.0f/o.merge.priority-1.0f))
      o.merge=change(Kind::Merge,n,1.0f/(1.0f+parentNeed));
  }
  // A budget trade has to make the specific waiting split affordable.
  // Merely freeing some bytes lets the same lower-value children reclaim
  // their old slots on the next frame and oscillate at a fixed camera.
  void fundedMerge(uint32_t n,const View& v,const Limits& l,int parentMask,
                   const Options& o,Change& best) const {
    if (state_[n]!=Branch) return;
    const int mask=childMask(n,v,parentMask);
    uint32_t first=n*4+1;
    bool quartet=true;
    for (uint32_t j=first;j<first+4;++j) {
      if (state_[j]==Branch) { quartet=false; fundedMerge(j,v,l,mask,o,best); }
    }
    if (!quartet || (o.blockedNode-1)/4==n) return;
    const bool seen=mask>=0;
    float need=(seen || inPrefetch(n,v)) ? error(n,v,seen ? v.eye : v.ahead)/l.errorPx : 0;
    if (need>=o.blockedPriority*0.75f) return;
    float score=1.0f/(1.0f+need);
    if (best.kind!=Kind::None && score<=best.priority) return;
    Cost old{};
    uint32_t oldBytes=0;
    for (uint32_t j=first;j<first+4;++j) {
      if (visibleDraw(j,v,mask)) old=old+cost(j,l);
      oldBytes+=storage(nodes_[j].records,l);
    }
    const Cost next=visibleDraw(n,v,mask) ? cost(n,l) : Cost{};
    const uint32_t parentBytes=n ? storage(nodes_[n].records,l) : 0;
    if (!l.fits(o.blockedVisible-old+next) ||
        o.blockedStreamBytes-oldBytes+parentBytes>l.maxStreamBytes) return;
    best=change(Kind::Merge,n,score);
  }
  template <class Emit>
  void drawNode(uint32_t n,const View& v,unsigned parentMask,Emit& emit) const {
    const int mask=classify(v,nodes_[n].traversal,parentMask);
    if (mask<0) return;
    if (state_[n]==Leaf) {
      if (visibleDraw(n,v,mask)) emit(n);
    } else {
      for (uint32_t j=4*n+1;j<=4*n+4;++j) drawNode(j,v,static_cast<unsigned>(mask),emit);
    }
  }
};
}  // namespace qdvd
