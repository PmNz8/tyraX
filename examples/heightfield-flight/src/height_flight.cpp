#include "height_flight.hpp"
#include "height_flight_vu.hpp"
#include "height_morph.hpp"
#include "renderer/core/paths/path1/vif1_queue.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <unordered_map>
#include <vector>

namespace heightflight {
namespace {
using namespace Tyra;
constexpr int Side=4096, BaseSide=1025, BlockSide=256, Cells=8;
constexpr float Origin=-1024.f, YScale=840.f/65535.f;
constexpr int RootLevel = LevelCount - 1;
constexpr int QuadrantCells = Cells / 2;
constexpr unsigned AllQuadrants = 0x0f;
// Indexed by the parent being subdivided. All distances are in world metres.
constexpr std::array<float, LevelCount> SplitDistance = {0, 16, 32, 64, 128, 256, 512};
constexpr int StepsPerUnit = 4;
constexpr int MaxRangeSteps = 2 * StepsPerUnit;
using Tint = std::array<float, 3>;
constexpr Tint LodTints[] = {
  {1.f, 0.f, 0.f},     // LOD 0: red
  {1.f, 0.5f, 0.f},    // LOD 1: orange
  {1.f, 1.f, 0.f},     // LOD 2: yellow
  {0.f, 1.f, 0.f},     // LOD 3: green
  {0.f, 1.f, 1.f},     // LOD 4: cyan
  {0.f, 0.f, 1.f},     // LOD 5: blue
  {1.f, 0.f, 1.f}      // LOD 6: magenta
};
static_assert(std::size(LodTints) == LevelCount);
constexpr Tint NeutralTint = {1.f, 1.f, 1.f};
constexpr int stride(int level) { return 1 << level; }
int span(int level) { return Cells*stride(level); }
constexpr int grid(int level) { return (Side/Cells)>>level; }
u32 ticks() {
  u32 value; asm volatile("mfc0 %0, $9" : "=r"(value) : : "memory"); return value;
}
float world(int sample) { return Origin+.5f*sample; }
struct Range { u16 lo,hi; };
static_assert(sizeof(Range)==4);
struct Field {
  std::vector<u16> base;
  std::vector<u32> directory;
  std::vector<u8> payload;
  std::vector<Range> blocks;
  std::array<std::vector<Range>, LevelCount> bounds;
  u32 bytes=0;

  float sample(int x,int z) const {
    // The TIFF covers pixel areas; repeat its last sample at the outer edge.
    x=std::clamp(x,0,Side-1); z=std::clamp(z,0,Side-1);
    const int wx=x&3,wz=z&3;
    const u16* row=&base[(z>>2)*BaseSide+(x>>2)];
    // The base is exactly the original pixel at its lattice points.
    if (!(wx|wz)) return 120.f+YScale*row[0];
    const int predicted=((row[0]*(4-wx)+row[1]*wx)*(4-wz)+
      (row[BaseSide]*(4-wx)+row[BaseSide+1]*wx)*wz+8)>>4;
    const u32 offset=directory[(z>>4)*BlockSide+(x>>4)];
    const int mode=offset>>30;
    const u8* b=payload.data()+(offset&0x3fffffffU);
    const int i=(z&15)*16+(x&15);
    int val;
    if (mode==2) {
      val=b[4+i*2]|(int(b[5+i*2])<<8);
    } else {
      const int lo=static_cast<int16_t>(b[0]|(u16(b[1])<<8));
      const int hi=static_cast<int16_t>(b[2]|(u16(b[3])<<8));
      const int v=mode ? b[4+i] : ((b[4+(i>>1)]>>((i&1)?0:4))&15);
      const int add=mode ? (v*(hi-lo)+127)/255 : (v*(hi-lo)+7)/15;
      val=std::clamp(predicted+lo+add,0,65535);
    }
    return 120.f+YScale*val;
  }

