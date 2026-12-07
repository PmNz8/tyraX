#define main historical_replay
#include "host_fixture.cpp"
#undef main
int main(int argc,char** argv){
  assert(argc==2);
  std::ifstream input(argv[1],std::ios::binary);input.seekg(32);
  std::vector<qdvd::Node> nodes(maxNodes);
  input.read(reinterpret_cast<char*>(nodes.data()),nodes.size()*sizeof(nodes[0]));
  assert(input && store.setup(nodes.data(),maxNodes));epoch=100;stripMode=true;frontierFirst=0;
  int root=store.reserve(0,0);store.slots[root].state=State::Ready;
  store.slots[root].held=false;store.activate(root);
  qdvd::View view{};store.cut.plan(view,limits,epoch);newView();
  QueryKey k{Query::Split,0,0};assert(checkQuery(k,view));
  unsigned hits=planner_counts::frame.hits;assert(checkQuery(k,view) && planner_counts::frame.hits>hits);
  const auto target=store.cut.offer(qdvd::Kind::Split,0);
  auto expected=now(target,view);assert(!expected.reason);
  const unsigned child=expected.tx.variants[0].id;
  failed[child]=1;++faultRevision;dirtyResources();assert(!checkQuery(k,view));
  failed[child]=0;++faultRevision;dirtyResources();assert(checkQuery(k,view));
  auto budget=limits.maxTriangles;limits.maxTriangles=1;assert(!checkQuery(k,view));limits.maxTriangles=budget;
  auto restored=view;restored.window=true;restored.xz[0]=restored.xz[1]=4096;restored.xz[2]=restored.xz[3]=4097;
  store.cut.plan(restored,limits,epoch);assert(checkQuery(k,restored));store.cut.plan(view,limits,epoch);
  for(unsigned j=1;j<maxSlots;++j){
    int i=store.reserve(100+j,0);assert(i>=0);auto& s=store.slots[i];
    s.held=false;s.state=State::Ready;s.drew=true;s.lastDraw=epoch;
  }
  dirtyResources();assert(!checkQuery(k,view));++epoch;assert(!checkQuery(k,view));
  ++epoch;assert(checkQuery(k,view));assert(prepare(store.cut.offer(qdvd::Kind::Split,0),view,true));
  assert(check()==4);
  const auto before=planner_counts::frame.evictions;
  for(unsigned i=1;i<=4096;++i){assert(!checkQuery({Query::Funding,i,i},view));}
  assert(planner_counts::frame.evictions>before+4000);
  std::cout<<planner_counts::frame.evictions-before<<" evictions over 4096 unrelated keys, "<<sizeof(proofCache)<<" fixed bytes. "
           <<"Live limit, view, fault, generation, topology and two-frame fence checks passed.\n";
}
