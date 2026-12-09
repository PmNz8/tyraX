// Resident blocks already include the shared border and parent support.
// Combine them once at load time. Coarser levels 6..3 need only 85 entries.
static_assert(count==16 && selection::RootLevel==6);
inline selection::Bounds upper[85];
inline unsigned ordinal(int l,int x,int z){
  const int d=selection::RootLevel-l;
  return ((1u<<(2*d))-1)/3+(z<<d)+x;
}
inline selection::Bounds region(int l,int x,int z){
  if(l>2)return upper[ordinal(l,x,z)];
  return bounds[z>>(2-l)][x>>(2-l)];
}
inline void prepareUpper(){
  for(int l=3;l<=selection::RootLevel;++l)
    for(int z=0;z<selection::grid(l);++z)for(int x=0;x<selection::grid(l);++x){
      auto& b=upper[ordinal(l,x,z)];
      b=region(l-1,2*x,2*z);
      for(int child=1;child<4;++child){
        auto r=region(l-1,2*x+(child&1),2*z+(child>>1));
        b.low=std::min(b.low,r.low);
        b.high=std::max(b.high,r.high);
      }
    }
}
