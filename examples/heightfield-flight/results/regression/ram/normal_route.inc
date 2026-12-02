using Tyra::Vec4;
float headingX=.997551f,headingZ=.069943f;
    const float u=prewarmFrames && routeFrame<prewarmFrames?0.f:float(step)/float(duration*targetHz);
    float x=-300.f,z=-80.f,h=16.f,dx=headingX,dz=headingZ;
    if(routeFrame>=prewarmFrames){
      const auto routePoint=[&](float v){
        const float points[][4]={{0.f,-300.f,-80.f,16.f},{.16f,-20.f,-60.f,16.f},{.30f,220.f,60.f,70.f},{.44f,180.f,260.f,95.f},{.58f,180.f,260.f,95.f},{.70f,160.f,245.f,78.f},{.86f,-50.f,150.f,36.f},{1.f,-300.f,-80.f,16.f}};
        v-=floorf(v);unsigned i=1;while(i<8 && v>points[i][0])++i;const auto&a=points[i-1];const auto&b=points[i];const float q=(v-a[0])/(b[0]-a[0]),s=q*q*(3.f-2.f*q);
        return Vec4(a[1]+(b[1]-a[1])*s,a[2]+(b[2]-a[2])*s,a[3]+(b[3]-a[3])*s,0);
      };
      const auto routeHeading=[&](float v){
        const float headings[][2]={{0.f,.07f},{.16f,.30f},{.30f,.85f},{.44f,1.65f},{.58f,1.65f},{.70f,3.45f},{.86f,3.65f},{1.f,6.3531853f}};
        v-=floorf(v);unsigned i=1;while(i<8 && v>headings[i][0])++i;const auto&a=headings[i-1];const auto&b=headings[i];const float q=(v-a[0])/(b[0]-a[0]),s=q*q*(3.f-2.f*q);return a[1]+(b[1]-a[1])*s;
      };
      const auto p=routePoint(u);x=p.x;z=p.y;h=p.z;const float yaw=routeHeading(u);headingX=cosf(yaw);headingZ=sinf(yaw);dx=headingX;dz=headingZ;
    }
    eye=Vec4(x,heightflight::height(x,z)+h,z);look=Vec4(x+dx*60.f,eye.y+(h-16.f)*.25f,z+dz*60.f);
