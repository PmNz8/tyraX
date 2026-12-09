#pragma once
namespace h2trace {
inline bool details=false;
inline unsigned frame=0, *base=nullptr, *cursor=nullptr, *end=nullptr;
inline void init(unsigned char* p,unsigned bytes){
  base=reinterpret_cast<unsigned*>(p);cursor=base+2;end=base+bytes/4;
}
template<class T>
inline void publish(int l,int x,int z,unsigned mask,const T& tile){
  if(cursor+6>end){++base[1];return;}
  ++base[0];*cursor++=frame;*cursor++=(l<<24)|(x<<16)|(z<<8)|mask;
  *cursor++=tile.preparedAt;*cursor++=tile.bankGeneration;
  *cursor++=(tile.weights[0]<<16)|tile.weights[1];
  *cursor++=(tile.weights[2]<<16)|tile.weights[3];
}
inline bool watching(){
  return !details && base && ((frame>=1088 && frame<=1104) || frame==1696 || frame==1188 || frame==1980 || frame<12);
}
inline void culled(int l,int x,int z,float low,float high){
  if(!watching())return;
  if(cursor+96>end){++base[1];return;}
  ++base[0];cursor[0]=frame;cursor[1]=l;cursor[2]=x;cursor[3]=z;cursor[4]=16;
  __builtin_memcpy(cursor+12,&low,4);__builtin_memcpy(cursor+13,&high,4);cursor+=96;
}
template<class T,class S>
inline void capture(int l,int x,int z,unsigned mask,const T& tile,const S& strip,float low,float high){
  if(!watching())return;
  if(cursor+96>end){++base[1];return;}
  ++base[0];
  for(unsigned v:{frame,unsigned(l),unsigned(x),unsigned(z),mask,tile.surfaceVersion,tile.bankGeneration,unsigned(strip.count)})*cursor++=v;
  for(auto v:tile.weights)*cursor++=v;
  auto put=[](float v){__builtin_memcpy(cursor++,&v,4);};
  put(low);put(high);
  unsigned bad=0;
  for(int i=0;i<strip.count;++i){
    auto id=strip.ids[i];auto& v=tile.bank->xyz[i];
    bad+=v.x!=-512.f+float((8*x+id%9)*(2<<l)) || v.z!=-512.f+float((8*z+id/9)*(2<<l)) ||
         v.y!=tile.surface()[id].height || v.y<low-.1f || v.y>high+.1f;
  }
  *cursor++=bad;
  for(int i=0;i<81;++i)put(tile.surface()[i].height);
}
}
