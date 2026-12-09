// Included inside heightflight::selection in place of the sorted edge passes.
// A partial parent quadrant occupies whole LOD0 patches. Write its actual
// geometric level, not the log2 of its footprint. Zero padding is never coarser.
constexpr int Pitch=grid(0)+2;
struct Lattice {
  std::uint8_t cells[Pitch*Pitch]{};
  const std::uint8_t* at(int x,int z) const {return &cells[(z+1)*Pitch+x+1];}
  void fill(const Leaf& a) {
    auto row=&cells[(a.z+1)*Pitch+a.x+1];
    for(int z=0;z<a.size;++z,row+=Pitch)
      std::fill_n(row,a.size,static_cast<std::uint8_t>(a.level));
  }
  int incident(int x,int z) const {
    auto p=at(x,z);
    return std::max(std::max(p[0],p[-1]),std::max(p[-Pitch],p[-Pitch-1]));
  }
};
// Single EE selector. No overlapping calls. Charge this scratch in BSS.
inline Lattice contacts;
inline void stitch(Plan& plan) {
  plan.coarseCorners.clear();
  for(const Leaf& fine:plan.leaves){
    if(fine.level==RootLevel)continue;
    for(int k=0;k<4;++k){
      const int px=fine.x+(k&1)*fine.size, pz=fine.z+(k>>1)*fine.size;
      if(contacts.incident(px,pz)<=fine.level)continue;
      // Preserve the frozen rule for partial leaves and fully refined parents.
      const int step=stride(fine.level);
      for(int j=0;j<4;++j){
        const int x=px/step-(j&1), z=pz/step-(j>>1);
        if(x<0 || z<0 || x>=grid(fine.level) || z>=grid(fine.level))continue;
        const auto key=nodeKey(fine.level,x,z);
        if((x==fine.x/step && z==fine.z/step) || plan.masks.count(key))
          plan.coarseCorners[key]|=static_cast<std::uint8_t>(1u<<j);
      }
    }
  }
}

inline bool balance(Plan& plan,int roots,int levels,Audit* audit=nullptr,
                    Options::TickFunction tick=nullptr) {
  static_assert(grid(RootLevel)==1);
  plan.balanceIdentity=false;
  bool changed=false;
  for(int round=0;;++round){
    const auto start=tick?tick():0;
    plan.leaves.clear();
    if(roots && plan.masks.count(nodeKey(RootLevel,0,0)))
      collectLeaves(plan,RootLevel,0,0,plan.leaves);
    for(const Leaf& a:plan.leaves)contacts.fill(a);
    plan.targets.clear();
    if(round<LevelCount)for(const Leaf& f:plan.leaves){
      // A neighbour two or more levels coarser has at least twice the
      // side length even as a partial parent. Dyadic alignment implies
      // it covers the entire touching side. One cell per side suffices.
      auto p=contacts.at(f.x,f.z);
      for(int level:{p[-1],p[f.size],p[-Pitch],p[f.size*Pitch]}){
        if(level<=f.level+1)continue;
        const int l=level-1;
        plan.targets.push_back({l,f.x>>l,f.z>>l});
      }
    }
    if(audit){
      ++audit->balanceRounds;
      audit->balanceLeaves+=plan.leaves.size();
      audit->balanceEdges+=4*plan.leaves.size();
      audit->balanceTargets+=plan.targets.size();
      if(tick)audit->phaseTicks[Audit::BalanceNeighbors]+=tick()-start;
    }
    if(plan.targets.empty())break;
    std::sort(plan.targets.begin(),plan.targets.end(),[](auto a,auto b){
      if(a.level!=b.level)return a.level>b.level;
      return a.z!=b.z ? a.z<b.z : a.x<b.x;
    });
    for(const auto& t:plan.targets){
      auto k=nodeKey(t.level,t.x,t.z);
      auto found=plan.masks.find(k);
      if(found!=plan.masks.end() && !found->second)continue;
      changed=true;
      clearDescendants(plan,t.level,t.x,t.z);
      plan.masks[k]=0;
    }
  }
  const auto start=tick?tick():0;
  stitch(plan);
  if(audit && tick)audit->phaseTicks[Audit::CornerNeighbors]+=tick()-start;
  recountPublished(plan,roots,levels);
  return changed;
}
