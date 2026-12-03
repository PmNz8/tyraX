#include "stream_pages.hpp"
#include "height_flight.hpp"
#include <tyra>
#include <libcdvd.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>

namespace streaming {
namespace {
using std::uint16_t;
using std::uint32_t;
constexpr int Side=16384, SamplesPerRegion=1024, Regions=16, Blocks=128;
constexpr int DirSlots=16, Group=65536;
constexpr unsigned Offsets[]={0,256,320,336,340,341,342};
struct Root {
  uint32_t magic,version,side,regionSamples,coarseSide,blockSide,bytes,regions;
  float origin,spacing,offset,scale;
};
struct Bounds {uint16_t lo,hi;};
struct DiskEntry {uint32_t offset;uint16_t bytes,codec;uint32_t crc;uint16_t lo,hi;};
static_assert(sizeof(DiskEntry)==16 && sizeof(Root)==48);
Root hdr{};
uint32_t offsets[256],directoryCrc[256];
uint16_t horizon[129][129];
Bounds bounds[Blocks][Blocks],bounds5[64][64],bounds6[32][32],rootBounds[16][16];
PageLevel levels[7];
PageCache cache;
DvdPageSource dvd;
struct Directory {int region=-1;unsigned last=0;DiskEntry pages[343];};
Directory dirs[DirSlots];
int slotFor[256],activeDir=-1,activeSlot=-1;
unsigned requestedAt[256],rank[256],firstRequest[256],retryAt[256];
unsigned frame=0,dirReads=0,dirFailures=0,seekSectors=0,lastSector=0,revision=0;
unsigned dirReadErrors=0,dirCrcErrors=0;
alignas(64) unsigned char staging[Group];

int regionFor(PageKey k) {
  return ((k.z<<k.level)/16)*Regions+((k.x<<k.level)/16);
}
unsigned entryFor(PageKey k) {
  const int width=16>>k.level;
  return Offsets[k.level]+(width?(k.z%width)*width+k.x%width:0);
}
const PageRecord* lookup(PageKey key) {
  if(key.level>6 || key.x>=(256u>>key.level) || key.z>=(256u>>key.level)) return nullptr;
  const int region=regionFor(key),slot=slotFor[region];
  if(slot<0) return nullptr;
  auto& dir=dirs[slot];dir.last=frame;
  const DiskEntry& d=dir.pages[entryFor(key)];
  if(!d.bytes || d.codec!=1 || d.offset>=hdr.bytes || d.bytes>hdr.bytes-d.offset ||
     d.offset%Group+d.bytes>Group) return nullptr;
  static PageRecord result;
  result.offset=d.offset;result.encodedBytes=d.bytes;result.rawBytes=kPageRawBytes;
  result.crc32=d.crc;result.flags=d.codec;result.minimum=d.lo;result.maximum=d.hi;
  return &result;
}
PageKey patchKey(int lod,int x,int z) {
  return {static_cast<std::uint8_t>(lod),static_cast<uint16_t>(x>>3),static_cast<uint16_t>(z>>3)};
}
heightflight::PageState patchState(void*,int l,int x,int z) {
  using R=heightflight::PageState;
  if(l==7) return R::Ready;
  const auto status=cache.state(patchKey(l,x,z));
  switch(status) {
    case PageState::Ready:return R::Ready;
    case PageState::Reading:return R::Reading;
    case PageState::Decoding:return R::Decoding;
    case PageState::Queued:return R::Queued;
    case PageState::Error:return R::Error;
    default:return R::Missing;
  }
}
bool requestPatch(void*,int l,int x,int z,uint32_t deadline) {
  if(l==7) return true;
  const auto key=patchKey(l,x,z);
  // Visible missing dependencies precede speculative flight quality requests.
  return cache.request(key,static_cast<std::uint8_t>(220+2*l-std::min(5u,unsigned(deadline))),false,
                       RequestReason::Render);
}
float rawHeight(uint16_t h) {return hdr.offset+hdr.scale*h;}
float triangle(float a,float b,float c,float d,float x,float z) {
  return x+z<=1.f?a+(b-a)*x+(c-a)*z:d+(c-d)*(1-x)+(b-d)*(1-z);
}
float coarseAt(float x,float z) {
  const float fx=std::clamp(x/128.f,0.f,128.f),fz=std::clamp(z/128.f,0.f,128.f);
  const int ix=std::min(127,int(fx)),iz=std::min(127,int(fz));
  return hdr.offset+hdr.scale*triangle(horizon[iz][ix],horizon[iz][ix+1],
                                       horizon[iz+1][ix],horizon[iz+1][ix+1],fx-ix,fz-iz);
}
PageKey activeKey{};const uint16_t* activePage=nullptr;
void beginPatch(void*,int l,int x,int z) {
  activeKey=patchKey(l,x,z);
  activePage=l<7?cache.samples(activeKey):nullptr;
  if(activePage) cache.pin(activeKey);
}
bool getSample(void*,int x,int z,int l,float* out,std::uint8_t* source) {
  x=std::clamp(x,0,Side);z=std::clamp(z,0,Side);
  if(l<7 && activePage && l==activeKey.level) {
    const int px=(x>>l)-64*activeKey.x+1,pz=(z>>l)-64*activeKey.z+1;
    if(unsigned(px)<67&&unsigned(pz)<67 && !(x% (1<<l)) && !(z% (1<<l))) {
      *out=rawHeight(activePage[pz*67+px]);*source=l;return true;
    }
  }
  for(int sourceL=l;sourceL<7;++sourceL) {
    const float wx=hdr.origin+x*.5f,wz=hdr.origin+z*.5f;
    PageSample sample;
    if(cache.sample(cache.keyForWorld(wx,wz,sourceL),wx,wz,sample)) {
      *out=sample.height;*source=sourceL;return true;
    }
  }
  *out=coarseAt(x,z);*source=7;return true;
}
bool getRange(void*,int l,int x,int z,uint16_t* lo,uint16_t* hi) {
  const Bounds b=l<=4?bounds[z>>(4-l)][x>>(4-l)]:
                 l==5?bounds5[z][x]:l==6?bounds6[z][x]:rootBounds[z][x];
  *lo=b.lo;*hi=b.hi;return true;
}
template<unsigned N>
void mergeBounds(const Bounds (&children)[N*2][N*2],Bounds (&parents)[N][N]) {
  for(unsigned z=0;z<N;++z) for(unsigned x=0;x<N;++x) {
    Bounds b=children[z*2][x*2];
    for(unsigned dz=0;dz<2;++dz) for(unsigned dx=0;dx<2;++dx) {
      const Bounds child=children[z*2+dz][x*2+dx];
      b.lo=std::min(b.lo,child.lo);b.hi=std::max(b.hi,child.hi);
    }
    parents[z][x]=b;
  }
}
uint32_t getRevision(void*) {
  const auto& s=cache.stats();
  return revision+s.completed+s.pagesEvicted;
}
}

void requestDirectory(PageKey key,unsigned priority) {
  if(key.level>6) return;
  const int i=regionFor(key);
  if(unsigned(i)>=256 || slotFor[i]>=0 || int(i)==activeDir || frame<retryAt[i]) return;
  if(frame-requestedAt[i]>2 || !firstRequest[i]) {firstRequest[i]=frame;rank[i]=priority;}
  else rank[i]=std::max(rank[i],priority);
  requestedAt[i]=frame;
}
unsigned directoryReads() {return dirReads;}
unsigned directoryFailures() {return dirFailures;}
unsigned directoryReadErrors() {return dirReadErrors;}
unsigned directoryCrcErrors() {return dirCrcErrors;}
unsigned directorySeekSectors() {return seekSectors;}
unsigned residentWorldMetadataBytes() {
  return sizeof(hdr)+sizeof(offsets)+sizeof(directoryCrc)+sizeof(horizon)+sizeof(bounds)
         +sizeof(bounds5)+sizeof(bounds6)+sizeof(rootBounds)+sizeof(levels);
}
bool serviceDirectories() {
  if(activeDir>=0) {
    if(dvd.poll()) return true;
    if(dvd.failed() || crc32(staging,8192)!=directoryCrc[activeDir]) {
      if(dvd.failed()) ++dirReadErrors; else ++dirCrcErrors;
      ++dirFailures;retryAt[activeDir]=frame+12;
    }
    else {
      auto& slot=dirs[activeSlot];
      if(slot.region>=0) slotFor[slot.region]=-1;
      std::memcpy(slot.pages,staging,sizeof(slot.pages));
      slot.region=activeDir;slot.last=frame;slotFor[activeDir]=activeSlot;++revision;
    }
    activeDir=activeSlot=-1;return false;
  }
  if(cache.transferActive()) return false;
  int best=-1;
  unsigned bestPriority=0,leastTravel=0;
  for(int i=0;i<256;++i) {
    if(!firstRequest[i] || frame-requestedAt[i]>2 || frame<retryAt[i] || slotFor[i]>=0) continue;
    const unsigned priority=rank[i]+std::min(16u,(frame-firstRequest[i])/8);
    const unsigned sector=offsets[i]/2048,travel=sector>lastSector?sector-lastSector:lastSector-sector;
    if(best<0 || priority>bestPriority || (priority==bestPriority && travel<leastTravel)) {
      best=i;bestPriority=priority;leastTravel=travel;
    }
  }
  if(best<0) return false;
  int slot=0;
  for(int i=0;i<DirSlots;++i) {
    if(dirs[i].region<0) {slot=i;break;}
    if(dirs[i].last<dirs[slot].last) slot=i;
  }
  if(dirs[slot].region>=0 && frame-dirs[slot].last<3) return false;
  firstRequest[best]=0;
  if(!dvd.begin(offsets[best],Group,staging)) {
    ++dirFailures;retryAt[best]=frame+12;return false;
  }
  activeDir=best;activeSlot=slot;++dirReads;seekSectors+=leastTravel;
  lastSector=offsets[best]/2048+Group/2048;return true;
}
float coarseGround(float x,float z) {return coarseAt((x-hdr.origin)*2.f,(z-hdr.origin)*2.f);}
float ceiling(float x,float z,float endX,float endZ) {
  auto block=[](float v){return std::clamp(int(std::floor((v+4096.f)/64.f)),0,127);};
  uint16_t high=0;
  for(int row=block(std::min(z,endZ));row<=block(std::max(z,endZ));++row)
    for(int col=block(std::min(x,endX));col<=block(std::max(x,endX));++col)
      high=std::max(high,bounds[row][col].hi);
  return rawHeight(high);
}
bool openWorld() {
  const auto path=Tyra::FileUtils::fromCwd("flight/root.bin");
  FILE* f=std::fopen(path.c_str(),"rb");
  if(!f) return false;
  // Validate the small resident metadata before publishing any pointers.
  constexpr auto RootBytes=sizeof(hdr)+sizeof(offsets)+sizeof(horizon)+sizeof(bounds)+sizeof(directoryCrc);
  auto* check=static_cast<unsigned char*>(std::malloc(RootBytes));
  uint32_t checksum=0;
  const bool crcOk=check && std::fread(check,RootBytes,1,f)==1 &&
      std::fread(&checksum,4,1,f)==1 && crc32(check,RootBytes)==checksum;
  std::free(check);
  if(!crcOk || std::fseek(f,0,SEEK_SET)!=0) {std::fclose(f);return false;}
  const bool valid=std::fread(&hdr,sizeof(hdr),1,f)==1 && hdr.magic==0x33574648 &&
      hdr.version==3 && hdr.side==Side && hdr.regionSamples==1024 && hdr.coarseSide==129 &&
      hdr.blockSide==128 && hdr.regions==256 && hdr.spacing==.5f && hdr.origin==-4096 &&
      std::fread(offsets,sizeof(offsets),1,f)==1 && std::fread(horizon,sizeof(horizon),1,f)==1 &&
      std::fread(bounds,sizeof(bounds),1,f)==1 && std::fread(directoryCrc,sizeof(directoryCrc),1,f)==1;
  std::fclose(f);if(!valid) return false;
  for(int i=0;i<256;++i)
    if(offsets[i]%Group || offsets[i]>=hdr.bytes || (i&&offsets[i]<=offsets[i-1])) return false;
  // Every root includes the exact extrema of all its fine descendants plus
  // the border. Linear geomorphing between their values stays in that hull.
  mergeBounds(bounds,bounds5);
  mergeBounds(bounds5,bounds6);
  mergeBounds(bounds6,rootBounds);
  const std::string alias=Tyra::FileUtils::discPath(Tyra::FileUtils::fromCwd("flight/pages.bin"));
  const auto colon=alias.find(':');
  if(colon==std::string::npos) return false;
  sceCdlFILE extent{};
  if(!sceCdSearchFile(&extent,alias.c_str()+colon+1) || extent.size!=hdr.bytes) return false;
  dvd=DvdPageSource(extent.lsn);
  std::fill_n(slotFor,256,-1);
  PageManifest manifest{};
  for(int l=0;l<7;++l) {
    auto& lev=levels[l];lev.level=l;lev.width=lev.height=(Side>>l)+1;
    lev.pagesX=lev.pagesZ=256>>l;lev.sampleStep=1u<<l;
    lev.recordStart=manifest.recordCount;lev.recordCount=lev.pagesX*lev.pagesZ;
    manifest.recordCount+=lev.recordCount;
  }
  manifest.levelCount=7;manifest.levels=levels;manifest.lookup=lookup;
  manifest.payloadBytes=hdr.bytes;
  if(!cache.open(manifest,dvd,hdr.origin,hdr.spacing,hdr.offset,hdr.scale)) return false;
  bindWorld(&cache);
  heightflight::StreamingSource provider{};
  provider.state=patchState;provider.request=requestPatch;provider.sample=getSample;
  provider.range=getRange;provider.revision=getRevision;provider.beginPatch=beginPatch;
  heightflight::setStreamingSource(provider);
  return true;
}
void beginWorldFrame(float) {++frame;activePage=nullptr;cache.unpinAll();}
void serviceWorld() {
  activePage=nullptr;
  if(serviceDirectories()) cache.advanceClock();
  else cache.tick();
}
}
