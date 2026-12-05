#include "qcut.hpp"
#include <array>
#include <cassert>
#include <cstdio>

namespace {
using namespace qdvd;
using Tree=Cut<21>;

std::array<Node,21> terrain() {
  std::array<Node,21> tree{};
  float root[6]={0,0,0,4,1,4};
  for (uint32_t i=0;i<tree.size();++i) {
    Node& n=tree[i];
    n.id=i; n.version=1;
    n.error=i==0 ? 20.0f : i<5 ? 2.0f : 0.0f;
    n.records=3*(i==0 ? 8 : i<5 ? 4 : 2);
    auto b=i==0 ? root : tree[(i-1)/4].traversal;
    for (unsigned j=0;j<6;++j) n.draw[j]=b[j];
    if (i) {
      unsigned quadrant=(i-1)%4;
      n.draw[(quadrant&1) ? 0 : 3]=(b[0]+b[3])*0.5f;
      n.draw[(quadrant&2) ? 2 : 5]=(b[2]+b[5])*0.5f;
    }
    for (unsigned j=0;j<6;++j) n.traversal[j]=n.draw[j];
  }
  return tree;
}

void checkCoverage(const Tree& cut) {
  // Every finest region has exactly one published ancestor (itself is allowed).
  for (uint32_t i=5;i<21;++i)
    assert(unsigned(cut.isPublished(i))+unsigned(cut.isPublished((i-1)/4))+
           unsigned(cut.isPublished(0))==1);
}

bool ready(uint32_t) { return true; }

void selection() {
  auto nodes=terrain();
  Tree cut;
  assert(!cut.reset(nodes.data(),6));
  assert(cut.reset(nodes.data(),nodes.size()));
  View v;
  v.eye[1]=0.5f;
  Limits limits;
  limits.maxTriangles=17;
  limits.maxRecords=51;
  Change split=cut.plan(v,limits,0);
  assert(split.kind==Kind::Split && split.parent==0 && cut.stats.desiredVisible.bags==16);
  assert(cut.stats.visible.triangles==8 && cut.stats.wholeCut.bags==1);
  assert(!cut.publish(split,[](uint32_t id){ return id!=3; }));
  checkCoverage(cut);
  assert(cut.publish(split,ready) && !cut.publish(split,ready));
  checkCoverage(cut);
  Change none=cut.plan(v,limits,1);
  assert(none.kind==Kind::None && cut.stats.deniedByBudget==4);
  // A single visible quadrant now has room for a split.
  v.window=true; v.xz[0]=0.1f; v.xz[1]=0.1f; v.xz[2]=1.9f; v.xz[3]=1.9f;
  split=cut.plan(v,limits,2);
  assert(split.kind==Kind::Split && split.parent==1);
  // A delayed retired buffer must not trigger the collapse of root, the
  // only parent that could otherwise free space for this particular split.
  assert(cut.plan(v,limits,2,true).kind==Kind::None);
  Change fresh=cut.plan(v,limits,3);
  assert(!cut.publish(split,ready));
  assert(cut.publish(fresh,ready));
  checkCoverage(cut);
  unsigned visible=0;
  cut.draw(v,[&](uint32_t id){ assert(id>=5 && id<=8); ++visible; });
  assert(visible==4);
  v.window=false;
  // After the turn the already-published work is above its cap. Recovery
  // preserves coverage until the intermediate parent actually becomes ready.
  Change merge=cut.plan(v,limits,4);
  assert(cut.stats.overBudget && cut.stats.visible.triangles==20);
  assert(merge.kind==Kind::Merge && merge.parent==1);
  assert(!cut.publish(merge,[](uint32_t){return false;}));
  checkCoverage(cut);
  assert(cut.publish(merge,ready));
  cut.plan(v,limits,5);
  assert(!cut.stats.overBudget && cut.stats.visible.triangles==16);
  // A vertical change alone lowers SSE; orthographic X/Z distance would miss this.
  v.eye[1]=1000000.0f;
  merge=cut.plan(v,limits,6);
  assert(merge.kind==Kind::Merge && merge.parent==0);
  assert(cut.publish(merge,ready));
  checkCoverage(cut);
  // Entire map outside a frustum plane; all six planes and yaw-only changes are supported.
  v.planeMask=1; v.planes[0][0]=1; v.planes[0][3]=-5;
  visible=0; cut.draw(v,[&](uint32_t){ ++visible; });
  assert(visible==0);
  cut.plan(v,limits,7);
  assert(cut.stats.desiredVisited==1 && cut.stats.visible.bags==0);
  v.planes[0][0]=-1; v.planes[0][3]=4; // on-plane retained
  cut.draw(v,[&](uint32_t){ ++visible; });
  assert(visible==1);
  v.planeMask=0; v.window=false; v.eye[1]=0.5f; v.eye[0]=4.2f; v.eye[2]=0.1f; v.radius=0.2f;
  visible=0; cut.draw(v,[&](uint32_t){++visible;});
  assert(visible==1);
  v.eye[0]=5; cut.plan(v,limits,8);
  assert(cut.stats.visible.bags==0);
  v.radius=0; limits.maxTriangles=1;
  assert(cut.plan(v,limits,9).kind==Kind::None && cut.stats.overBudget);
  assert(cut.isPublished(0));
}

void hysteresisAndPrefetch() {
  auto nodes=terrain();
  nodes[0].error=1.0f;
  for (unsigned j=1;j<=4;++j) nodes[j].error=0;
  Tree cut; assert(cut.reset(nodes.data(),nodes.size()));
  View v; v.focalPx=100;
  Limits l;
  v.eye[1]=41; // 2.5 px >2.4
  Change split=cut.plan(v,l,0); assert(split.kind==Kind::Split && cut.publish(split,ready));
  v.eye[1]=56; // 1.818 px, still split
  assert(cut.plan(v,l,1).kind==Kind::None);
  v.eye[1]=66; // 1.538 px <1.6
  Change merge=cut.plan(v,l,2); assert(merge.kind==Kind::Merge && cut.publish(merge,ready));
  v.eye[1]=51; // 2.00 px, still coarse
  assert(cut.plan(v,l,3).kind==Kind::None);
  v.eye[1]=1; v.planeMask=1; v.planes[0][0]=1; v.planes[0][3]=-5;
  v.prefetchDistance=2; v.ahead[0]=2; v.ahead[1]=0.5f; v.ahead[2]=2;
  split=cut.plan(v,l,4);
  assert(cut.stats.visible.bags==0 && split.kind==Kind::Split && split.priority<0.01f);
  assert(cut.publish(split,ready));
  checkCoverage(cut);
}
}

int main() {
  selection(); hysteresisAndPrefetch();
  std::printf("PASS atomic quartet, stale plan/revision, actual visible budgets, turn overage recovery, "
              "missing parent, global coverage, Y-only SSE, OUT/EDGE/radius, hysteresis, prefetch. "
              "Cut<1365> bytes=%zu\n", sizeof(qdvd::Cut<1365>));
}
