#include "terrain.hpp"

namespace fullmap {
namespace {
void read(FILE* f,void* data,size_t bytes) {
  if(fread(data,1,bytes,f)!=bytes) fatal("Truncated terrain asset");
}
u32 integer(FILE* f) { u32 n=0; read(f,&n,4); return n; }
FILE* asset(const char* name,const char* magic) {
  auto* f=openLocal(name,"rb");
  if(!f) fatal(name);
  char tag[4]; read(f,tag,4);
  if(memcmp(magic,tag,4) || integer(f)!=Tiles) fatal("Incompatible full-map asset");
  return f;
}
using Heights=std::vector<float>;
int gridIndex(float world) { return std::clamp(static_cast<int>(roundf((world+2048.f)/32.f)),0,128); }
float field(const Heights& heights,float x,float z) {
  const float fx=std::clamp((x+2048.f)/32.f,0.f,128.f);
  const float fz=std::clamp((z+2048.f)/32.f,0.f,128.f);
  const int ix=std::min(127,static_cast<int>(fx)), iz=std::min(127,static_cast<int>(fz));
  const float u=fx-ix,v=fz-iz;
  const float a=heights[iz*129+ix], b=heights[iz*129+ix+1];
  const float c=heights[(iz+1)*129+ix], d=heights[(iz+1)*129+ix+1];
  return u+v<=1.f ? a+u*(b-a)+v*(c-a) : d+(1.f-u)*(c-d)+(1.f-v)*(b-d);
}
Pose routePose(unsigned step,const Heights& grid) {
  if(step<169) {
    const unsigned k=std::min(step,168u-step);
    return {Vec4(112.f,290.f,416.f+8.f*k),Vec4(-48.f,340.f,-256.f),0};
  }
  if(step<265) {
    const float t=(step-169.f)/95.f;
    const float x=-1490.f+2610.f*t, z=920.f-1700.f*t;
    const float h=field(grid,x,z)+115.f;
    return {Vec4(x,h,z),Vec4(x+380.f,field(grid,x+380.f,z-249.f)+40.f,z-249.f),1};
  }
  const float t=(step-265.f)/63.f;
  const float a=t*t*(3.f-2.f*t);
  return {Vec4(1670.f*(1.f-a),800.f+4050.f*a,1520.f*(1.f-a)+110.f*a),
          Vec4(-220.f*(1.f-a),320.f,-380.f*(1.f-a)),2};
}
}
void Scene::load(Arm arm, StaPipInfoBag& info) {
  FILE* common=asset("terrain.bin","GMB1");
  FILE* morph=arm==Arm::Hard?nullptr:asset("morph.bin","GMM1");
  Heights heights(129*129);
  for(unsigned index=0;index<Tiles;++index) {
    Tile& tile=tiles[index];
    if(integer(common)!=index%8 || integer(common)!=index/8) fatal("Invalid terrain tile order");
    if(morph && (integer(morph)!=index%8 || integer(morph)!=index/8)) fatal("Invalid morph tile order");
    float box[6]; read(common,box,sizeof(box));
    tile.lo=Vec4(box[0],box[1],box[2]); tile.hi=Vec4(box[3],box[4],box[5]);
    if(integer(common)!=Unique) fatal("Invalid terrain grid size");
    std::vector<Vec4> xyz(Unique);
    for(auto& vertex:xyz) {
      float pos[3]; read(common,pos,sizeof(pos));
      vertex=Vec4(pos[0],pos[1],pos[2]);
      heights[gridIndex(pos[2])*129+gridIndex(pos[0])]=pos[1];
    }
    for(unsigned lv=0;lv<3;++lv) {
      Tier& tier=tile.tiers[lv];
      unsigned tris=integer(common);
      if(tris!=(lv==0?512u:lv==1?224u:78u)) fatal("Unexpected LOD face count");
      const unsigned count=3*tris;
      std::vector<u16> corners(count),parents;
      std::vector<float> shade(tris),targetShade;
      read(common,corners.data(),count*sizeof(u16)); read(common,shade.data(),tris*sizeof(float));
      if(morph && lv<2) {
        parents.resize(Unique); targetShade.resize(tris);
        read(morph,parents.data(),Unique*sizeof(u16));
        read(morph,targetShade.data(),tris*sizeof(float));
      }
      auto& fixed=tier.fixed;
      fixed.bind(count,info,true);
      std::array<bool,Unique> marked{};
      const bool packed=arm==Arm::VU && lv<2;
      for(unsigned c=0;c<count;++c) {
        const unsigned id=corners[c],face=c/3;
        if(id>=Unique || (!parents.empty() && parents[id]>=Unique)) fatal("Invalid terrain indices");
        const Vec4& v=xyz[id];
        fixed.positions[c]=v;
        const float sh=shade[face]*220.f;
        Color& col=fixed.colors[c];
        if(packed) {
          const Vec4& q=xyz[parents[id]];
          fixed.positions[c].w=sh;
          col.r=q.x-v.x; col.g=q.y-v.y; col.b=q.z-v.z; col.a=(targetShade[face]-shade[face])*220.f;
        } else {
          col.r=sh; col.g=sh; col.b=sh; col.a=128.f;
        }
        if(arm==Arm::EE && lv<2 && !marked[id]) {
          tier.used.push_back(id); marked[id]=true;
        }
      }
      if(packed) terrainvu::registerBounds(fixed.positions.data(),fixed.colors.data(),count);
      if(arm==Arm::EE && lv<2) {
        tier.sourceCorners.swap(corners);
        tier.parent.swap(parents);
        tier.targetShade.swap(targetShade);
        for(auto& v:tier.targetShade) v*=220.f;
        sourceBytes+=tier.sourceCorners.capacity()*sizeof(u16)+tier.parent.capacity()*sizeof(u16)
                    +tier.used.capacity()*sizeof(u16)+tier.targetShade.capacity()*sizeof(float);
      }
      fixedBytes+=fixed.bytes();
    }
    if(arm==Arm::EE) {tile.unique.swap(xyz); sourceBytes+=tile.unique.capacity()*sizeof(Vec4);}
  }
  for(unsigned i=0;i<Frames;++i) route[i]=routePose(i,heights);
  fclose(common); if(morph) fclose(morph);
}

Stream& Scene::deform(Tile& tile,int level,float t,unsigned slot,StaPipInfoBag& info) {
  auto& tier=tile.tiers[level];
  auto& work=scratch[slot];
  size_t old=work.bytes();
  work.bind(tier.fixed.bag.count,info,false);
  temporaryBytes+=work.bytes()-old;
  Vec4 interpolated[Unique];
  for(unsigned id:tier.used) {
    const Vec4& a=tile.unique[id];
    const Vec4& b=tile.unique[tier.parent[id]];
    interpolated[id]=Vec4(a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t);
  }
  for(unsigned face=0;face<tier.targetShade.size();++face) {
    const unsigned first=3*face;
    const float source=tier.fixed.colors[first].r;
    const float sh=source+(tier.targetShade[face]-source)*t;
    for(unsigned j=first;j<first+3;++j) {
      work.positions[j]=interpolated[tier.sourceCorners[j]];
      auto& col=work.colors[j]; col.r=sh; col.g=sh; col.b=sh; col.a=128.f;
    }
  }
  ++work.version; work.bag.bboxVersion=work.version;
  return work;
}
}