  Range range(int l,int ix,int iz) const {
    if (!l) return blocks[(iz>>1)*BlockSide+(ix>>1)];
    if (l==1) return blocks[iz*BlockSide+ix];
    return bounds[l][iz*grid(l)+ix];
  }
};
bool readAll(FILE* f,void* data,size_t n) {
  u8* p=static_cast<u8*>(data);
  while (n) {
    const size_t want=std::min<size_t>(n,65536);
    const size_t got=fread(p,1,want,f);
    if (!got) return false;
    n-=got; p+=got;
  }
  return true;
}
bool loadField(Field& f) {
  using File=std::unique_ptr<FILE,decltype(&fclose)>;
  File map(fopen(FileUtils::fromCwd("heightflight/field.bin").c_str(),"rb"),&fclose);
  File box(fopen(FileUtils::fromCwd("heightflight/bounds.bin").c_str(),"rb"),&fclose);
  if (!map || !box) return false;
  struct Header { char magic[4]; u32 w,h; u16 blk,step; float y,scale; } header;
  static_assert(sizeof(Header)==24);
  if (!readAll(map.get(),&header,sizeof(header)) || memcmp(header.magic,"HMAP",4) ||
      header.w!=Side || header.h!=Side || header.blk!=16 || header.step!=4 ||
      header.y!=120.f || fabsf(header.scale-YScale)>1.e-7f) return false;
  f.base.resize(BaseSide*BaseSide); f.directory.resize(BlockSide*BlockSide); f.blocks.resize(BlockSide*BlockSide);
  u16 padding;
  if (!readAll(map.get(),f.base.data(),f.base.size()*2) || !readAll(map.get(),&padding,2) ||
      !readAll(map.get(),f.directory.data(),f.directory.size()*4) ||
      !readAll(box.get(),f.blocks.data(),f.blocks.size()*4)) return false;
  u32 end=0;
  for (const u32 desc:f.directory) {
    const unsigned mode=desc>>30;
    if (mode>2 || (desc&0x3fffffffU)!=end) return false;
    end+=4+(128U<<mode);
  }
  f.payload.resize(end);
  if (!readAll(map.get(),f.payload.data(),end)) return false;
  f.bytes=static_cast<u32>(f.base.size()*2+f.directory.size()*4+end+f.blocks.size()*4);
  // The baked 8 m blocks match level 1 exactly. Level 0 shares those bounds.
  static_assert(grid(1) == BlockSide);
  for (int l=2;l<LevelCount;++l) {
    const int count=grid(l);
    f.bounds[l].resize(count*count);
    constexpr int n=2;
    const auto& finer=l==2?f.blocks:f.bounds[l-1];
    const int pitch=count*n;
    for (int z=0;z<count;++z) for (int x=0;x<count;++x) {
      Range range{65535,0};
      for (int dz=0;dz<n;++dz) for (int dx=0;dx<n;++dx) {
        const auto v=finer[(z*n+dz)*pitch+x*n+dx];
        range.lo=std::min(range.lo,v.lo); range.hi=std::max(range.hi,v.hi);
      }
      f.bounds[l][z*count+x]=range;
    }
  }
  return true;
}

struct DrawBank;
struct Geometry {
  // Logical tile state deliberately does not own the expanded draw stream.
  // A bank can move between tiles only after all users of its old contents
  // have been submitted and fenced.
  static constexpr unsigned Capacity=192;
  SurfaceGrid native, blended;
  CornerWeights weights{};
  u32 version=0,surfaceVersion=0,parentVersion=0,packedSurface=0;
  u32 lastSeen=0,key=0,pinnedBatch=0;
  int packedMask=-1;
  bool full=true, onStack=false;
  DrawBank* bank=nullptr;
  u32 bankGeneration=0;
  const SurfaceGrid& surface() const { return full ? native : blended; }
  Geometry* older=nullptr;
  Geometry* newer=nullptr;
  StaPipColorBag color;
  StaPipBag bag;
};
struct DrawBank {
  std::array<Vec4,Geometry::Capacity> xyz;
  std::array<Color,Geometry::Capacity> colors;
  Geometry* owner=nullptr;
  u32 generation=1;
  u32 pendingEpoch=0;
};
struct Runtime {
  Config config;
  Field f;
  StaPipInfoBag terrainInfo;
  Stats last{};
  u32 frame=0,version=0,batchId=1;
  std::array<std::vector<u8>, LevelCount> masks;
  struct Strip { std::array<u8,Geometry::Capacity> ids{}; int count=0; };
  std::array<Strip,AllQuadrants> strips{};
  std::array<u32,LevelCount> selected{};
  int rangeSteps=StepsPerUnit, enabledLevels=LevelCount;
  LodButtons previousButtons{};
  std::array<float,LevelCount> splitSquared{}, inverseBand{};
  char lodText[32]{};
  bool lodChanged=true;
  void updateLodSettings() {
    constexpr float innerFraction=.65f;
    const float scale=static_cast<float>(rangeSteps)/StepsPerUnit;
    for (int l=1;l<LevelCount;++l) {
      const float outer=SplitDistance[l]*scale;
      splitSquared[l]=outer*outer;
      inverseBand[l]=outer>0.f ? 1.f/(splitSquared[l]*(1.f-innerFraction*innerFraction)) : 0.f;
    }
    std::snprintf(lodText,sizeof(lodText),"RANGE %.2fX  LODS %d/%d",scale,enabledLevels,LevelCount);
    lodChanged=true;
  }
  Vec4 previousEye;
  bool selectionChanged=true;
  std::unordered_map<u32,std::unique_ptr<Geometry>> cache;
  Geometry* oldest=nullptr;
  Geometry* newest=nullptr;
  std::vector<Geometry*> draws;
  bool checkedMorph=false;
  bool checkedVu=false;
  std::vector<std::unique_ptr<DrawBank>> banks;
  unsigned nextBank=0,pendingBanks=0;
  u32 fenceEpoch=1;
  explicit Runtime(const Config& value):config(value) {
    config.logicalTileSlots=std::max<uint32_t>(static_cast<uint32_t>(LevelCount),config.logicalTileSlots);
    config.expandedBufferSlots=std::max<uint32_t>(1,config.expandedBufferSlots);
  }
  bool owns(const Geometry& tile,const DrawBank& bank) const {
    return tile.bank==&bank && bank.owner==&tile &&
        tile.bankGeneration==bank.generation;
  }
  void detach(DrawBank& bank) {
    auto* old=bank.owner;
    if (old && old->bank==&bank) {
      old->bank=nullptr;
      old->bankGeneration=0;
      old->packedMask=-1;
      old->packedSurface=0;
      old->bag.vertices=nullptr;
      old->bag.count=0;
      old->color.many=nullptr;
    }
    bank.owner=nullptr;
    ++bank.generation;
    if (!bank.generation) ++bank.generation;
  }
  unsigned bankBytes() const {
    return static_cast<unsigned>(banks.capacity()*sizeof(std::unique_ptr<DrawBank>) +
        banks.size()*sizeof(DrawBank));
  }
  void submit(StaticPipeline& pipe) {
    if (draws.empty()) return;
    const u32 start=ticks();
    pipe.core.beginSubmissionBatch();
    for (auto* tile:draws) {
      TYRA_ASSERT(tile->bank && owns(*tile,*tile->bank),
                  "Heightfield draw bank ownership");
      if (tile->bank->pendingEpoch!=fenceEpoch) {
        tile->bank->pendingEpoch=fenceEpoch;
        ++pendingBanks;
      }
      pipe.core.render(&tile->bag);
    }
    pipe.core.endSubmissionBatch();
    last.drawTicks+=ticks()-start;
    ++last.deferredSubmits;
    draws.clear();
    ++batchId;
  }
  void fence(StaticPipeline& pipe) {
    if (!pendingBanks) return;
    const u32 start=ticks();
    pipe.core.flushDeferred();
    Vif1Queue::drain();
    last.poolFenceTicks+=ticks()-start;
    pendingBanks=0;
    ++fenceEpoch;
    if (!fenceEpoch) {
      fenceEpoch=1;
      for (auto& bank:banks) bank->pendingEpoch=0;
    }
    ++last.poolFences;
  }
  DrawBank& acquireBank(Geometry& tile,StaticPipeline& pipe) {
    if (tile.bank && owns(tile,*tile.bank)) return *tile.bank;
    tile.bank=nullptr;
    tile.bankGeneration=0;
    if (banks.size()<config.expandedBufferSlots) {
      auto bank=std::make_unique<DrawBank>();
      auto* result=bank.get();
      result->owner=&tile;
      tile.bank=result;
      tile.bankGeneration=result->generation;
      banks.push_back(std::move(bank));
      tile.packedMask=-1;
      tile.packedSurface=0;
      return *result;
    }

    const unsigned count=static_cast<unsigned>(banks.size());
    auto& candidate=*banks[nextBank];
    nextBank=(nextBank+1)%count;
    auto* old=candidate.owner;
    if (old && old->pinnedBatch==batchId) submit(pipe);
    if (candidate.pendingEpoch==fenceEpoch) fence(pipe);
    detach(candidate);
    auto* result=&candidate;
    result->owner=&tile;
    tile.bank=result;
    tile.bankGeneration=result->generation;
    tile.packedMask=-1;
    tile.packedSurface=0;
    ++last.bufferRecycles;
    return *result;
  }
  Geometry& acquire(u32 key,StaticPipeline& pipe) {
    auto it=cache.find(key);
    Geometry* slot=nullptr;
    if (it!=cache.end()) {
      slot=it->second.get();
    } else {
      ++last.cacheMisses;
      auto* recyclable=oldest;
      while (recyclable && recyclable->onStack) recyclable=recyclable->newer;
      if (recyclable && (frame-recyclable->lastSeen>12 ||
                         cache.size()>=config.logicalTileSlots)) {
        if (recyclable->pinnedBatch==batchId) submit(pipe);
        if (recyclable->bank && recyclable->bank->pendingEpoch==fenceEpoch) fence(pipe);
        slot=recyclable;
        auto node=cache.extract(slot->key);
        node.key()=key;
        cache.insert(std::move(node));
        slot->key=key;
        slot->version=slot->surfaceVersion=slot->packedSurface=0;
        slot->packedMask=-1;
        ++last.tileRecycles;
      } else {
        auto owner=std::make_unique<Geometry>();
        slot=owner.get();
        slot->key=key;
        cache.emplace(key,std::move(owner));
      }
    }
    if (slot!=newest) {
      if (slot->older) slot->older->newer=slot->newer;
      if (slot->newer) slot->newer->older=slot->older;
      if (slot==oldest) oldest=slot->newer;
      slot->older=newest;slot->newer=nullptr;
      if (newest) newest->newer=slot;
      newest=slot;
      if (!oldest) oldest=slot;
    }
    return *slot;
  }
  float dist2(int l,int ix,int iz,const Vec4& eye) const {
    const int width=span(l);
    const float x=world(ix*width),z=world(iz*width),sz=.5f*width;
    const auto r=f.range(l,ix,iz);
    const float bottom=120.f+r.lo*YScale-.1f, top=120.f+r.hi*YScale+.1f;
    const float dx=std::max(0.f,std::max(x-eye.x,eye.x-x-sz));
    const float dy=std::max(0.f,std::max(bottom-eye.y,eye.y-top));
    const float dz=std::max(0.f,std::max(z-eye.z,eye.z-z-sz));
    return dx*dx+dy*dy+dz*dz;
  }
  void visit(int l,int ix,int iz,const Vec4& eye) {
    u8 mask=0;
    const float limit2=splitSquared[l];
    if (l && dist2(l,ix,iz,eye)<limit2) {
      for (int z=0;z<2;++z) for (int x=0;x<2;++x) {
        const int ax=ix*2+x,az=iz*2+z;
        if (dist2(l-1,ax,az,eye)<limit2) {
          mask|=static_cast<u8>(1U<<(2*z+x)); visit(l-1,ax,az,eye);
        }
      }
    }
    if (l) masks[l][iz*grid(l)+ix]=mask;
    if (l<enabledLevels && mask!=AllQuadrants) ++selected[l];
  }
  void prepare(Geometry& tile,int l,int ix,int iz,bool vu,bool neutral);
  CornerWeights detailWeights(int level,int ix,int iz,const Vec4& eye,const SurfaceGrid& raw) const;
  void pack(Geometry& tile,int l,int ix,int iz,u8 mask,bool fresh,
            StaticPipeline& pipe,StaPipInfoBag& info);
  void renderTree(int l,int ix,int iz,Geometry* parent,const Vec4& eye,const Range rootBounds,
                  const Plane* planes,StaticPipeline& pipe,StaPipInfoBag& info,bool vu,bool neutral);
  void buildStrips();
};
Runtime* scene=nullptr;
Stats emptyStats{};
void shadeEe(const float* h,float spacing,float* intensity) {
  for (int z=0;z<9;++z) for (int x=0;x<9;++x) {
    const float nx=(h[z*9+std::max(0,x-1)]-h[z*9+std::min(8,x+1)])*((x==0||x==8)?1.f:.5f);
    const float nz=(h[std::max(0,z-1)*9+x]-h[std::min(8,z+1)*9+x])*((z==0||z==8)?1.f:.5f);
    const float light=(.37f*nx+.82f*spacing+.44f*nz)/sqrtf(nx*nx+spacing*spacing+nz*nz);
    intensity[z*9+x]=220.f*(.55f+.45f*std::clamp(light,0.f,1.f));
  }
}
void Runtime::prepare(Geometry& tile,int l,int ix,int iz,bool vu,bool neutral) {
  alignas(16) float heights[81], shade[81];
  const int step=stride(l),sx=ix*span(l),sz=iz*span(l);
  const float spacing=.5f*step;
  for (int z=0;z<9;++z) for (int x=0;x<9;++x)
    heights[9*z+x]=f.sample(sx+x*step,sz+z*step);

  if (vu) {
    shadeVu(heights,spacing,shade);
    if (!checkedVu) {
      alignas(16) float reference[81];
      shadeEe(heights,spacing,reference);
      float error=0;
      for (int i=0;i<81;++i) error=std::max(error,fabsf(shade[i]-reference[i]));
      TYRA_ASSERT(error<.002f,"Heightfield VU0 shade mismatch");
      TYRA_LOG("FLIGHT_VU_CHECK sample_count=81 max_color=",error);
      checkedVu=true;
    }
  } else shadeEe(heights,spacing,shade);

  // The two patches sharing a border must have the same native lighting there.
  const auto& tint=neutral?NeutralTint:LodTints[l];
  for (int z=0;z<9;++z) for (int x=0;x<9;++x) {
    const int i=9*z+x,px=sx+x*step,pz=sz+z*step;
    if (x==0 || x==8 || z==0 || z==8) {
      const float west=x?heights[i-1]:f.sample(px-step,pz);
      const float east=x<8?heights[i+1]:f.sample(px+step,pz);
      const float north=z?heights[i-9]:f.sample(px,pz-step);
      const float south=z<8?heights[i+9]:f.sample(px,pz+step);
      const float nx=.5f*(west-east),nz=.5f*(north-south);
      const float light=(.37f*nx+.82f*spacing+.44f*nz)/sqrtf(nx*nx+spacing*spacing+nz*nz);
      shade[i]=220.f*(.55f+.45f*std::clamp(light,0.f,1.f));
    }
    tile.native[i]={shade[i]*tint[0],shade[i]*tint[1],shade[i]*tint[2],heights[i]};
  }
}

CornerWeights Runtime::detailWeights(int level,int ix,int iz,const Vec4& eye,const SurfaceGrid& raw) const {
  constexpr CornerWeights full={FullDetail,FullDetail,FullDetail,FullDetail};
  if (level==enabledLevels-1) return full;
  const float outer2=splitSquared[level+1],invBand=inverseBand[level+1];
  const int width=span(level);
  CornerWeights weights{};
  for (int k=0;k<4;++k) {
    const int x=k&1,z=k>>1;
    const float dx=world((ix+x)*width)-eye.x,dz=world((iz+z)*width)-eye.z;
    const float dy=raw[8*x+72*z].height-eye.y;
    const float t=std::clamp((outer2-(dx*dx+dy*dy+dz*dz))*invBand,0.f,1.f);
    weights[k]=static_cast<u16>(FullDetail*(t*t*(3.f-2.f*t))+.5f);
  }
  return weights;
}

void Runtime::buildStrips() {
  for (unsigned mask=0;mask<AllQuadrants;++mask) {
    auto& strip=strips[mask];
    int run=0;
    auto put=[&](u8 id) {
      TYRA_ASSERT(strip.count<static_cast<int>(Geometry::Capacity),"Heightfield strip capacity");
      strip.ids[strip.count++]=id;
      ++run;
    };
    auto repeat=[&](int count) {while (count--) put(strip.ids[strip.count-1]);};
    for (int z=0;z<8;++z) for (int x=0;x<8;) {
      auto hole=[&](int col){return mask&(1U<<((z/QuadrantCells)*2+col/QuadrantCells));};
      while (x<8 && hole(x)) ++x;
      if (x==8) break;
      const int from=x;
      while (x<8 && !hole(x)) ++x;
      const int count=2*(x-from+1);
      if (run && run+2+count>75) {repeat(75-run);run=0;}
      if (run) {repeat(1);put(z*9+from);}
      for (int col=from;col<=x;++col) {put(z*9+col);put((z+1)*9+col);}
    }
    repeat((3-run%3)%3);
  }
}

void Runtime::pack(Geometry& tile,int l,int ix,int iz,u8 mask,bool fresh,
                   StaticPipeline& pipe,StaPipInfoBag& info) {
  const bool topology=tile.packedMask!=mask;
  const bool bankValid=tile.bank && owns(tile,*tile.bank);
  if (!topology && bankValid && tile.packedSurface==tile.surfaceVersion) return;
  const bool repack=!fresh;
  auto& bank=acquireBank(tile,pipe);
  if (bank.pendingEpoch==fenceEpoch) fence(pipe);
  const auto& strip=strips[mask];
  const auto& gridData=tile.surface();
  if (topology) {
    const float spacing=.5f*stride(l);
    const float left=world(ix*span(l)),top=world(iz*span(l));
    for (int i=0;i<strip.count;++i) {
      const auto id=strip.ids[i];
      bank.xyz[i].set(left+(id%9)*spacing,0,top+(id/9)*spacing,1.f);
      bank.colors[i].a=128.f;
    }
    tile.packedMask=mask;
    tile.color.many=bank.colors.data();tile.color.contentVersion=&tile.version;
    auto& bag=tile.bag;bag.info=&info;bag.color=&tile.color;bag.vertices=bank.xyz.data();
    bag.count=strip.count;bag.packageSize=75;bag.stripped=true;
    bag.contentVersion=&tile.version;bag.immutableStreams=false;
    bag.cacheWholeBody=false;
  }
  for (int i=0;i<strip.count;++i) {
    const auto& src=gridData[strip.ids[i]];
    bank.xyz[i].y=src.height;
    auto& c=bank.colors[i];c.r=src.red;c.g=src.green;c.b=src.blue;
  }
  tile.bag.bboxVersion=tile.version=++version;
  tile.packedSurface=tile.surfaceVersion;
  ++last.packWrites;
  if (repack) ++last.surfaceRepacks;
  last.rebuilt=last.packWrites;
}

void Runtime::renderTree(int l,int ix,int iz,Geometry* parent,const Vec4& eye,const Range rootBounds,
                         const Plane* planes,StaticPipeline& pipe,StaPipInfoBag& info,bool vu,bool neutral) {
  const u8 mask=l?masks[l][iz*grid(l)+ix]:0;
  if (l>=enabledLevels && !mask) return;
  const int width=span(l);
  if (planes) {
    // All parent-triangle interpolants are contained in the root's height range.
    const Vec4 lo(world(ix*width),120.f+rootBounds.lo*YScale-.1f,world(iz*width));
    const Vec4 hi(world((ix+1)*width),120.f+rootBounds.hi*YScale+.1f,world((iz+1)*width));
    const auto visibility=CoreBBox::frustumCheckAABB(planes,lo,hi);
    if (visibility==OUTSIDE_FRUSTUM) return;
    if (visibility==IN_FRUSTUM) planes=nullptr;
  }
  auto renderChildren=[&](Geometry* coarse) {
    for (int child=0;child<4;++child) if (mask&(1U<<child))
      renderTree(l-1,2*ix+(child&1),2*iz+(child>>1),coarse,eye,rootBounds,planes,pipe,info,vu,neutral);
  };
  if (l>=enabledLevels) {
    // Keep subdividing inside the original radii. A disabled node needs no mesh.
    renderChildren(nullptr);
    return;
  }
  const int quadrant=(ix&1)+2*(iz&1);
  const u32 key=(static_cast<u32>(l)<<20)|(iz<<9)|ix;
  auto& tile=acquire(key,pipe);
  tile.onStack=true;
  const bool fresh=!tile.surfaceVersion;
  if (fresh) {
    prepare(tile,l,ix,iz,vu,neutral);
    ++last.nativePrepared;
  }
  const auto weights=(fresh || selectionChanged || tile.lastSeen!=frame-1)
      ? detailWeights(l,ix,iz,eye,tile.native) : tile.weights;
  constexpr CornerWeights full={FullDetail,FullDetail,FullDetail,FullDetail};
  const u32 dependency=weights==full?0:parent->surfaceVersion;
  if (fresh || weights!=tile.weights || dependency!=tile.parentVersion) {
    tile.weights=weights;tile.full=weights==full;tile.parentVersion=dependency;
    if (!tile.full) {
      ++last.morphUpdates;
      morphGrid(parent->surface(),quadrant,tile.native,weights,tile.blended,vu);
      if (vu && !checkedMorph && weights!=CornerWeights{}) {
        SurfaceGrid reference;
        morphGrid(parent->surface(),quadrant,tile.native,weights,reference,false);
        float error=0;
        for (int i=0;i<81;++i) {
          const auto& a=tile.blended[i];const auto& b=reference[i];
          error=std::max({error,fabsf(a.height-b.height),fabsf(a.red-b.red),
                          fabsf(a.green-b.green),fabsf(a.blue-b.blue)});
        }
        TYRA_ASSERT(error<.002f,"Heightfield VU0 geomorph mismatch");
        TYRA_LOG("FLIGHT_MORPH_CHECK sample_count=81 max_error=",error);
        checkedMorph=true;
      }
    }
    tile.surfaceVersion=++version;
  }
  tile.lastSeen=frame;
  renderChildren(&tile);
  if (mask!=AllQuadrants) {
    pack(tile,l,ix,iz,mask,fresh,pipe,info);
    tile.pinnedBatch=batchId;draws.push_back(&tile);++last.drawn[l];
    last.triangles+=2*(Cells*Cells-QuadrantCells*QuadrantCells*__builtin_popcount(static_cast<unsigned>(mask)));
  }
  tile.onStack=false;
}
}  // namespace

bool load(const Config& config) {
  if (scene) return true;
  auto s=std::make_unique<Runtime>(config);
  if (!loadField(s->f)) return false;
  for (int l=1;l<LevelCount;++l) s->masks[l].resize(grid(l)*grid(l));
  s->banks.reserve(s->config.expandedBufferSlots);
  s->draws.reserve(s->config.expandedBufferSlots);
  s->cache.reserve(s->config.logicalTileSlots);
  s->buildStrips();
  s->updateLodSettings();
  s->last.assetBytes=s->f.bytes;
  scene=s.release();
  return true;
}
float height(float worldX,float worldZ) {
  if (!scene) return 0.f;
  const float fx=std::clamp((worldX-Origin)*2.f,0.f,float(Side-1));
  const float fz=std::clamp((worldZ-Origin)*2.f,0.f,float(Side-1));
  const int x=static_cast<int>(fx),z=static_cast<int>(fz);
  const float u=fx-x,v=fz-z;
  const float b=scene->f.sample(x+1,z),c=scene->f.sample(x,z+1);
  if (u+v<=1.f) {
    const float a=scene->f.sample(x,z);
    return a+u*(b-a)+v*(c-a);
  }
  const float d=scene->f.sample(x+1,z+1);
  return d+(1.f-u)*(c-d)+(1.f-v)*(b-d);
}
const Stats& stats() {return scene?scene->last:emptyStats;}
void updateLodInput(const LodButtons& held, bool gameplayOwnsPad) {
  if (!scene) return;
  auto& s=*scene;
  // The same key can arrive on the emulated pad and USB in different frames.
  // Take one edge from their merged held state, including across menu ownership.
  const LodButtons previous=s.previousButtons;
  s.previousButtons=held;
  if (!gameplayOwnsPad) return;
  const int rangeStep=(held.rangeUp && !previous.rangeUp) - (held.rangeDown && !previous.rangeDown);
  const int levelStep=(held.restoreLevel && !previous.restoreLevel) - (held.removeLevel && !previous.removeLevel);
  if (!rangeStep && !levelStep) return;
  const int range=std::clamp(s.rangeSteps+rangeStep,0,MaxRangeSteps);
  const int levels=std::clamp(s.enabledLevels+levelStep,0,LevelCount);
  if (range!=s.rangeSteps || levels!=s.enabledLevels) {
    s.rangeSteps=range;
    s.enabledLevels=levels;
    s.updateLodSettings();
  }
}
const char* lodLabel() {return scene?scene->lodText:"";}
void draw(StaticPipeline& pipe,StaPipInfoBag& info,const Vec4& eye,const Plane* planes, bool vu, bool neutral) {
  if (!scene) return;
  auto& s=*scene;const u32 start=ticks();
  // The GS must interpolate the same vertex colors as the parent triangle.
  s.terrainInfo=info;
  s.terrainInfo.shadingType=TyraShadingGouraud;
  auto& m=s.last;m={};m.assetBytes=s.f.bytes;
  ++s.frame;s.draws.clear();
  s.selectionChanged=s.lodChanged || eye.x!=s.previousEye.x || eye.y!=s.previousEye.y || eye.z!=s.previousEye.z;
  const int rootsPerAxis=s.enabledLevels?grid(RootLevel):0;
  if (s.selectionChanged) {
    s.selected.fill(0);
    for (int z=0;z<rootsPerAxis;++z) for (int x=0;x<rootsPerAxis;++x)
      s.visit(RootLevel,x,z,eye);
    s.previousEye=eye;
  }
  std::copy(s.selected.begin(),s.selected.end(),m.selected);
  for (int z=0;z<rootsPerAxis;++z) for (int x=0;x<rootsPerAxis;++x)
    s.renderTree(RootLevel,x,z,nullptr,eye,s.f.range(RootLevel,x,z),planes,pipe,s.terrainInfo,vu,neutral);
  m.bufferBytes=s.bankBytes();
  m.updateTicks=ticks()-start-m.drawTicks;
  s.submit(pipe);
  if (s.lodChanged) {
    const auto& drawn=m.drawn;
    TYRA_LOG("FLIGHT_LOD ",s.lodText," tris=",m.triangles," drawn=",
             drawn[0],',',drawn[1],',',drawn[2],',',drawn[3],',',drawn[4],',',drawn[5],',',drawn[6]);
    TYRA_LOG("FLIGHT_POOL cache_miss=",m.cacheMisses," native=",m.nativePrepared,
             " morph=",m.morphUpdates," pack=",m.packWrites," repack=",m.surfaceRepacks,
             " tile_recycle=",
             m.tileRecycles," buffer_recycle=",m.bufferRecycles," fence=",
             m.poolFences," fence_ticks=",m.poolFenceTicks," deferred_submit=",
             m.deferredSubmits);
    s.lodChanged=false;
  }
}
}  // namespace heightflight
