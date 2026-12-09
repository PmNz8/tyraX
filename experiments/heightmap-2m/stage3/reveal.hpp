inline unsigned speed;
inline bool shot(unsigned f){
  for(unsigned i:{8u,9u,299u,300u,599u,600u,601u,615u})if(f==i)return true;
  return false;
}
inline bool watching(){
  return base && !details && (frame<18 || (frame>=292 && frame<312) ||
                               (frame>=590 && frame<626));
}
