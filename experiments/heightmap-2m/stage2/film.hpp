inline unsigned speed;
inline bool shot(unsigned f){
  constexpr unsigned turn[]={1186,1187,1188,1189,1190,1191,1192,1193};
  constexpr unsigned lap[]={120,688,881,1044,1489,1950,2939,3481};
  constexpr unsigned low[]={123,124,125,126,180,240,308,417};
  constexpr unsigned other[]={159,160,161,165,171,182,239,460};
  auto frames=speed==77?lap:speed==0?turn:speed==20?low:other;
  for(unsigned i=0;i<8;i++)if(frames[i]==f)return true;
  return false;
}
inline bool watching(){
  if(!base || details)return false;
  auto window=[](unsigned start,unsigned n){return frame-start<n;};
  if(speed==77)return window(116,14) || window(682,12) || window(876,12) ||
    window(1038,12) || window(1484,12) || window(1948,6) ||
    window(2932,18) || window(3476,13);
  if(speed==0)return window(1176,36);
  if(speed==20)return window(118,22) || window(176,10) ||
    window(236,10) || window(300,18) || window(411,9);
  return window(155,35) || window(235,10) || window(454,12);
}
