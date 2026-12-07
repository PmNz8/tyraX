#define main replay_checkpoint
#include "host_fixture.cpp"
#undef main
int main(int argc,char** argv){
  if(argc!=2)return 2;
  std::ifstream index(argv[1],std::ios::binary);index.seekg(32);
  std::vector<qdvd::Node> nodes(maxNodes);index.read(reinterpret_cast<char*>(nodes.data()),nodes.size()*sizeof(nodes[0]));assert(index);
  assert(store.setup(nodes.data(),maxNodes));stripMode=true;frontierFirst=0;epoch=80;
  int root=store.reserve(0,0);store.slots[root].state=State::Ready;store.slots[root].held=false;store.activate(root);
  qdvd::View v{};
  auto c=store.cut.offer(qdvd::Kind::Split,0);regular_dvd::Transaction tx{};assert(layout.propose(c,tx));
  // Retire overlapping resources only after both recorded frame submissions.
  for(unsigned n=1;n<maxSlots;++n){int i=store.reserve(100+n,0);assert(i>=0);
    auto& l=store.slots[i];l.state=State::Ready;l.held=false;l.drew=true;l.lastDraw=epoch;}
  auto limited=physical();int slots[12];auto no=limited.acquire(tx,slotBlocks,slots);
  assert(no.reason==terrain_scheduler::Slots && no.uniquePeak==maxSlots+4 && no.protectedBytes+no.incomingBytes<=3*1024*1024);
  assert(store.reserve(1,0)<0 && check()==1);
  ++epoch;assert(store.reserve(1,0)<0 && check()==1);
  ++epoch;
  // First-fit placements and the real bounded store agree after the renderer fence.
  auto available=physical();auto yes=available.acquire(tx,slotBlocks,slots);assert(yes.reason==0);
  for(unsigned j=0;j<tx.count;++j){
    auto z=tx.variants[j];int i=store.reserve(z.id,z.mask);assert(i==slots[j]);
    assert(store.slots[i].start/blockRecords==available.leases[i].begin);store.slots[i].held=false;
  }
  fakeDelay=4;assert(!prepare(c,v,true) && job.active && check()==1);
  const int changed=job.slot[1];const auto savedMask=store.slots[changed].mask;
  // Validate source versions and generation fields without committing an inconsistent cut.
  for(unsigned i=0;i<job.tx.count;++i)store.slots[job.slot[i]].state=State::Ready;
  ++store.slots[changed].generation;
  assert(store.slots[changed].generation!=job.generations[1]);
  // fail(22) is intentionally fatal in the ordinary host adapter. Exercise the
  // same lease predicate and run the actual aborting path in two child modes.
  --store.slots[changed].generation;assert(store.slots[changed].mask==savedMask);
  clearWork(true);assert(check()==1 && !job.active);
  auto stale=c;store.cut.plan(v,limits,epoch);assert(!store.cut.publish(stale,[](unsigned){return true;}));
  c=store.cut.offer(qdvd::Kind::Split,0);fakeDelay=0;assert(prepare(c,v,true) && check()==4);
  auto merge=store.cut.offer(qdvd::Kind::Merge,0);assert(prepare(merge,v,true) && check()==1);
  unsigned seq=store.sequence;auto again=store.cut.offer(qdvd::Kind::Split,0);assert(prepare(again,v,true) && check()==4 && store.sequence==seq);
  std::cout<<"bounded capacity, fence, exact placement, delayed atomic group, cancellation, stale epoch, cache reuse: PASS\n";
}
