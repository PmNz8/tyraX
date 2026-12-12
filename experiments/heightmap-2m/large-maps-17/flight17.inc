    // Actor only. The coarse direct-light exposure is evaluated in world
    // coordinates, never from camera position or opportunistic page data.
    Tyra::StaPipColorBag wingBag;
    Tyra::Color wingTint;
    static float probe17(I offset,float h){
        const B* field=landscape17+sizeof(TintTable17)+32768;
        I code=(field[offset>>1]>>(4*(offset&1)))&15;
        if(code==15)return 1.f;
        float start=std::max(0.f,(code-10)*.2f);
        float depth=code<10?4.f*(10-code)*(10-code):0.f;
        float a=std::max(0.f,depth-32);
        float t=std::clamp((h-a)/(depth+32-a),0.f,1.f);
        return start+(1-start)*t*t*(3-2*t);
    }
    void light17(float px,float pz,float height){
        float x=std::clamp((px+16384)/128,0.f,256.f);
        float z=std::clamp((pz+16384)/128,0.f,256.f);
        I i=std::min(I(x),255),j=std::min(I(z),255);
        I key=257*j+i;
        auto at=[&](I n){return probe17(key+n,height);};
        float a=at(0),b=at(1),c=at(257),d=at(258);
        a+=(b-a)*(x-i);c+=(d-c)*(x-i);
        const float u=a+(c-a)*(z-j);
        wingTint=Tyra::Color(120+44*u,123+29*u,135+7*u,128);
    }
