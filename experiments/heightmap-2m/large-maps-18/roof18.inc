    // A downward sightline can collapse a vertical card to zero. A second
    // capture from above occupies two otherwise unused cells in the same
    // indexed texture. Project it at the centre of the actual crown.
    bool roof(const Plant18& q,U id,float dx,float dy,float dz,float d2,float& weight,Report& r){
        constexpr float altitude[]={0,9.5f,7.8f,7.2f,8.35f,8.15f,5.6f};
        constexpr float radius[]={0,3.55f,4.25f,4.26f,5.75f,4.72f,3.4f};
        float y=dy+altitude[id]*q.size;
        if(y>=-2.f||square(y)<.36f*d2)return false;
        float a=square(y)/(d2+square(y));
        float mix=std::min(1.f,(a-.25f)*2.28f);
        float coverage=mix*weight;
        if(coverage*128<=H18_ALPHA)return false;
        float w=wx*dx+wy*y+wz*dz;
        if(w<2.f)return false;
        float inv=1.f/w;
        float px=32768.f+(rx*dx+rz*dz)*inv;
        float py=32768.f+(ux*dx+uy*y+uz*dz)*inv;
        float half=radius[id]*q.size*inv;
        float x0=px-width*half,x1=px+width*half;
        float t=py-height*half,b=py+height*half;
        if(x0>36360||x1<29176||t>36360||b<29176||
           x0<1||x1>65534||t<1||b>65534)return false;
        if(count>=MaxSprites){++r.overflow;return false;}
        U fog=w<=230.f?255:U((8240.f-w)*(255.f/8010.f));
        U zf=U(depth*inv+offset)|(fog<<24);
        auto& cell=texture[id==4||id==5?51:50];
        bool flip=q.hash&16384;
        auto* p=packet+6+count*3;++count;
        p[0].sw[0]=q.icon.rgb|(U(coverage*128)<<24);p[0].sw[1]=0x3f800000;
        p[0].dw[1]=flip?cell.mirrorFirst:cell.first;
        p[1].dw[0]=GS_SET_XYZ(U(x0),U(t),zf);
        p[1].dw[1]=flip?cell.mirrorSecond:cell.second;
        p[2].dw[0]=GS_SET_XYZ(U(x1),U(b),zf);p[2].dw[1]=0;
#if H18_PROFILE
        timing.area+=U(std::max(0.f,std::min(x1,36352.f)-std::max(x0,29184.f))*
            std::max(0.f,std::min(b,36352.f)-std::max(t,29184.f))*(1.f/256));
#endif
        r.cardV+=2;
        weight*=std::min(1.f,1.8f*(1.f-mix));
        return true;
    }
