// 3 x 3660 poses. The stops at the center exceed the longest renderer TTL.
template<class Height>
inline void circuit(terrain_benchmark::Pose& p,unsigned f,Height height){
  const unsigned t=f%3660;
  constexpr float tau=6.28318530718f;
  float x=0,z=0,h=8,a=0;
  if(t<840){
    if((t>=120 && t<210) || (t>=300 && t<600))a=tau*.5f;
    if(t>=660)a=tau*(t-660)/180.f;
  }else if(t<1200){
    float s=std::sin((t-840)*tau/90.f);
    if(t<930){x=s*.3f;z=0;}
    else if(t<1020){x=s*.3f;z=.3f*std::cos((t-840)*tau/90.f);}
    else if(t<1110){x=4+3*s;z=5;}
    else { x=4;z=5;a=tau*(t-1110)/90.f; }
  }else if(t<2940){
    // Continuous excursion to two opposing map corners and along all four edges.
    constexpr float points[][2]={{4,5},{504,504},{-504,504},{-504,-504},{504,-504},{504,504},{0,0}};
    unsigned i=(t-1200)/290;float u=((t-1200)%290)/290.f;
    float dx=points[i+1][0]-points[i][0],dz=points[i+1][1]-points[i][1];
    x=points[i][0]+u*dx;z=points[i][1]+u*dz;
    a=std::atan2(dx,dz)+.8f*std::sin(tau*u);
    h+=172.f*std::clamp(std::min((float(t)-1430)/250.f,(2690.f-t)/250.f),0.f,1.f);
  }else if(t>=3480){x=32*std::sin((t-3480)*tau/180.f);a=tau*(t-3480)/180.f;}
  p.eyeX=p.focusX=x;p.eyeZ=p.focusZ=z;p.eyeY=height(x,z)+h;
  p.atX=x+8.82947593f*std::sin(a);p.atZ=z+8.82947593f*std::cos(a);p.atY=p.eyeY-4.69471563f;
}
