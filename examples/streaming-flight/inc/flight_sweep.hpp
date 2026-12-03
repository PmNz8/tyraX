#pragma once
#include <algorithm>
#include <cmath>

namespace flight {
// The height on one source triangle is affine. A segment can change triangle only at
// x, z or x+z lattice lines. Visit their ordered union, including the final endpoint.
template<class Query>
float firstContact(float x,float z,float y,float nx,float nz,float ny,Query ground,
                   bool& missing,float& minimum) {
  const float dx=nx-x, dz=nz-z, dy=ny-y;
  const float origin[]={2*x,2*z,2*(x+z)}, direction[]={2*dx,2*dz,2*(dx+dz)};
  float next[3], step[3];
  for(int i=0;i<3;++i) {
    if(std::fabs(direction[i])<1e-7f) {next[i]=step[i]=1e20f;continue;}
    const float line=direction[i]>0?std::floor(origin[i])+1:std::ceil(origin[i])-1;
    next[i]=(line-origin[i])/direction[i];step[i]=1/std::fabs(direction[i]);
  }
  float t=0,previous=0,marginBefore=0;
  for(;;) {
    float h=0;
    if(!ground(x+t*dx,z+t*dz,h)) {missing=true;return previous;}
    const float clearance=y+t*dy-h;
    minimum=std::min(minimum,clearance);
    const float margin=clearance-1.6f;
    if(margin<-.0002f)
      return previous+(t-previous)*std::clamp(marginBefore/(marginBefore-margin+1e-8f),0.f,1.f);
    if(t>=1) return 1;
    previous=t;marginBefore=std::max(0.f,margin);
    t=std::min(1.f,std::min(next[0],std::min(next[1],next[2])));
    for(int i=0;i<3;++i) if(next[i]<=t+1e-7f) next[i]+=step[i];
  }
}
}
