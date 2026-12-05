inline bool readCatalog() {
  struct FileHeader { char magic[4]; Word version,size,stride,count,depth,page,bytes; } h{};
  FILE* f=std::fopen("cdrom0:\\QINDEX.BIN;1","rb");
  if(!f)return false;
  const bool header=std::fread(&h,1,sizeof(h),f)==sizeof(h) && !std::memcmp(h.magic,"QDV2",4) &&
    h.version==2 && h.size==32 && h.stride==80 && h.count==1365 && h.depth==5 &&
    h.page==65536 && h.bytes==store.disc.length;
  if(header)catalog.reset(new(std::nothrow) qdvd::Node[h.count]);
  const bool read=header && catalog && std::fread(catalog.get(),80,h.count,f)==h.count && std::fgetc(f)==EOF;
  std::fclose(f);if(!read)return false;
  // Validate physical extents independently of the BFS ordering of logical IDs.
  bool seen[1365]{};
  for(Word i=0;i<h.count;++i){
    auto& n=catalog[i];const auto b=regular_dvd::tile(i,32);
    if(n.id!=i || n.version!=2 || n.records!=1536 || n.expanded!=49152 ||
       n.bytes!=17*17*4 || n.offset%1168 || n.offset/1168>=1365 || seen[n.offset/1168] ||
       n.offset>h.bytes || n.bytes>h.bytes-n.offset || !std::isfinite(n.error) || n.error<0 ||
       n.draw[0]!=-512.f+32*b.x || n.draw[2]!=-512.f+32*b.z ||
       n.draw[3]!=n.draw[0]+32*b.size || n.draw[5]!=n.draw[2]+32*b.size)return false;
    seen[n.offset/1168]=true;
    for(Word k=0;k<3;++k){
      if(!(std::isfinite(n.traversal[k]) && std::isfinite(n.traversal[k+3]) &&
           n.traversal[k]<=n.draw[k] && n.draw[k]<=n.draw[k+3] && n.draw[k+3]<=n.traversal[k+3]))return false;
      if(i && (catalog[(i-1)/4].traversal[k]>n.traversal[k] || catalog[(i-1)/4].traversal[k+3]<n.traversal[k+3]))return false;
    }
  }
  constexpr Word end=(1365-1)*1168+1156;
  if(h.bytes!=(end+2047)/2048*2048)return false;
  qdvd_mailbox.nodes=h.count;qdvd_mailbox.inputBytes=h.bytes;
  return store.setup(catalog.get(),h.count);
}
inline bool initialSplit(Word n) {
  qdvd::View v{};
  const auto change=store.cut.offer(qdvd::Kind::Split,n);
  const Word before=ticks();
  while(!prepare(change,v,true)){
    if(qdvd_mailbox.state || !job.active || ticks()-before>8u*294912000u)return false;
  }
  return true;
}
inline void startup() {
  static bool attempted=false;if(attempted)return;attempted=true;
  const Word before=ticks();int tris=15000,milliPx=2000,strip=DEFAULT_STRIP;
  frontierDepth=DEFAULT_FRONTIER;stabilize=DEFAULT_STABILIZE;
  if(FILE* f=std::fopen("cdrom0:\\QTEST.CFG;1","r")){
    int longFlag=0;
    int ok=std::fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d",
      &profile,&tris,&milliPx,&residentCount,&disableCull,&faultDelay,&faultRate,&diagnostics,
      &longFlag,&pacedSpeed,&store.injectBadCrc,&strip,&stabilize,&frontierDepth,&fixedCut);
    std::fclose(f);longRun=longFlag==1;
    if(ok<7 || (profile!=9 && (profile<0 || profile>4)) || tris<1000 || tris>30000 ||
       milliPx<=0 || milliPx>16000 || residentCount<0 || residentCount>64 ||
       faultDelay<0 || faultRate<0 || strip<0 || strip>1 || frontierDepth<0 ||
       frontierDepth>2 || fixedCut<0 || fixedCut>37){fail(10);return;}
  }
  if(profile==9){qdvd_mailbox.stage=9;return;}
  stripMode=strip!=0;
  bool useStrip=stripMode;
  Word maxRecords=0,maxPackages=0,maxRatio=0;
  for(Word m=0;m<16;++m){
    auto p=qregular::pattern(16,m,useStrip);
    maxRecords=std::max(maxRecords,Word(p.records));maxPackages=std::max(maxPackages,Word(p.packages));
    maxRatio=std::max(maxRatio,(Word(p.records)*1024+p.triangles-1)/p.triangles);
  }
  limits.maxTriangles=tris;limits.maxRecords=(tris*maxRatio+1023)/1024;
  limits.maxBags=maxSlots;limits.recordsPerPackage=stripMode?75:111;
  limits.maxPackages=(limits.maxRecords+limits.recordsPerPackage-1)/limits.recordsPerPackage+maxSlots;
  limits.errorPx=milliPx/1000.f;
  if(!store.disc.open()){fail(11);return;}
  if(!readCatalog()){fail(12);return;}
  qdvd_mailbox.streamCapacity=totalRecords*32;qdvd_mailbox.slotCount=maxSlots;
  for(unsigned id=0;id<unsigned(std::max(1,residentCount));++id){
    const int i=store.reserve(id,0);if(i<0){fail(13);return;}
    auto& s=store.slots[i];const Word since=ticks();
    while(s.state!=State::Ready){store.advance(i,id,s.generation,shade,true);
      if(s.state==State::Failed || ticks()-since>8u*294912000u){fail(14);return;}}
    s.held=false;if(id==0)store.activate(i);
  }
  frontierFirst=frontierDepth==0?0:frontierDepth==1?1:5;
  Word wanted=fixedCut>=18 ? fixedCut-18 : fixedCut>=2 ? 1 : frontierFirst;
  for(Word n=0;n<wanted;++n)if(!initialSplit(n)){fail(15);return;}
  if(fixedCut>=2 && fixedCut<18)for(Word i=1;i<=4;++i)
    if(((fixedCut-2)&(1u<<(i-1))) && !initialSplit(i)){fail(15);return;}
  store.disc.delay=faultDelay;store.disc.injectEvery=faultRate;
  started=true;qdvd_mailbox.stage=5;qdvd_mailbox.bootReady=std::max(1,residentCount);
  qdvd_mailbox.bootTicks=ticks()-before;
}

