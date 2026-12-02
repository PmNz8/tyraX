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
}

void Scene::load(StaPipInfoBag& info) {
  FILE* common=asset("terrain.bin","GMB1");
  FILE* morph=asset("morph.bin","GMM1");
  for(unsigned index=0;index<Tiles;++index) {
    Tile& tile=tiles[index];
    if(integer(common)!=index%8 || integer(common)!=index/8) fatal("Invalid terrain tile order");
    if(integer(morph)!=index%8 || integer(morph)!=index/8) fatal("Invalid morph tile order");
    float box[6]; read(common,box,sizeof(box));
    tile.lo=Vec4(box[0],box[1],box[2]); tile.hi=Vec4(box[3],box[4],box[5]);
    if(integer(common)!=Unique) fatal("Invalid terrain grid size");
    std::vector<Vec4> xyz(Unique);
    for(auto& vertex:xyz) {
      float pos[3]; read(common,pos,sizeof(pos));
      vertex=Vec4(pos[0],pos[1],pos[2]);
    }
    for(unsigned lv=0;lv<3;++lv) {
      unsigned tris=integer(common);
      if(tris!=(lv==0?512u:lv==1?224u:78u)) fatal("Unexpected LOD face count");
      const unsigned count=3*tris;
      std::vector<u16> corners(count),parents;
      std::vector<float> shade(tris),targetShade;
      read(common,corners.data(),count*sizeof(u16)); read(common,shade.data(),tris*sizeof(float));
      if(lv<2) {
        parents.resize(Unique); targetShade.resize(tris);
        read(morph,parents.data(),Unique*sizeof(u16));
        read(morph,targetShade.data(),tris*sizeof(float));
      }
      auto& fixed=tile.tiers[lv];
      fixed.bind(count,info);
      const bool packed=lv<2;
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
      }
      if(packed) terrainvu::registerBounds(fixed.positions.data(),fixed.colors.data(),count);
    }
  }
  fclose(common);
  fclose(morph);
}
}
