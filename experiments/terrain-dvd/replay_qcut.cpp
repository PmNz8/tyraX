// Host contract replay. The synchronous host reader isolates selection from DVD timing.
#include "qcut.hpp"
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

namespace {
using namespace qdvd;
using V3=std::array<float,3>;
V3 cross(const V3& a,const V3& b) {
  return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};
}
V3 normal(V3 v) {
  const float d=std::sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);
  assert(d>0);
  for (auto& a:v) a/=d;
  return v;
}
View viewOf(const std::vector<float>& row) {
  View v{};
  v.planeMask=63;
  v.focalPx=224/std::tan(3.14159265358979323846f/6);
  v.window=true;
  for (unsigned i=0;i<4;++i) v.xz[i]=-512+32*(row[20+i]+(i>=2 ? 1:0));
  V3 forward{};
  for (unsigned i=0;i<3;++i) { v.eye[i]=row[2+i]; forward[i]=row[5+i]-row[2+i]; }
  forward=normal(forward);
  V3 right=normal(cross({0,1,0},forward)), up=cross(forward,right);
  const float fy=224/v.focalPx, fx=fy*(512.0f/448);
  for (unsigned a=0;a<3;++a) {
    v.planes[0][a]=forward[a]; v.planes[1][a]=right[a]+fx*forward[a];
    v.planes[2][a]=-right[a]+fx*forward[a]; v.planes[3][a]=up[a]+fy*forward[a];
    v.planes[4][a]=-up[a]+fy*forward[a]; v.planes[5][a]=-forward[a];
  }
  v.planes[0][3]=-0.1f; v.planes[5][3]=51200;
  for (auto& p:v.planes) for (unsigned j=0;j<3;++j) p[3]-=p[j]*v.eye[j];
  return v;
}
uint32_t crc32(const unsigned char* data,std::size_t n) {
  static const auto table=[] {
    std::array<uint32_t,256> t{};
    for (uint32_t i=0;i<256;++i) {
      uint32_t v=i;
      for (int j=0;j<8;++j) v=(v>>1)^((v&1)?0xedb88320u:0);
      t[i]=v;
    }
    return t;
  }();
  uint32_t crc=~0u;
  for (std::size_t i=0;i<n;++i) crc=(crc>>8)^table[(crc^data[i])&255];
  return ~crc;
}

struct Loaded {
  std::vector<unsigned char> data{};
  uint32_t release=0;
};
class Resident {
 public:
  Resident(const std::string& path,const std::vector<Node>& nodes)
      : bin(path,std::ios::binary), table(nodes), slot(nodes.size()) {
    assert(bin);
    for (auto& n:nodes) maxParent=std::max(maxParent,n.expanded);
    load(0);
  }
  void reclaim(uint32_t frame) {
    for (auto& s:slot) if (s.release && s.release<=frame) {
      used-=static_cast<uint32_t>(s.data.size());
      std::vector<unsigned char>().swap(s.data);
      s.release=0;
    }
  }
  bool admit(const Change& c) {
    uint32_t extra=0;
    for (unsigned i=0;i<c.newCount;++i) {
      const uint32_t n=c.newNodes[i];
      if (slot[n].data.empty()) extra+=table[n].expanded;
    }
    // Reserve room to reload any intermediate parent even at the split admission limit.
    const uint32_t cap=3u*1024u*1024u-(c.kind==Kind::Split ? maxParent : 0u);
    return used<=cap && extra<=cap-used;
  }
  void prepare(const Change& c) {
    for (unsigned i=0;i<c.newCount;++i) load(c.newNodes[i]);
  }
  void retire(const Change& c,uint32_t frame) {
    for (unsigned i=0;i<c.oldCount;++i) {
      const uint32_t n=c.oldNodes[i];
      if (n) slot[n].release=frame+3;
    }
  }
  bool ready(uint32_t n) const { return !slot[n].data.empty(); }
  uint32_t used=0, peak=0;
 private:
  std::ifstream bin;
  const std::vector<Node>& table;
  std::vector<Loaded> slot;
  uint32_t maxParent=0;
  void load(uint32_t id) {
    auto& s=slot[id]; const Node& n=table[id];
    s.release=0;
    if (!s.data.empty()) return;
    s.data.resize(n.expanded);
    used+=n.expanded; peak=std::max(peak,used);
    // The second half reserves colour-stream space; host coverage does not render these colours.
    bin.seekg(n.offset);
    bin.read(reinterpret_cast<char*>(s.data.data()),n.bytes);
    assert(bin && crc32(s.data.data(),n.bytes)==n.crc);
  }
};

