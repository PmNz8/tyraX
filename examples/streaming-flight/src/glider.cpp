#include "flight.hpp"
#include "flight_shadow.hpp"
#include <array>

namespace flight {
namespace {
struct Glider {
  Tyra::M4x4 transform;
  Tyra::StaPipInfoBag info;
  Tyra::StaPipColorBag material;
  Tyra::StaPipBag bag;
  // A swept delta wing with a raised spine. All streams are immutable and
  // outlive any queued DMA; only the ordinary per-object model matrix moves.
  std::array<Tyra::Vec4,18> verts;
  std::array<Tyra::Color,18> colors;
  Glider() {
    const Tyra::Vec4 nose(0,0,2.1f),left(-2.2f,0,-1.25f),right(2.2f,0,-1.25f);
    const Tyra::Vec4 top(0,.62f,-.7f),tail(0,0,-1.55f);
    verts={nose,left,top,nose,top,right,top,left,tail,top,tail,right,nose,tail,left,nose,right,tail};
    const Tyra::Color paint[]={ {240,192,51},{245,235,194},{133,58,18},{194,91,22},{92,51,31},{92,51,31} };
    for(unsigned i=0;i<verts.size();++i) colors[i]=paint[i/3];
    material.many=colors.data();bag.info=&info;bag.color=&material;bag.vertices=verts.data();
    bag.count=verts.size();bag.immutableStreams=true;
  }
};
}
void drawCraft(Tyra::StaticPipeline& pipe,const Tyra::StaPipInfoBag& world) {
  static Glider mesh;
  mesh.info=world;mesh.info.model=&mesh.transform;
  mesh.info.frustumCulling=Tyra::PipelineInfoBagFrustumCulling_Precise;
  const auto& s=state();
  mesh.transform.identity();mesh.transform.rotateZ(s.roll);
  mesh.transform.rotateX(-s.pitch);mesh.transform.rotateY(s.yaw);
  mesh.transform.translate(Tyra::Vec4(s.x,s.y,s.z,1));
  flightshadow::draw(pipe, world, mesh.transform);
  pipe.core.render(&mesh.bag);
}
}
