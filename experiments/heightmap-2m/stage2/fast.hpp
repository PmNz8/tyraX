inline unsigned speed;
inline bool shot(unsigned f){
  constexpr unsigned restart[]={1800,1919,1920,1921,1925,1933,1995,2398};
  constexpr unsigned fast[]={123,342,675,900,1080,1203,1319,1325};
  auto frames=speed==2400?restart:fast;
  for(unsigned i=0;i<8;i++)if(frames[i]==f)return true;
  return false;
}
inline bool watching(){
  if(!base || details)return false;
  auto window=[](unsigned start,unsigned n){return frame-start<n;};
  if(speed==2400)return window(1798,6) || window(1914,32) ||
    window(1986,18) || window(2391,9);
  return window(118,12) || window(339,8) || window(671,8) ||
    window(898,6) || window(1076,8) || window(1199,8) || window(1312,18);
}
