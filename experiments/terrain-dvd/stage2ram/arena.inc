extern "C" void qcache_sample_arena(unsigned* out) {
  using namespace qdvd_game;
  for(unsigned i=0;i<maxSlots;++i) {
    const auto& s=store.slots[i];
    if(s.state==State::Empty) continue;
    const unsigned bytes=s.blocks*blockRecords*32;
    ++out[8]; out[10]+=s.held ? bytes : 0;
    const bool isPublished=store.find(s.id)==int(i) && store.cut.isPublished(s.id);
    // Disjoint roles. The permanent root stays pinned after leaving the cut.
    const bool young=s.drew && epoch-s.lastDraw<2;
    const unsigned bucket=isPublished ? 0 : s.id==0 ? 1 : s.held ? 2 : young ? 4 : 3;
    out[bucket]+=bytes;
    if(s.state==State::Queued || s.state==State::Expanding) out[11]+=bytes;
    const auto p=qregular::pattern(16,s.mask,stripMode);
    out[14]+=bytes-p.records*32;
    out[15]+=p.records;
  }
  for(int j=0;j<store.spanCount;++j) {
    const unsigned bytes=store.spans[j].count*blockRecords*32;
    out[5]=std::max(out[5],bytes); out[6]+=bytes;
  }
  out[7]=store.spanCount; out[9]=store.upper;
  out[12]=observerEvictions; out[13]=observerRefusals;
}