struct Map {
  explicit Map(const std::string& directory) : pack(directory+"/QGEOM.BIN") {
    std::ifstream f(directory+"/QINDEX.BIN",std::ios::binary);
    uint32_t h[8]={};
    f.read(reinterpret_cast<char*>(h),sizeof(h));
    assert(f && h[0]==0x31564451 && h[1]==1 && h[2]==32 && h[3]==80 && h[4]<=1365);
    nodes.resize(h[4]);
    f.read(reinterpret_cast<char*>(nodes.data()),nodes.size()*sizeof(Node));
    assert(f);
  }
  std::vector<Node> nodes;
  std::string pack;
};
void coverage(const Cut<1365>& cut,uint32_t count) {
  for (uint32_t j=(count-1)/4;j<count;++j) {
    unsigned owners=0;
    for (uint32_t n=j;;n=(n-1)/4) { owners+=cut.isPublished(n); if (!n) break; }
    assert(owners==1);
  }
}
}

int main(int argc,char** argv) {
  if (argc!=7) {
    std::fprintf(stderr,"usage: replay_qcut PACK ROUTE_WINDOWS.csv ROUTE TRIANGLE_CAP DELAY_FRAMES OUTPUT.csv\n");
    return 2;
  }
  Map map(argv[1]);
  std::ifstream in(argv[2]); std::ofstream out(argv[6]);
  assert(in && out);
  const int route=std::atoi(argv[3]), delay=std::atoi(argv[5]); assert(delay>=0);
  Limits limits; limits.maxTriangles=std::atoi(argv[4]); limits.maxRecords=3*limits.maxTriangles;
  Resident resident(map.pack,map.nodes);
  Cut<1365> cut; assert(cut.reset(map.nodes.data(),static_cast<uint32_t>(map.nodes.size())));
  out<<"route,frame,visible_bags,visible_triangles,desired_bags,desired_triangles,whole_cut_records_before,choice,parent,published,retarget,blocked_ram,prepublish_over,postpublish_over,visible_cost_denials,resident_stream_bytes,peak_stream_bytes,visited,desired_visited,visible_underrefined,logical_ram_denials\n";
  std::string line; std::getline(in,line);
  uint32_t since=0; bool pressure=false;
  Change previous{};
  while (std::getline(in,line)) {
    std::istringstream row(line); std::string field; std::vector<float> fields;
    while (std::getline(row,field,',')) fields.push_back(std::stof(field));
    assert(fields.size()>=24);
    if (static_cast<int>(fields[0])!=route) continue;
    uint32_t frame=static_cast<uint32_t>(fields[1]);
    resident.reclaim(frame);
    View v=viewOf(fields);
    Change next=cut.plan(v,limits,frame,pressure);
    bool changed=next.kind!=previous.kind || next.parent!=previous.parent;
    bool retarget=changed && previous.kind!=Kind::None;
    if (changed) since=frame;
    bool published=false, denied=false;
    if (next.kind!=Kind::None && frame-since>=static_cast<uint32_t>(delay)) {
      if (resident.admit(next)) {
        resident.prepare(next);
        published=cut.publish(next,[&](uint32_t n){return resident.ready(n);});
        assert(published);
        resident.retire(next,frame);
      } else denied=true;
    }
    pressure=denied || (pressure && next.kind!=Kind::None && !published);
    previous=published ? Change{} : next;
    coverage(cut,static_cast<uint32_t>(map.nodes.size()));
    uint32_t bags=0,triangles=0,underrefined=0;
    cut.draw(v,[&](uint32_t id){
      assert(resident.ready(id)); ++bags; triangles+=map.nodes[id].records/3;
      bool satisfies=false;
      for (uint32_t n=id;;n=(n-1)/4) {
        satisfies=satisfies || cut.isDesired(n);
        if (n==0) break;
      }
      if (!satisfies) ++underrefined;
    });
    const auto& s=cut.stats;
    out<<route<<','<<frame<<','<<bags<<','<<triangles<<','<<s.desiredVisible.bags<<','<<s.desiredVisible.triangles
       <<','<<s.wholeCut.records<<','<<static_cast<unsigned>(next.kind)<<','<<next.parent<<','<<published<<','<<retarget
       <<','<<denied<<','<<s.overBudget<<','<<(triangles>limits.maxTriangles)<<','<<s.deniedByBudget
       <<','<<resident.used<<','<<resident.peak<<','<<s.visited<<','<<s.desiredVisited<<','<<underrefined
       <<','<<s.deniedByMemory<<'\n';
  }
}
