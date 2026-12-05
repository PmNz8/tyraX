// Compile against the measured materialized overlay. The store is a bounded test double.
// The cut, topology and transaction (including their final lease checks) are production code.
#include <algorithm>
#include <cassert>
#include <cstdio>
#include "topology.hpp"

namespace qdvd_game {
using Word=unsigned;
constexpr Word maxNodes=21;
inline regular_dvd::Topology layout;
inline bool stripMode=true;
bool admissibleMerge(unsigned){return true;}
bool eligibleSplit(unsigned){return true;}
unsigned effectiveMask(unsigned id){return layout.masks[id];}
enum class State {Loading,Ready,Failed};
struct Pages {enum Result{Miss,Hit};};
struct Slot {
  unsigned id=0,mask=0,generation=0,birth=0,first=0;
  bool held=false;
  State state=State::Loading;
};
struct FakeStore {
  qdvd::Node nodes[maxNodes]{};
  Slot slots[32];
  qdvd::Cut<maxNodes> cut;
  int reservations=0,refuse=-1,delay=-1;
  int reserve(Word id,Word mask){
    if(reservations==refuse)return -1;
    auto& slot=slots[reservations];
    slot={id,mask,Word(reservations+1),1,0,true};
    return reservations++;
  }
  Pages::Result advance(int i,Word,Word,int,bool){
    if(i==delay)return Pages::Miss;
    slots[i].state=State::Ready;return Pages::Hit;
  }
  void activate(int){}
  void deactivate(Word){}
} inline store;
inline qdvd::Limits limits;
inline Word epoch=1,pressure=0,diagnosticError=0;
inline int shade=0,residentCount=0;
inline bool failed[maxNodes]{};
inline struct Counters {Word cancels=0,denied=0,blockedRam=0,node=0,generation=0,requestFrame=0,splits=0,merges=0,cutHash=0;} current;
inline struct {Word publications=0;} qdvd_mailbox;
inline Word ticks(){return 1;}
inline void fail(unsigned code){diagnosticError=code;}
inline void event(int,Word,Word,Word,Word){}
#include "transaction.inc"

static void reset(){
  job={};layout={};store={};current={};qdvd_mailbox={};diagnosticError=0;
  assert(store.cut.reset(store.nodes,maxNodes));
}
static void assertRoot(){
  assert(store.cut.revision()==1 && store.cut.isPublished(0) && !store.cut.isPublished(1));
  assert(qdvd_mailbox.publications==0 && std::all_of(layout.owners.begin(),layout.owners.end(),[](Word n){return n==0;}));
}
static void run(){
  qdvd::View view{};
  for(int fault=0;fault<4;++fault){
    reset();
    auto change=store.cut.offer(qdvd::Kind::Split,0);
    if(fault==0){store.refuse=2;}
    else{store.delay=2;}
    assert(!prepare(change,view,true));
    assertRoot();
    if(fault==0){
      assert(!job.active && current.blockedRam==1 && !store.slots[0].held && !store.slots[1].held);
      continue;
    }
    assert(job.active);
    store.delay=-1;
    if(fault==1)++store.slots[2].generation;
    if(fault==2)store.slots[2].mask^=1;
    if(fault!=3){
      assert(!prepare(change,view,true) && diagnosticError==22);
      assertRoot();
      continue;
    }
    assert(prepare(change,view,true) && !job.active && store.cut.revision()==2);
    assert(store.cut.isSplit(0) && qdvd_mailbox.publications==1);
    assert(!store.cut.publish(change,[](Word){return true;}));
    for(unsigned i=1;i<=4;++i)assert(store.cut.isPublished(i));
    assert(!store.cut.isPublished(0));
  }
  reset();auto stale=store.cut.offer(qdvd::Kind::Split,0);
  store.cut.plan(view,limits,2);
  assert(!store.cut.publish(stale,[](Word){return true;}));
  assertRoot();
}
}
int main(){
  qdvd_game::run();
  std::puts("PASS: delayed group, partial slot refusal, stale generation and mask, obsolete revision and epoch; previous cut retained on rejection.");
}
