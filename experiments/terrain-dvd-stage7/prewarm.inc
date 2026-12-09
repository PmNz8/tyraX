namespace s6 {
// A reversal exposes nearby, already published tiles behind the current heading.
// No future route samples, new leases, pinning, draw, fence or publication gate.
void warm(Tyra::StaPipCore& core,Tyra::StaPipInfoBag* info,const Tyra::Vec4& eye,const Tyra::Vec4& look,U f){
  using namespace qdvd_game;
  if(!f || !started || (hold && f>h.turn))return;
  const U start=ticks7(), budget=ms*3/5;
  static U generation[maxSlots]{},touched[maxSlots]{};
  const float dx=look.x-eye.x,dz=look.z-eye.z;
  int pick=-1;float best=256.f*256.f;
  for(U i=0;i<maxSlots;i++){
    auto& s=store.slots[i];
    if(s.state!=State::Ready || store.find(s.id)!=int(i) || !store.cut.isPublished(s.id))continue;
    if((s.drew && f-s.lastDraw<180) || (generation[i]==s.generation && f-touched[i]<180))continue;
    const auto& a=store.nodes[s.id].draw;
    float x=(a[0]+a[3])*.5f-eye.x,z=(a[2]+a[5])*.5f-eye.z;
    float d=x*x+z*z,dot=x*dx+z*dz;
    if(d>=best || dot>=0 || dot*dot<.25f*d*(dx*dx+dz*dz))continue;
    best=d;pick=i;
  }
  if(pick>=0 && ticks7()-start<budget && !Tyra::Vif1Queue::recordingFrame()){
    auto& s=store.slots[pick];auto& b=s.bag;b.info=info;
    const u32 width=core.getMaxVertCountByBag(&b);
    core.cacher.getBBoxes(b.vertices,b.count,reinterpret_cast<u32>(b.vertices),b.bboxVersion,width);
    bool baked=ticks7()-start<budget && core.prebakeBag(&b);
    generation[pick]=s.generation;touched[pick]=f;
    s6::current->warmCount=1+unsigned(baked);
    s6::log(f,67,s.id,s.generation,s.mask,ticks7()-start);
  }
  s6::current->warm=ticks7()-start;
}
}
